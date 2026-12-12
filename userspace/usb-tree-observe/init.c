/* SPDX-License-Identifier: GPL-2.0-only */
/* Round 30: live USB OF/binding observation, adapted from udc-observe/init.c. */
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

#define MAINLINE_RELEASE "7.3.0-rc6-oneli-usb2diag1-g8358090d0078"
#define DIR_FLAGS (O_RDONLY | O_DIRECTORY | O_CLOEXEC)
enum { MAX_INTERRUPTS = 128, OBSERVE_MS = 10000, RETRY_SECONDS = 15 };
enum result { DISABLED = 1, STOCK_UNBOUND, INTEGRATED_UNBOUND, DRIVER_BOUND,
              OTHER_RELEASE, UNAME_FAILED, SYS_UNSAFE, SYS_MOUNT_FAILED,
              SYS_VERIFY_FAILED, EXPORT_FAILED, TREE_CONFLICT, BINDING_ERROR,
              UNSTABLE, CLOCK_FAILED, OBS_TIMEOUT, WORKER_FAILED };
static int64_t now_ms(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t) || t.tv_sec < 0 ||
        t.tv_sec > INT64_MAX / 1000 - 200 || t.tv_nsec < 0 || t.tv_nsec >= 1000000000)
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
    switch (r) {
    case DISABLED: return 45;
    case STOCK_UNBOUND: return 75;
    case INTEGRATED_UNBOUND: return 105;
    case DRIVER_BOUND: return 135;
    case OTHER_RELEASE: case UNAME_FAILED: return 165;
    default: return 15;
    }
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
        *out = fd; return DRIVER_BOUND;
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
    *out = fd; return DRIVER_BOUND;
fail:
    close(fd); return result;
}

#include "tree.h"

static enum result observe(void)
{
    struct utsname identity;
    if (uname(&identity)) return UNAME_FAILED;
    if (!memchr(identity.release, '\0', sizeof(identity.release)) ||
        strcmp(identity.release, MAINLINE_RELEASE)) return OTHER_RELEASE;
    int root = open("/", DIR_FLAGS | O_NOFOLLOW), sys = -1;
    uint64_t id;
    if (root < 0) return SYS_UNSAFE;
    enum result r = prepare_sys(root, &sys, &id);
    close(root);
    if (r != DRIVER_BOUND) return r;
    r = observe_tree(sys, id);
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
            value < DISABLED || value > WORKER_FAILED) { result = WORKER_FAILED; break; }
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
        if (!wait_seconds(15)) resident_hold();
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
