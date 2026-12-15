/* SPDX-License-Identifier: GPL-2.0-only */
#define SITE FW "/oneli_fdt_site"
static void triple(unsigned s,unsigned v,unsigned r,unsigned f)
{
    pair(s,v,r);
    char a[32];int n=snprintf(a,sizeof(a),"v1 %u %u %u\n",s,v,f);
    assert(n>0&&n<(int)sizeof(a));put(SITE,a,(size_t)n);
}
static enum result expected(unsigned s,unsigned v,unsigned r,unsigned f,bool native)
{
    bool valid=(s==1&&v==1&&r==0)||
        (s>=2&&s<=12&&s!=9&&r==0&&(v==1||(!v&&(s==2||s==3))))||
        (s==9&&v==1&&r>=1&&r<=12);
    if(!valid)return BAD_RECORD;
    if(native!=(s==1))return SYS_UNSAFE;
    if(s==6&&v==1){
        if(f<1||f>14)return BAD_RECORD;
        return n1_encoded(CHOSEN_CONTROL?1:f==1?6:f==2?7:8);
    }
    if(f!=0)return BAD_RECORD;
    static const unsigned slots[]={0,1,2,3,4,5,0,9,10,11,12,13,14};
    return n1_encoded(CHOSEN_CONTROL?1:slots[s]);
}
static void matrix(void)
{
    unsigned count=0;
    for(unsigned s=0;s<=13;++s)for(unsigned v=0;v<=2;++v)
    for(unsigned r=0;r<=14;++r)for(unsigned f=0;f<=15;++f)
    for(unsigned n=0;n<2;++n){
        char a[32],b[32],c[32];
        int an=snprintf(a,sizeof(a),"v1 %u %u\n",s,v);
        int bn=snprintf(b,sizeof(b),"v1 %u %u %u\n",s,v,r);
        int cn=snprintf(c,sizeof(c),"v1 %u %u %u\n",s,v,f);
        assert(site_records(n?SELECTED:BOUNDS_INVALID,(unsigned char*)a,an,
            (unsigned char*)b,bn,(unsigned char*)c,cn)==expected(s,v,r,f,n));
        ++count;
    }
    assert(count==20160);pass("chosen-20160-triple-identity-combinations");
}
static void profile_run(const char *label,int end,int count,int first,int second)
{
    char buf[128];assert(snprintf(buf,sizeof(buf),"chosen-%s",label)<(int)sizeof(buf));
    run_main(buf,end,count,first,second);
}
static void exercise(const char *label,enum result identity,enum result report)
{
    handset_reset();handset_identity_result=identity;handset_report=report;
    bool known=identity==SELECTED||identity==BOUNDS_INVALID;
    unsigned slot=n1_slot(report);
    bool hold=(!known&&identity!=OTHER_RELEASE)||report==SYS_UNSAFE||
              (CHOSEN_CONTROL&&(identity==OTHER_RELEASE||report!=SELECTED))||
              (!CHOSEN_CONTROL&&known&&slot>=1&&slot<=14&&((identity==SELECTED)!=(slot==1)));
    if(hold)profile_run(label,2,0,0,0);
    else profile_run(label,1,1,identity==OTHER_RELEASE?405:15+26*(int)slot,0);
    assert(pipe_calls==(known?2:1));
}
static void observed(const char *label,enum result want)
{
    enum result identity=handset_identity(),report=BAD_RECORD;
    assert(!handset_record_opens);
    if(identity==SELECTED||identity==BOUNDS_INVALID)report=site_observe(identity);
    assert(report==want);
    clear_tree();exercise(label,identity,report);
}
static void reads(void)
{
    for(unsigned f=1;f<=14;++f){
        char label[64];snprintf(label,sizeof(label),"fallback-site-%u",f);
        tree(false);triple(6,1,0,f);observed(label,n1_encoded(CHOSEN_CONTROL?1:f==1?6:f==2?7:8));
    }
    /* All thirteen retained producer records, using handset root fixtures.
     * Three SELECTED cases are early-PI witnesses, not guest PID1. */
    static const unsigned replay[][4]={{4,1,0,0},{9,1,3,0},{9,1,4,0},
        {6,1,0,3},{6,1,0,2},{6,1,0,7},{5,1,0,0},{6,1,0,1},
        {6,1,0,2},{1,1,0,0},{1,1,0,0},{1,1,0,0},{6,1,0,11}};
    for(unsigned i=0;i<sizeof(replay)/sizeof(replay[0]);++i){
        const unsigned *p=replay[i];char label[64];snprintf(label,sizeof(label),"producer-%u",i);
        tree(p[0]==1);triple(p[0],p[1],p[2],p[3]);
        observed(label,expected(p[0],p[1],p[2],p[3],p[0]==1));
    }
    /* Exercise every status group through the real disposable files,
     * including both admitted validity variants and all known reasons. */
    for(unsigned s=1;s<=12;++s){
        if(s==6||s==9)continue;
        char label[64];snprintf(label,sizeof(label),"status-%u-valid",s);
        tree(s==1);triple(s,1,0,0);observed(label,expected(s,1,0,0,s==1));
        if(s==2||s==3){
            snprintf(label,sizeof(label),"status-%u-invalid",s);
            tree(false);triple(s,0,0,0);observed(label,expected(s,0,0,0,false));
        }
    }
    for(unsigned r=1;r<=12;++r){
        char label[64];snprintf(label,sizeof(label),"unsupported-reason-%u",r);
        tree(false);triple(9,1,r,0);observed(label,n1_encoded(CHOSEN_CONTROL?1:11));
    }
    tree(false);triple(6,1,0,0);observed("site-unavailable",BAD_RECORD);
    tree(false);triple(6,1,0,15);observed("site-out-of-range",BAD_RECORD);
    tree(false);triple(6,1,1,3);observed("nonzero-chosen-reason",BAD_RECORD);
    tree(false);triple(6,0,0,3);observed("invalid-chosen-validity",BAD_RECORD);
    tree(false);triple(5,1,0,3);observed("nonchosen-site",BAD_RECORD);
    tree(false);triple(9,1,13,0);observed("unknown-reason",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(SITE,"v1 5 1 3\n");observed("site-status-disagrees",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(SITE,"v1 6 0 3\n");observed("site-valid-disagrees",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(REASON,"v1 5 1 0\n");observed("reason-disagrees",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(SITE,"v2 6 1 3\n");observed("site-version",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(SITE,"v1 6 1 03\n");observed("site-leading-zero",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(SITE,"v1 6 1 +3\n");observed("site-sign",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(SITE,"v1 6 1 3");observed("site-truncated",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(SITE,"v1 6 1 3\nx");observed("site-trailing-byte",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(SITE,"v1 6 1\0 3\n");observed("site-embedded-nul",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(SITE,"v1 6 1 123456789\n");observed("site-oversized",BAD_RECORD);
    tree(false);triple(6,1,0,3);rm(SITE,false);observed("site-missing",BAD_RECORD);
    tree(false);triple(6,1,0,3);rm(SITE,false);link_at(SITE,"oneli_fdt_reason");observed("site-symlink",BAD_RECORD);
    tree(false);triple(6,1,0,3);rm(REASON,false);observed("reason-missing",BAD_RECORD);
    tree(false);triple(6,1,0,3);rm(STATUS,false);observed("status-missing",BAD_RECORD);
    tree(false);triple(6,1,0,3);chunk_read=true;observed("fragmented-triple",n1_encoded(CHOSEN_CONTROL?1:8));
    tree(true);triple(6,1,0,1);observed("site1-native-contradiction",SYS_UNSAFE);
    tree(false);triple(1,1,0,0);observed("selected-stock-contradiction",SYS_UNSAFE);
    tree(false);triple(6,1,0,3);release="7.3.0-rc6-g026dc9430077";observed("old-release-stock",BAD_RECORD);
    tree(true);triple(1,1,0,0);release="7.3.0-rc6-g026dc9430077";observed("old-release-native",BAD_RECORD);
    tree(false);triple(6,1,0,3);uname_fail=true;observed("uname-fail",BAD_RECORD);
    tree(false);triple(6,1,0,3);unterminated=true;observed("uname-unterminated",BAD_RECORD);
    tree(false);triple(6,1,0,3);writable=true;observed("writable-sysfs",BAD_RECORD);
    tree(false);triple(6,1,0,3);bad_id=true;observed("mount-id",BAD_RECORD);
    tree(false);triple(6,1,0,3);nonram=true;observed("nonram-root",BAD_RECORD);
    tree(false);triple(6,1,0,3);PUT(OF "/compatible","linux,dummy-virt\0moto,oneli\0");observed("virt-rejected",BAD_RECORD);
    tree(false);triple(6,1,0,3);assert(handset_identity()==BOUNDS_INVALID);
    release="7.3.0-rc6-gf7de4e49f691";
    assert(site_observe(BOUNDS_INVALID)==OTHER_RELEASE&&!handset_record_opens);
    clear_tree();exercise("second-release-gate",BOUNDS_INVALID,OTHER_RELEASE);
}
static void worker_and_reset(void)
{
    enum result positive=n1_encoded(CHOSEN_CONTROL?1:8);
    int d=CHOSEN_CONTROL?41:223;
    /* Wrong-root mapped slot must never schedule a reset, even if the
     * worker transport itself were inconsistent. */
    if(!CHOSEN_CONTROL){
        handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=SELECTED;
        profile_run("transport-selected-on-stock-hold",2,0,0,0);
        handset_reset();handset_identity_result=SELECTED;handset_report=n1_encoded(6);
        profile_run("transport-rejection-on-native-hold",2,0,0,0);
    }
    handset_reset();mock_pid=2;profile_run("not-pid1",3,0,0,0);
    handset_reset();bad_clock=true;profile_run("bad-clock",2,0,0,0);
    handset_reset();handset_identity_ms=10000;profile_run("identity-timeout",2,0,0,0);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=positive;
    handset_identity_ms=3000;handset_observation_ms=7000;
    profile_run("third-record-cutoff",CHOSEN_CONTROL?2:1,CHOSEN_CONTROL?0:1,15,0);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=positive;
    handset_identity_ms=3000;handset_observation_ms=6999;
    profile_run("third-record-before-cutoff",1,1,d,0);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=positive;bad_sleep=true;
    profile_run("sleep-failure",2,0,0,0);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=positive;handset_early_sleep=true;
    profile_run("early-wake",2,0,0,0);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=positive;interrupts=2;
    profile_run("absolute-eintr",1,1,d,0);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=positive;
    returning_reboots=1;retry_interrupts=1;profile_run("one-retry",1,2,d,d+15);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=positive;
    returning_reboots=2;profile_run("two-returns-hold",2,2,d,d+15);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=positive;
    returning_reboots=1;retry_fail=true;profile_run("retry-failed-hold",2,1,d,0);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=positive;
    returning_reboots=1;handset_short_retry=true;profile_run("short-retry-hold",2,1,d,0);

    /* Actual third-file blocking, not a synthetic timing-only result.
     * In the disposable wrapper block_read is restricted to the site file. */
    tree(false);triple(6,1,0,3);block_read=true;
    int witness[2];assert(!__real_pipe2(witness,O_NONBLOCK|O_CLOEXEC));notify_fd=witness[1];
    int64_t start=now_ms();assert(start>=0);
    assert(collect(start+500,observe_stock)==OBS_TIMEOUT);
    unsigned char marker=0;assert(__real_read(witness[0],&marker,1)==1&&marker==1);
    close(witness[0]);close(witness[1]);notify_fd=-1;
    assert(now_ms()-start<2000&&kills==1&&waits==1&&real_child>0);
    int st;pid_t child=__real_waitpid(real_child,&st,0);
    assert(child==real_child||(child==-1&&errno==ECHILD));
    clear_tree();pass("chosen-real-blocked-third-read-bounded");
}
int main(void)
{
    assert(!strcmp(EXPECTED_RELEASE,"7.3.0-rc6-g25d4c756069c"));
    actual_reads();matrix();reads();worker_and_reset();
    printf("DISCARD_PROFILE_HOST_PASS control=%d cases=%u\n",CHOSEN_CONTROL,cases);
    return 0;
}
