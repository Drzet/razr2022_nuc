/* SPDX-License-Identifier: GPL-2.0-only */
/* Separate status profile for the loader-fixup release. No runtime switch.
 * Reuse accepted identity, parser, bounded read and restart helpers.
 * R42's one-byte enum is the status-specific slot map. N1's reason parser
 * remains the authority for coherent status/reason pairs (including R1..12
 * for unsupported); never infer a status from a failed pair. */
#include "../n1-calibration/core.h"
static const char profile_marker[] __attribute__((used, retain)) =
    "N1_LOADER_STATUS_PROFILE_V1";

static enum result status_records(const unsigned char *s, size_t sn,
                                  const unsigned char *r, size_t rn)
{
    unsigned valid_slot = n1_slot(n1_records(s, sn, r, rn));
    if (valid_slot < 1 || valid_slot > 14) return BAD_RECORD;
    enum result raw = parse_status(s, sn);
    return raw >= SELECTED && raw <= REJECT_VALID_12 ? raw : BAD_RECORD;
}

/* Exact accepted observation path, except the final profile mapping. */
static enum result status_observe(void)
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
    return status_records(s, sn, r, rn);
}

/* Exact accepted diagnostic restart policy, with the status worker. */
int main(void)
{
    (void)handset_main; (void)n1_host_slot;
    if(getpid()!=1)return 2;
    int64_t start=now_ms();
    if(start<0||start>INT64_MAX-420000)resident_hold();
    const int64_t cutoff=start+OBSERVE_MS;
    enum result identity=collect(cutoff,handset_identity);
    int64_t now=now_ms();
    if(now<start||now>=cutoff||
       (identity!=SELECTED&&identity!=BOUNDS_INVALID&&identity!=OTHER_RELEASE))
        resident_hold();
    enum result report=identity;
    if(identity!=OTHER_RELEASE){
        report=collect(cutoff,status_observe);
        now=now_ms();
        if(now<start)resident_hold();
        if(now>=cutoff)report=OBS_TIMEOUT;
        if(!coherent(identity,report))resident_hold();
    }
    int64_t deadline=n1_deadline(start,now,report);
    if(deadline<0||!until_ms(deadline))resident_hold();
    now=now_ms();
    if(now<deadline)resident_hold();

    /* Ordinary reset only. No sync, RESTART2, poweroff, sysrq, module or
     * firmware actions. A nonreturning kernel restart is outside PID1's
     * control. If returned, allow exactly one delayed ordinary retry. */
    (void)reboot(RB_AUTOBOOT);
    int64_t retry_start=now_ms();
    if(retry_start<now||retry_start>INT64_MAX-RETRY_SECONDS*1000||
       !wait_seconds(RETRY_SECONDS))resident_hold();
    now=now_ms();
    if(now<retry_start+RETRY_SECONDS*1000)resident_hold();
    (void)reboot(RB_AUTOBOOT);
    resident_hold();
}
