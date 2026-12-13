/* SPDX-License-Identifier: GPL-2.0-only */
/* Round 40: native adapter status, adapted from Round 31 USB observer. */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/magic.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/statvfs.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#include "expected-release.h"
#define DIR_FLAGS (O_RDONLY | O_DIRECTORY | O_CLOEXEC)
enum { MAX_INTERRUPTS = 128, OBSERVE_MS = 10000, RETRY_SECONDS = 15 };
/* Slots 1..14 preserve the producer code and validity. All other
 * observations are failures, except the separately coded release gate. */
enum result { SELECTED = 1, BOUNDS_INVALID, MALFORMED_INVALID,
              REJECT_VALID_2, REJECT_VALID_3, REJECT_VALID_4, REJECT_VALID_5,
              REJECT_VALID_6, REJECT_VALID_7, REJECT_VALID_8, REJECT_VALID_9,
              REJECT_VALID_10, REJECT_VALID_11, REJECT_VALID_12,
              OTHER_RELEASE, UNAME_FAILED, UNRUN, BAD_RECORD, UNKNOWN_VERSION,
              UNKNOWN_CODE, BAD_COMBINATION, STATUS_ABSENT, STATUS_UNSAFE,
              STATUS_READ_FAILED, STATUS_OVERSIZED, SYS_UNSAFE,
              SYS_MOUNT_FAILED, SYS_VERIFY_FAILED, CLOCK_FAILED, OBS_TIMEOUT,
              WORKER_FAILED };
enum { EARLIEST = 15, SLOT_SECONDS = 26, STATUS_MAX = 8 };
_Static_assert(sizeof(EXPECTED_RELEASE) > 1 && sizeof(EXPECTED_RELEASE) <=
               sizeof(((struct utsname *)0)->release), "invalid expected release length");
static int64_t now_ms(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t) || t.tv_sec < 0 ||
        t.tv_sec > INT64_MAX / 1000 - 500 || t.tv_nsec < 0 || t.tv_nsec >= 1000000000)
        return -1;
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

static bool until_ms(int64_t ms)
{
    struct timespec t = { .tv_sec = ms / 1000, .tv_nsec = (ms % 1000) * 1000000 };
    for (unsigned i = 0; i < MAX_INTERRUPTS; ++i) {
        int rc = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, NULL);
        if (!rc) return true;
        if (rc != EINTR) return false;
    }
    return false;
}

/* Same remaining-sleep and reboot-return policy as Round 23. */
static bool wait_seconds(unsigned seconds)
{
    struct timespec rem = { .tv_sec = seconds, .tv_nsec = 0 };
    for (unsigned i = 0; i < MAX_INTERRUPTS; ++i) {
        struct timespec next;
        if (nanosleep(&rem, &next) == 0) return true;
        if (errno != EINTR) return false;
        rem = next;
    }
    return false;
}
static _Noreturn void resident_hold(void) { for (;;) (void)pause(); }

static unsigned delay(enum result r)
{
    unsigned slot = 0;
    if (r >= SELECTED && r <= REJECT_VALID_12) slot = (unsigned)r;
    else if (r == OTHER_RELEASE || r == UNAME_FAILED) slot = 15;
    return EARLIEST + SLOT_SECONDS * slot;
}

static bool mount_id(int fd, uint64_t *id)
{
    struct statx sx;
    if (statx(fd, "", AT_EMPTY_PATH | AT_STATX_DONT_SYNC, STATX_MNT_ID, &sx) ||
        !(sx.stx_mask & STATX_MNT_ID)) return false;
    *id = sx.stx_mnt_id;
    return true;
}
static bool verified_sysfs(int fd, uint64_t id)
{
    struct statfs fs;
    uint64_t actual;
    return !fstatfs(fd, &fs) && fs.f_type == SYSFS_MAGIC &&
           (fs.f_flags & ST_RDONLY) && mount_id(fd, &actual) && actual == id;
}
static bool dot(const char *name) { return !strcmp(name, ".") || !strcmp(name, ".."); }

/* Owns fd only on successful fdopendir. No changes to existing mounts. */
static bool empty_dir(int fd)
{
    int copy = openat(fd, ".", DIR_FLAGS | O_NOFOLLOW);
    if (copy < 0) return false;
    DIR *d = fdopendir(copy);
    if (!d) { close(copy); return false; }
    bool ok = true;
    for (;;) {
        errno = 0;
        struct dirent *e = readdir(d);
        if (!e) { if (errno) ok = false; break; }
        if (!dot(e->d_name)) { ok = false; break; }
    }
    if (closedir(d)) ok = false;
    return ok;
}

/* root is an already opened / directory, production mount target is fixed. */
static enum result prepare_sys(int root, int *out, uint64_t *id)
{
    struct statfs fs, rootfs;
    uint64_t rid;
    int fd = openat(root, "sys", DIR_FLAGS | O_NOFOLLOW);
    if (fd < 0) return SYS_UNSAFE;
    enum result result = SYS_UNSAFE;
    if (fstatfs(fd, &fs) || !mount_id(fd, id) || !mount_id(root, &rid)) goto fail;
    if (fs.f_type == SYSFS_MAGIC) {
        if (*id == rid || !verified_sysfs(fd, *id)) { result = SYS_VERIFY_FAILED; goto fail; }
        *out = fd; return SELECTED;
    }
    /* Detect even same-filesystem bind mounts via mount ID. Reject a nonempty
     * placeholder, non-RAM root, symlink, other mount, or unverifiable ID. */
    if (*id != rid || fstatfs(root, &rootfs) || fs.f_type != rootfs.f_type ||
        (rootfs.f_type != RAMFS_MAGIC && rootfs.f_type != TMPFS_MAGIC) || !empty_dir(fd)) goto fail;
    close(fd);
    if (mount("sysfs", "/sys", "sysfs", MS_RDONLY | MS_NODEV | MS_NOSUID | MS_NOEXEC, NULL))
        return SYS_MOUNT_FAILED;
    fd = openat(root, "sys", DIR_FLAGS | O_NOFOLLOW);
    if (fd < 0) return SYS_VERIFY_FAILED;
    result = SYS_VERIFY_FAILED;
    if (!mount_id(fd, id) || *id == rid || !verified_sysfs(fd, *id)) goto fail;
    *out = fd; return SELECTED;
fail:
    close(fd); return result;
}

/* Producer uses sysfs_emit("v1 %llu %llu\n"). Accept only canonical
 * unsigned decimal tokens, one space each and one terminating newline. */
static enum result parse_status(const unsigned char *buf, size_t n)
{
    if (n > STATUS_MAX) return STATUS_OVERSIZED;
    if (n < 7 || buf[0] != 'v' || buf[2] != ' ') return BAD_RECORD;
    if (buf[1] != '1') return UNKNOWN_VERSION;
    size_t i = 3;
    unsigned status = 0;
    if (buf[i] < '0' || buf[i] > '9') return BAD_RECORD;
    if (buf[i] == '0' && buf[i+1] != ' ') return BAD_RECORD;
    while (i < n && buf[i] >= '0' && buf[i] <= '9') {
        status = status * 10 + (unsigned)(buf[i++] - '0');
    }
    if (i + 3 != n || buf[i] != ' ' ||
        (buf[i+1] != '0' && buf[i+1] != '1') || buf[i+2] != '\n')
        return BAD_RECORD;
    bool valid = buf[i+1] == '1';
    if (status > 12) return UNKNOWN_CODE;
    if (!status) return valid ? BAD_COMBINATION : UNRUN;
    if (status == 1) return valid ? SELECTED : BAD_COMBINATION;
    if (valid) return (enum result)(REJECT_VALID_2 + status - 2);
    if (status == 2) return BOUNDS_INVALID;
    if (status == 3) return MALFORMED_INVALID;
    return BAD_COMBINATION;
}

static enum result read_status(int sys, uint64_t id)
{
    int fw = openat(sys, "firmware", DIR_FLAGS | O_NOFOLLOW);
    if (fw < 0) return errno == ENOENT ? STATUS_ABSENT : STATUS_UNSAFE;
    if (!verified_sysfs(fw, id)) { close(fw); return STATUS_UNSAFE; }
    int fd = openat(fw, "oneli_fdt_status", O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    int saved = errno;
    close(fw);
    if (fd < 0) return saved == ENOENT ? STATUS_ABSENT : STATUS_UNSAFE;
    struct stat st;
    if (!verified_sysfs(fd, id) || fstat(fd, &st) || !S_ISREG(st.st_mode)) {
        close(fd); return STATUS_UNSAFE;
    }
    unsigned char buf[STATUS_MAX + 1];
    size_t n = 0;
    enum result result;
    for (;;) {
        ssize_t got = read(fd, buf + n, sizeof(buf) - n);
        if (got < 0) { result = STATUS_READ_FAILED; break; }
        if (!got) { result = parse_status(buf, n); break; }
        n += (size_t)got;
        if (n > STATUS_MAX) { result = STATUS_OVERSIZED; break; }
    }
    if (close(fd)) return STATUS_READ_FAILED;
    return result;
}

static enum result observe(void)
{
    struct utsname identity;
    if (uname(&identity)) return UNAME_FAILED;
    if (!memchr(identity.release, '\0', sizeof(identity.release)) ||
        strcmp(identity.release, EXPECTED_RELEASE)) return OTHER_RELEASE;
    int root = open("/", DIR_FLAGS | O_NOFOLLOW), sys = -1;
    uint64_t id;
    if (root < 0) return SYS_UNSAFE;
    enum result r = prepare_sys(root, &sys, &id);
    close(root);
    if (r != SELECTED) return r;
    r = read_status(sys, id);
    close(sys); return r;
}

/* Child owns all potentially blocking observation, including uname. Parent
 * never waits for child exit; poll uses an absolute cutoff, not a reset timer. */
static enum result collect(int64_t cutoff, enum result (*worker)(void))
{
    int fds[2];
    if (pipe2(fds, O_CLOEXEC | O_NONBLOCK)) return WORKER_FAILED;
    pid_t pid = fork();
    if (pid < 0) { close(fds[0]); close(fds[1]); return WORKER_FAILED; }
    if (pid == 0) {
        close(fds[0]);
        unsigned char r = worker();
        if (write(fds[1], &r, 1) != 1) _exit(1);
        _exit(0);
    }
    close(fds[1]);
    enum result result = OBS_TIMEOUT;
    for (unsigned i = 0; i < MAX_INTERRUPTS; ++i) {
        int64_t now = now_ms();
        if (now < 0) { result = CLOCK_FAILED; break; }
        if (now >= cutoff) break;
        struct pollfd p = { .fd = fds[0], .events = POLLIN };
        int rc = poll(&p, 1, (int)(cutoff - now));
        if (rc < 0 && errno == EINTR) continue;
        if (rc < 0) { result = WORKER_FAILED; break; }
        if (!rc) break;
        unsigned char value;
        if (!(p.revents & POLLIN) || read(fds[0], &value, 1) != 1 ||
            value < SELECTED || value > WORKER_FAILED) { result = WORKER_FAILED; break; }
        now = now_ms();
        if (now < 0) result = CLOCK_FAILED;
        else if (now < cutoff) result = (enum result)value;
        break;
    }
    close(fds[0]);
    (void)kill(pid, SIGKILL);
    (void)waitpid(pid, NULL, WNOHANG);
    return result;
}

int main(void)
{
    if (getpid() != 1) return 2;
    int64_t start = now_ms();
    if (start < 0) {
        /* No meaningful absolute timing code without a monotonic clock. */
        if (!wait_seconds(EARLIEST)) resident_hold();
    } else {
        enum result r = collect(start + OBSERVE_MS, observe);
        int64_t now = now_ms();
        if (now < start || now >= start + OBSERVE_MS) r = OBS_TIMEOUT;
        if (!until_ms(start + delay(r) * 1000)) resident_hold();
    }
    (void)reboot(RB_AUTOBOOT);
    if (wait_seconds(RETRY_SECONDS)) (void)reboot(RB_AUTOBOOT);
    resident_hold();
}
