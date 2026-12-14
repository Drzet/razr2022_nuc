/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * N1 host-only consumer, compiled solely in the existing R42 mock fixture TU.
 * Reuse the read-only mount/identity/worker helpers from adapter-status/init.c.
 * No main, reboot call, initrd or standalone build target.
 */
enum { N1_STATUS_MAX = 8, N1_REASON_MAX = 11, N1_LAST_SLOT = 15,
       N1_OVERHEAD_MS = 23000, N1_WINDOW_MS = 5000 };
_Static_assert(SELECTED == 1 && REJECT_VALID_12 == 14 && OTHER_RELEASE == 15,
               "R42 worker transport changed");
_Static_assert(OBSERVE_MS == 10000 && EARLIEST == 15 && SLOT_SECONDS == 26 &&
               RETRY_SECONDS == 15, "R46 timing inputs changed");

/* The R42 enum is a private one-byte worker transport here, not its old
 * semantic result table. Values 1..14 carry R46 slots, OTHER_RELEASE slot15;
 * all other transport values (including failures) map to slot0. */
static enum result n1_encoded(unsigned slot)
{
    return slot >= 1 && slot <= N1_LAST_SLOT ? (enum result)slot : BAD_RECORD;
}

static unsigned n1_slot(enum result r)
{
    return r >= SELECTED && r <= OTHER_RELEASE ? (unsigned)r : 0;
}

/* Bounded raw reads to EOF, with an extra byte to distinguish a full-length
 * record from a prefix of an oversized one. Caller runs in bounded worker.
 * Both records share the already verified firmware dir fd and mount ID. */
static bool n1_read_record(int fw, uint64_t id, const char *name,
                           unsigned char *buf, size_t max, size_t *length)
{
    int fd = openat(fw, name, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (fd < 0) return false;
    struct stat st;
    bool ok = verified_sysfs(fd, id) && !fstat(fd, &st) && S_ISREG(st.st_mode);
    size_t n = 0;
    while (ok) {
        ssize_t got = read(fd, buf + n, max + 1 - n);
        if (got < 0 || (size_t)got > max - n) { ok = false; break; }
        if (!got) break;
        n += (size_t)got;
    }
    if (close(fd)) ok = false;
    if (ok) *length = n;
    return ok;
}

static enum result n1_records(const unsigned char *s, size_t sn,
                              const unsigned char *r, size_t rn)
{
    /* The old parser already enforces the canonical S/V grammar and
     * rejects unrun, invalid and unsupported combinations. */
    enum result status = parse_status(s, sn);
    if (status < SELECTED || status > REJECT_VALID_12)
        return BAD_RECORD;
    if (sn < 7 || sn > N1_STATUS_MAX || rn > N1_REASON_MAX ||
        rn < sn + 2 || rn > sn + 3 || r[rn - 1] != '\n' ||
        memcmp(s, r, sn - 1) || r[sn - 1] != ' ')
        return BAD_RECORD;
    size_t digits = rn - sn - 1;
    if (digits == 2 && r[sn] == '0') return BAD_RECORD;
    unsigned reason = 0;
    for (size_t i = sn; i < rn - 1; ++i) {
        if (r[i] < '0' || r[i] > '9') return BAD_RECORD;
        reason = reason * 10 + (unsigned)(r[i] - '0');
    }
    if (status == REJECT_VALID_9)
        return n1_encoded(reason >= 1 && reason <= 12 ? reason + 1 : 0);
    if (reason != 0) return BAD_RECORD;
    return n1_encoded(status == SELECTED ? 1 : 14);
}

static enum result n1_observe(void)
{
    struct utsname u;
    if (uname(&u) || !memchr(u.release, '\0', sizeof(u.release)) ||
        strcmp(u.release, EXPECTED_RELEASE))
        return OTHER_RELEASE;
    int root = open("/", DIR_FLAGS | O_NOFOLLOW), sys = -1;
    uint64_t id;
    if (root < 0) return BAD_RECORD;
    enum result prep = prepare_sys(root, &sys, &id);
    if (close(root) || prep != SELECTED) {
        if (sys >= 0) close(sys);
        return BAD_RECORD;
    }
    int fw = openat(sys, "firmware", DIR_FLAGS | O_NOFOLLOW);
    if (close(sys) || fw < 0) {
        if (fw >= 0) close(fw);
        return BAD_RECORD;
    }
    unsigned char s[N1_STATUS_MAX + 1], r[N1_REASON_MAX + 1];
    size_t sn = 0, rn = 0;
    bool ok = verified_sysfs(fw, id) &&
        n1_read_record(fw, id, "oneli_fdt_status", s, N1_STATUS_MAX, &sn) &&
        n1_read_record(fw, id, "oneli_fdt_reason", r, N1_REASON_MAX, &rn);
    if (close(fw) || !ok) return BAD_RECORD;
    return n1_records(s, sn, r, rn);
}

/* Absolute delay from initial monotonic entry, never from worker completion.
 * Invalid/late observations select slot0; an invalid initial clock cannot
 * produce a meaningful absolute plan. No reboot API is called. */
static int64_t n1_deadline(int64_t start, int64_t finished, enum result report)
{
    if (start < 0 || start > INT64_MAX - 420000) return -1;
    if (finished < start || finished - start >= OBSERVE_MS)
        report = BAD_RECORD;
    return start + (int64_t)delay(n1_encoded(n1_slot(report))) * 1000;
}

/* Host elapsed time is a different clock, with provisional old overhead.
 * Only uniquely matched normal windows count. A retry window is always
 * inconclusive, as are reset/manual/identity/extra-event ambiguities.
 * Slot0 means observation failure; it is NOT a rejection reason. */
static int n1_host_slot(int64_t elapsed_ms, bool matched_identity,
                        bool single_return, bool manual_or_reset_or_retry)
{
    if (elapsed_ms < 0 || !matched_identity || !single_return ||
        manual_or_reset_or_retry) return -1;
    int slot = -1;
    for (unsigned i = 0; i <= N1_LAST_SLOT; ++i) {
        int64_t center = (int64_t)delay(n1_encoded(i)) * 1000 + N1_OVERHEAD_MS;
        int64_t retry = center + (int64_t)RETRY_SECONDS * 1000;
        if (elapsed_ms >= retry - N1_WINDOW_MS &&
            elapsed_ms <= retry + N1_WINDOW_MS) return -1;
        if (elapsed_ms >= center - N1_WINDOW_MS &&
            elapsed_ms <= center + N1_WINDOW_MS) {
            if (slot >= 0) return -1;
            slot = (int)i;
        }
    }
    return slot;
}
