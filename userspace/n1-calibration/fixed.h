/* SPDX-License-Identifier: GPL-2.0-only */
/* Only the two dedicated translation units may select a fixed control.
 * No environment, arguments, command-line or runtime delay override. */
_Static_assert(CONTROL_SECONDS == 41 || CONTROL_SECONDS == 379,
               "not an approved calibration control");

static bool control_known_identity(enum result identity)
{
    return identity == SELECTED || identity == BOUNDS_INVALID;
}

static bool control_admits(enum result identity, enum result report)
{
    unsigned slot = n1_slot(report);
    /* Unlike diagnostic slot 0/15, failures must never encode a
     * plausible calibration delay. Require the exact known release and
     * a valid record consistent with the observed native/fallback root. */
    return control_known_identity(identity) && slot >= 1 && slot <= 14 &&
           coherent(identity, report);
}

int main(void)
{
    /* Keep the accepted helpers intact. Discard unused diagnostic
     * orchestration and host decoder at link time. */
    (void)handset_main;
    (void)n1_host_slot;
    if (getpid() != 1) return 2;
    int64_t start = now_ms();
    if (start < 0 || start > INT64_MAX - 420000) resident_hold();
    const int64_t cutoff = start + OBSERVE_MS;
    enum result identity = collect(cutoff, handset_identity);
    const int64_t identity_finished = now_ms();
    if (identity_finished < start || identity_finished >= cutoff ||
        !control_known_identity(identity)) resident_hold();

    enum result report = collect(cutoff, n1_observe);
    int64_t now = now_ms();
    if (now < identity_finished || now >= cutoff ||
        !control_admits(identity, report)) resident_hold();

    /* Absolute time since PID1 entry, not since either worker finished. */
    const int64_t deadline = start + (int64_t)CONTROL_SECONDS * 1000;
    if (!until_ms(deadline)) resident_hold();
    now = now_ms();
    if (now < deadline) resident_hold();

    /* Same ordinary restart, one 15-second retry, then terminal hold
     * as the accepted diagnostic. No alternate reset endpoint. */
    (void)reboot(RB_AUTOBOOT);
    int64_t retry_start = now_ms();
    if (retry_start < now || retry_start > INT64_MAX - RETRY_SECONDS * 1000 ||
        !wait_seconds(RETRY_SECONDS)) resident_hold();
    now = now_ms();
    if (now < retry_start + RETRY_SECONDS * 1000) resident_hold();
    (void)reboot(RB_AUTOBOOT);
    resident_hold();
}
