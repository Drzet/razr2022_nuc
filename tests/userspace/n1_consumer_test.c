/* SPDX-License-Identifier: GPL-2.0-only */
/* Appended by n1_host.py to a temporary copy of the R42 host fixture TU.
 * Old fixture main is renamed and never executed. No deployment target. */
#include "n1_consumer.h"
#include "n1-replay.h"
#define REASON FW "/oneli_fdt_reason"

static void reason_bytes(const void *data, size_t n)
{
    char p[1024]; path(p, REASON);
    FILE *f = fopen(p, "wb");
    assert(f && fwrite(data, 1, n, f) == n && !fclose(f));
}
#define REASON_LINE(v) reason_bytes(v, sizeof(v)-1)

static void n1_setup(bool ready)
{
    n1_reason_only = n1_wrong_reason_mount = false;
    setup(ready);
}

static void pair(unsigned s, unsigned v, unsigned r)
{
    char a[32], b[32];
    int an = snprintf(a, sizeof(a), "v1 %u %u\n", s, v);
    int bn = snprintf(b, sizeof(b), "v1 %u %u %u\n", s, v, r);
    assert(an > 0 && an < (int)sizeof(a) && bn > 0 && bn < (int)sizeof(b));
    status_bytes(a, (size_t)an);
    reason_bytes(b, (size_t)bn);
}

static void checked(const char *name, unsigned expected)
{
    unsigned got = n1_slot(n1_observe());
    if (got != expected) fprintf(stderr, "%s expected slot %u got %u\n",
                                 name, expected, got);
    assert(got == expected);
    clear_tree(); pass(name);
}

static void canonical_matrix(void)
{
    /* All canonical S=0..12/V=0..1/R=0..13 combinations, not just positives.
     * Expected independent table from R46 and R42 valid-status grammar. */
    for (unsigned s=0; s<=12; ++s) for (unsigned v=0; v<2; ++v)
    for (unsigned r=0; r<=13; ++r) {
        unsigned slot=0;
        if (s==9 && v==1 && r>=1 && r<=12) slot=r+1;
        else if (r==0 && s==1 && v==1) slot=1;
        else if (r==0 && s!=9 && ((v==1 && s>=2) ||
                                  (v==0 && (s==2 || s==3)))) slot=14;
        char label[80];
        snprintf(label,sizeof(label),"canonical-%u-%u-%u",s,v,r);
        n1_setup(true); pair(s,v,r); checked(label,slot);
    }
}

static void malformed(void)
{
    const char *bad[] = {
        "", "v1 9 1 3", "v1 9 1", "v1 9 1 3\nx", "v1 9 1 3\n\n",
        "v1 9 1 3\nv1 9 1 3\n", "v2 9 1 3\n", "v1 09 1 3\n",
        "v1 9 01 3\n", "v1 9 1 03\n", "v1 9 1 +3\n", "v1 9 1 -3\n",
        "v1 9 1 3\r\n", "v1 9\t1 3\n", "v1 9 1  3\n",
        "v1 9 1 14\n", "v1 9 1 999999\n", "v1 8 1 3\n", "v1 9 0 3\n",
        "v1 13 1 3\n", "v1 9 2 3\n", "v1 9 1 \n",
    };
    for (size_t i=0; i<sizeof(bad)/sizeof(bad[0]); ++i) {
        char label[64]; snprintf(label,sizeof(label),"bad-reason-%zu",i);
        n1_setup(true); LINE("v1 9 1\n"); reason_bytes(bad[i],strlen(bad[i]));
        checked(label,0);
    }
    n1_setup(true); pair(9,1,3); REASON_LINE("v1 9 1 \0" "3\n");
    checked("reason-embedded-nul",0);
    const char *oldbad[] = {"", "v1 9 1", "v2 9 1\n", "v1 09 1\n",
        "v1 9 2\n", "v1 9 1\nx", "v1 9 1\r\n", "v1 9  1\n",
        "v1 13 1\n", "v1 999999999 1\n"};
    for(size_t i=0;i<sizeof(oldbad)/sizeof(oldbad[0]);++i) {
        char label[64]; snprintf(label,sizeof(label),"bad-status-%zu",i);
        n1_setup(true); status_bytes(oldbad[i],strlen(oldbad[i]));
        REASON_LINE("v1 9 1 3\n"); checked(label,0);
    }
    n1_setup(true); LINE("v1 9\0" "1\n"); REASON_LINE("v1 9 1 3\n");
    checked("status-embedded-nul",0);
    n1_setup(true); pair(4,1,0); REASON_LINE("v1 5 1 0\n");
    checked("non9-status-mismatch",0);
}

static void paths_and_io(void)
{
    n1_setup(true); checked("both-absent",0);
    n1_setup(true); LINE("v1 9 1\n"); checked("reason-absent",0);
    n1_setup(true); REASON_LINE("v1 9 1 3\n"); checked("status-absent",0);
    n1_setup(false); checked("fresh-safe-mount-no-records",0); assert(mount_calls==1);
    n1_setup(true); rm(FW,true); link_at(FW,"."); checked("firmware-symlink",0);
    n1_setup(true); pair(9,1,3); rm(REASON,false); link_at(REASON,"oneli_fdt_status");
    checked("reason-symlink",0);
    n1_setup(true); pair(9,1,3); rm(STATUS,false); link_at(STATUS,"oneli_fdt_reason");
    checked("status-symlink",0);
    n1_setup(true); LINE("v1 9 1\n"); mk(REASON); checked("reason-directory",0);
    n1_setup(true); REASON_LINE("v1 9 1 3\n"); mk(STATUS); checked("status-directory",0);
    n1_setup(true); LINE("v1 9 1\n");
    {char p[1024];path(p,REASON);assert(!mkfifo(p,0600));}
    checked("reason-fifo-nonblocking-rejected",0);
    n1_setup(true); REASON_LINE("v1 9 1 3\n");
    {char p[1024];path(p,STATUS);assert(!mkfifo(p,0600));}
    checked("status-fifo-nonblocking-rejected",0);
    n1_setup(true); pair(9,1,3); bad_class=true; checked("wrong-filesystem",0);
    n1_setup(true); pair(9,1,3); writable=true; checked("writable-sysfs",0);
    n1_setup(true); pair(9,1,3); bad_id=true; checked("unknown-mount-id",0);
    n1_setup(true); pair(9,1,3); n1_wrong_reason_mount=true;
    checked("different-reason-mount-id",0); n1_wrong_reason_mount=false;
    n1_setup(true); pair(9,1,3); chunk_read=true; checked("both-fragmented-complete",4);
    n1_setup(true); pair(9,1,3); property_error=true; checked("status-eof-error",0);
    n1_setup(true); pair(9,1,3); property_error=true; n1_reason_only=true;
    checked("reason-eof-error",0);
    n1_setup(true); pair(9,1,3); property_error=true; n1_reason_only=true; sample_reads=1;
    checked("reason-initial-read-error",0);
    n1_setup(true); pair(9,1,3); release="7.3.0-rc6-g01ace3b60993";
    checked("old-release-rejected-before-open",15); assert(!opens && queries==1);
    n1_setup(true); pair(9,1,3); release="7.3.0-rc6-g991ea663ec98-extra";
    checked("release-prefix-not-enough",15); assert(!opens);
    n1_setup(true); pair(9,1,3); release="oneli-round40-fixture-not-a-kernel";
    checked("fixture-release-rejected-before-open",15); assert(!opens);
    n1_setup(true); pair(9,1,3); uname_fail=true;
    checked("uname-failed-before-open",15); assert(!opens);
    n1_setup(true); pair(9,1,3); unterminated=true;
    checked("unterminated-uname-before-open",15); assert(!opens);
}

static void n1_ipc(void)
{
    /* Same real bounded child path as R42, separately block each record. */
    for (int reason=0;reason<2;++reason) {
        n1_setup(true); pair(9,1,3); block_read=true; n1_reason_only=reason;
        int witness[2];assert(!__real_pipe2(witness,O_NONBLOCK|O_CLOEXEC));notify_fd=witness[1];
        int64_t start=now_ms();assert(start>=0);
        assert(collect(start+500,n1_observe)==OBS_TIMEOUT);
        unsigned char marker=0;assert(__real_read(witness[0],&marker,1)==1 && marker==1);
        close(witness[0]);close(witness[1]);notify_fd=-1;
        assert(now_ms()-start<2000 && kills==1 && waits==1 && real_child>0);
        int status;pid_t child=__real_waitpid(real_child,&status,0);
        assert(child==real_child||(child==-1&&errno==ECHILD));
        clear_tree();pass(reason?"blocked-reason-bounded":"blocked-status-bounded");
    }
    n1_setup(true); pair(9,1,12);
    int64_t start=now_ms();assert(start>=0);
    assert(n1_slot(collect(start+500,n1_observe))==13);
    int status;pid_t child=__real_waitpid(real_child,&status,0);
    assert(child==real_child||(child==-1&&errno==ECHILD));
    clear_tree();pass("real-worker-pair-result");
    reset();fake_time=fake_ipc=true;reported=n1_encoded(4);fake_finish=9999;
    assert(n1_slot(collect(tick+OBSERVE_MS,n1_observe))==4);pass("worker-just-before-cutoff");
    reset();fake_time=fake_ipc=true;reported=n1_encoded(4);fake_finish=10000;
    assert(n1_slot(collect(tick+OBSERVE_MS,n1_observe))==0);pass("worker-at-cutoff-rejected");
    reset();fake_time=fake_ipc=true;pipe_fail=true;
    assert(n1_slot(collect(tick+OBSERVE_MS,n1_observe))==0);pass("worker-pipe-failure");
    reset();fake_time=fake_ipc=true;fork_fail=true;
    assert(n1_slot(collect(tick+OBSERVE_MS,n1_observe))==0);pass("worker-fork-failure");
    reset();fake_time=fake_ipc=true;poll_fail=true;
    assert(n1_slot(collect(tick+OBSERVE_MS,n1_observe))==0);pass("worker-poll-failure");
    reset();fake_time=fake_ipc=true;read_fail=true;
    assert(n1_slot(collect(tick+OBSERVE_MS,n1_observe))==0);pass("worker-read-failure");
    reset();fake_time=fake_ipc=true;reported=(enum result)255;
    assert(n1_slot(collect(tick+OBSERVE_MS,n1_observe))==0);pass("worker-invalid-value");
}

static void timing(void)
{
    /* Independent explicit R46 table; test exact endpoints in milliseconds,
     * every retry endpoint and all gaps, not a nearest-slot decoder. */
    static const int seconds[] = {15,41,67,93,119,145,171,197,
                                  223,249,275,301,327,353,379,405};
    for (unsigned slot=0;slot<16;++slot) {
        char label[64];snprintf(label,sizeof(label),"slot-%u-deadline-windows",slot);
        enum result report=n1_encoded(slot);
        assert(n1_slot(report)==slot);
        int64_t t=1000+(int64_t)seconds[slot]*1000;
        assert(n1_deadline(1000,10999,report)==t);
        assert(n1_deadline(1000,11000,report)==16000);
        reset();fake_time=true;assert(until_ms(t)&&tick==t);
        int64_t center=(seconds[slot]+23)*1000;
        assert(n1_host_slot(center-5001,true,true,false)==-1);
        assert(n1_host_slot(center-5000,true,true,false)==(int)slot);
        assert(n1_host_slot(center,true,true,false)==(int)slot);
        assert(n1_host_slot(center+5000,true,true,false)==(int)slot);
        assert(n1_host_slot(center+5001,true,true,false)==-1);
        for(int d=-5000;d<=5000;++d)
            assert(n1_host_slot(center+15000+d,true,true,false)==-1);
        pass(label);
    }
    /* Entire finite observation domain at 1 ms granularity, with an
     * independent explicit table and only normal windows accepted. */
    for(int ms=0;ms<=450000;++ms) {
        int want=-1;
        for(unsigned slot=0;slot<16;++slot)
            if(abs(ms-(seconds[slot]+23)*1000)<=5000)want=(int)slot;
        assert(n1_host_slot(ms,true,true,false)==want);
    }
    pass("all-host-window-ms");
    assert(n1_host_slot(90000,false,true,false)==-1);
    assert(n1_host_slot(90000,true,false,false)==-1);
    assert(n1_host_slot(90000,true,true,true)==-1);
    assert(n1_host_slot(-1,true,true,false)==-1);
    assert(n1_host_slot(INT64_MAX,true,true,false)==-1);
    assert(n1_deadline(-1,0,n1_encoded(1))==-1);
    assert(n1_deadline(INT64_MAX,INT64_MAX,n1_encoded(1))==-1);
    assert(n1_deadline(1000,999,n1_encoded(1))==16000);
    pass("timing-invalid-clock-and-host-evidence");
}

int main(void)
{
    assert(!strcmp(EXPECTED_RELEASE,"7.3.0-rc6-g991ea663ec98"));
    canonical_matrix(); malformed(); paths_and_io(); n1_ipc(); timing();
    for (size_t i=0;i<sizeof(n1_replayed)/sizeof(n1_replayed[0]);++i) {
        char label[64];snprintf(label,sizeof(label),"accepted-qemu-record-%zu",i);
        n1_setup(true);
        pair(n1_replayed[i][0],n1_replayed[i][1],n1_replayed[i][2]);
        checked(label,n1_replayed[i][3]);
    }
    printf("N1_CONSUMER_HOST_PASS cases=%u\n",cases);
    return 0;
}
