/* SPDX-License-Identifier: GPL-2.0-only */
/* Appended after the accepted wrapped handset fixture. Includes the exact
 * selected control translation unit, with only its main symbol renamed.
 * All observation/reset/time wrappers remain the accepted fixture's. */
#define N1_CALIBRATION_CORE_H
#define main calibration_entry
#if FIXTURE_SECONDS == 41
#include "../../userspace/n1-calibration/control41.c"
#elif FIXTURE_SECONDS == 379
#include "../../userspace/n1-calibration/control379.c"
#else
#error invalid fixture selection
#endif
#undef main
_Static_assert(CONTROL_SECONDS == FIXTURE_SECONDS, "fixture/control mismatch");

static void run_control(const char *label, int want_terminal, int count)
{
    fake_time=fake_ipc=handset_fake=true;
    switch(setjmp(finish)){
    case 0:assert(calibration_entry()==2);terminal=3;break;
    case 1:terminal=1;break;
    case 2:terminal=2;break;
    default:assert(0);
    }
    assert(terminal==want_terminal && reboots==count);
    if(count)assert(reboot_at[0]==1000+(int64_t)CONTROL_SECONDS*1000);
    else assert(retries==0 && tick<1000+(int64_t)CONTROL_SECONDS*1000);
    if(count==2)assert(reboot_at[1]==1000+(int64_t)(CONTROL_SECONDS+15)*1000);
    assert(kills==waits);
    pass(label);
}

/* Read actual disposable files with accepted sysfs metadata wrappers,
 * then exercise the exact control entry with that worker transport. */
static void observed(const char *label, bool want)
{
    enum result identity=handset_identity(), report=BAD_RECORD;
    assert(!handset_record_opens);
    bool known=control_known_identity(identity);
    if(known) report=n1_observe();
    assert(control_admits(identity,report)==want);
    clear_tree();
    handset_reset();
    handset_identity_result=identity;handset_report=report;
    run_control(label,want?1:2,want?1:0);
    assert(pipe_calls==(known?2:1));
}

static void reads_and_gates(void)
{
    /* Exhaust the private one-byte transport domain, including out-of-range
     * values, against the independent truth table. */
    for(int i=0;i<=WORKER_FAILED+1;++i)
        for(int r=0;r<=WORKER_FAILED+1;++r){
            bool expected=(i==SELECTED && r==1) ||
                          (i==BOUNDS_INVALID && r>=2 && r<=14);
            assert(control_admits((enum result)i,(enum result)r)==expected);
        }
    pass("exhaustive-identity-report-transport");
    tree(true);pair(1,1,0);observed("native-selected",true);
    tree(false);pair(4,1,0);observed("stock-identity-rejection",true);
    tree(false);pair(2,0,0);observed("stock-bounds-rejection",true);
    tree(false);pair(3,0,0);observed("stock-malformed-rejection",true);
    for(unsigned r=1;r<=12;++r){
        char label[64];snprintf(label,sizeof(label),"stock-reason-%u",r);
        tree(false);pair(9,1,r);observed(label,true);
    }
    tree(false);pair(1,1,0);observed("selected-on-stock-hold",false);
    tree(true);pair(9,1,3);observed("fallback-on-native-hold",false);
    tree(true);pair(1,1,0);release="7.3.0-rc6-unrelated";
    observed("wrong-release-hold",false);
    tree(false);pair(4,1,0);uname_fail=true;observed("uname-failure-hold",false);
    tree(true);pair(1,1,0);unterminated=true;observed("unterminated-release-hold",false);
    tree(true);pair(1,1,0);PUT(OF "/compatible","unknown,board\0");
    observed("unknown-root-hold",false);
    tree(false);pair(4,1,0);PUT(OF "/qcom,board-id","\0\0\0\x45\0\0\x40\0");
    observed("wrong-board-hold",false);
    tree(false);pair(4,1,0);PUT(OF "/qcom,msm-id","\0\0\2\x13\0\1\0\0");
    observed("wrong-soc-hold",false);
    tree(true);pair(1,1,0);writable=true;observed("writable-sysfs-hold",false);
    tree(true);pair(1,1,0);bad_id=true;observed("unverified-mount-hold",false);
    tree(true);pair(1,1,0);nonram=true;observed("nonram-root-hold",false);
    tree(true);pair(1,1,0);bad_class=true;observed("foreign-filesystem-hold",false);
    tree(false);pair(0,0,0);observed("unrun-hold",false);
    tree(false);pair(9,0,3);observed("invalid-status-valid-hold",false);
    tree(false);pair(9,1,0);observed("zero-unsupported-reason-hold",false);
    tree(false);pair(9,1,13);observed("unknown-reason-hold",false);
    tree(false);pair(4,1,1);observed("nonzero-non9-reason-hold",false);
    tree(false);pair(9,1,3);PUT(REASON,"v1 8 1 3\n");
    observed("inconsistent-record-hold",false);
    tree(true);pair(1,1,0);rm(STATUS,false);observed("missing-status-hold",false);
    tree(true);pair(1,1,0);rm(REASON,false);observed("missing-reason-hold",false);
    tree(false);pair(9,1,3);PUT(REASON,"v1 9 1 3");
    observed("truncated-reason-hold",false);
    tree(false);pair(9,1,3);PUT(REASON,"v1 9 1 03\n");
    observed("noncanonical-reason-hold",false);
    tree(false);pair(9,1,3);rm(REASON,false);link_at(REASON,"oneli_fdt_status");
    observed("reason-symlink-hold",false);
    tree(false);pair(9,1,3);property_error=true;observed("record-read-error-hold",false);
    tree(false);pair(9,1,3);chunk_read=true;observed("fragmented-coherent-records",true);
}

static void clocks_workers_and_restart(void)
{
    for(unsigned slot=1;slot<=14;++slot){
        char label[64];snprintf(label,sizeof(label),"slot-%u-fixed-deadline",slot);
        handset_reset();
        handset_identity_result=slot==1?SELECTED:BOUNDS_INVALID;
        handset_report=n1_encoded(slot);
        run_control(label,1,1);assert(pipe_calls==2);
    }
    handset_reset();mock_pid=2;run_control("not-pid1",3,0);assert(!pipe_calls);
    handset_reset();bad_clock=true;run_control("invalid-initial-clock-hold",2,0);assert(!pipe_calls);
    handset_reset();handset_identity_result=SYS_UNSAFE;
    run_control("unknown-worker-identity-hold",2,0);assert(pipe_calls==1);
    handset_reset();handset_identity_result=OTHER_RELEASE;
    run_control("identity-release-mismatch-hold",2,0);assert(pipe_calls==1);
    handset_reset();handset_report=OTHER_RELEASE;
    run_control("observation-release-mismatch-hold",2,0);assert(pipe_calls==2);
    handset_reset();handset_report=BAD_RECORD;
    run_control("slot-zero-hold",2,0);assert(pipe_calls==2);
    handset_reset();pipe_fail=true;run_control("identity-pipe-failure-hold",2,0);
    handset_reset();fork_fail=true;run_control("identity-fork-failure-hold",2,0);
    handset_reset();poll_fail=true;run_control("identity-poll-failure-hold",2,0);
    handset_reset();read_fail=true;run_control("identity-read-failure-hold",2,0);
    handset_reset();handset_identity_ms=10000;
    run_control("identity-cutoff-hold",2,0);assert(pipe_calls==1);
    handset_reset();handset_identity_ms=3000;handset_observation_ms=7000;
    run_control("shared-cutoff-hold",2,0);assert(pipe_calls==2);
    handset_reset();handset_identity_ms=3000;handset_observation_ms=7001;
    run_control("blocked-observation-cutoff-hold",2,0);assert(pipe_calls==2);
    handset_reset();handset_identity_ms=3000;handset_observation_ms=6999;
    run_control("shared-cutoff-just-before",1,1);assert(pipe_calls==2);
    handset_reset();handset_observation_ms=-1;
    run_control("clock-regression-between-workers-hold",2,0);
    handset_reset();handset_report=WORKER_FAILED;
    run_control("observation-worker-failure-hold",2,0);
    handset_reset();bad_sleep=true;run_control("absolute-sleep-failure-hold",2,0);
    handset_reset();handset_early_sleep=true;run_control("early-wake-hold",2,0);
    handset_reset();interrupts=2;run_control("absolute-sleep-eintr",1,1);
    handset_reset();returning_reboots=1;retry_interrupts=1;
    run_control("ordinary-retry-with-remainder",1,2);
    handset_reset();returning_reboots=2;run_control("two-returned-restarts-hold",2,2);
    handset_reset();returning_reboots=1;retry_fail=true;
    run_control("retry-sleep-failure-hold",2,1);
    handset_reset();returning_reboots=1;handset_short_retry=true;
    run_control("short-retry-hold",2,1);
}
int main(void)
{
    assert(!strcmp(EXPECTED_RELEASE,"7.3.0-rc6-g991ea663ec98"));
    reads_and_gates();clocks_workers_and_restart();
    printf("N1_CALIBRATION_HOST_PASS seconds=%d cases=%u\n",CONTROL_SECONDS,cases);
    return 0;
}
