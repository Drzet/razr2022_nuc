/* SPDX-License-Identifier: GPL-2.0-only */
/* Appended after the accepted wrapped handset fixture. The exact production
 * entry is included before run_main; no standalone reboot is executed. */

static unsigned oracle(unsigned s,unsigned v,unsigned r)
{
    if(s==0 || s>12 || v>1) return 0;
    if(s==9) return v==1 && r>=1 && r<=12 ? 11 : 0;
    if(r!=0) return 0;
    if(s==1) return v==1 ? 1 : 0;
    if(s==2 && !v) return 2;
    if(s==3 && !v) return 3;
    return v==1 ? s+2 : 0;
}
static void all_pairs(void)
{
    unsigned count=0;
    for(unsigned s=0;s<=13;++s)
        for(unsigned v=0;v<=2;++v)
            for(unsigned r=0;r<=14;++r){
                char a[32],b[32];
                int an=snprintf(a,sizeof(a),"v1 %u %u\n",s,v);
                int bn=snprintf(b,sizeof(b),"v1 %u %u %u\n",s,v,r);
                unsigned got=n1_slot(status_records((unsigned char*)a,an,(unsigned char*)b,bn));
                assert(got==oracle(s,v,r));
                ++count;
            }
    assert(count==630);
    pass("630-canonical-and-out-of-range-status-reason-combinations");
}
static void profile_run(const char *label,int terminal_expected,int count,int first,int second)
{
    char prefixed[128];
    assert(snprintf(prefixed,sizeof(prefixed),"profile-%s",label)<(int)sizeof(prefixed));
    run_main(prefixed,terminal_expected,count,first,second);
}
static void observed_profile(const char *label,unsigned want,bool contradiction)
{
    enum result identity=handset_identity(),report=BAD_RECORD;
    assert(!handset_record_opens);
    bool known=identity==SELECTED||identity==BOUNDS_INVALID;
    if(known)report=status_observe();
    assert(n1_slot(report)==(identity==OTHER_RELEASE?0:want));
    assert(!known||coherent(identity,report)==!contradiction);
    clear_tree();handset_reset();
    handset_identity_result=identity;handset_report=report;
    if(contradiction||(!known&&identity!=OTHER_RELEASE))profile_run(label,2,0,0,0);
    else profile_run(label,1,1,identity==OTHER_RELEASE?405:15+26*(int)want,0);
    assert(pipe_calls==(known?2:1));
}
static void profile_reads(void)
{
    tree(true);pair(1,1,0);observed_profile("selected-native-slot1",1,false);
    tree(false);pair(2,0,0);observed_profile("bounds-invalid-slot2",2,false);
    tree(false);pair(3,0,0);observed_profile("malformed-invalid-slot3",3,false);
    for(unsigned s=2;s<=12;++s){
        if(s==9)continue;
        char label[64];snprintf(label,sizeof(label),"valid-status-%u-slot-%u",s,s+2);
        tree(false);pair(s,1,0);observed_profile(label,s+2,false);
    }
    for(unsigned r=1;r<=12;++r){
        char label[64];snprintf(label,sizeof(label),"unsupported-reason-%u-slot11",r);
        tree(false);pair(9,1,r);observed_profile(label,11,false);
    }
    tree(false);pair(9,1,0);observed_profile("unsupported-zero-reason-slot0",0,false);
    tree(false);pair(9,1,13);observed_profile("unsupported-unknown-reason-slot0",0,false);
    tree(false);pair(9,0,3);observed_profile("unsupported-invalid-slot0",0,false);
    tree(false);pair(6,1,1);observed_profile("non9-nonzero-reason-slot0",0,false);
    tree(false);pair(13,1,0);observed_profile("unknown-status-slot0",0,false);
    tree(false);pair(0,0,0);observed_profile("unrun-slot0",0,false);
    tree(false);pair(5,0,0);observed_profile("invalid-memory-slot0",0,false);
    tree(false);pair(6,1,0);PUT(REASON,"v1 5 1 0\n");
    observed_profile("inconsistent-record-slot0",0,false);
    tree(false);pair(6,1,0);PUT(REASON,"v1 6 1 00\n");
    observed_profile("noncanonical-reason-slot0",0,false);
    tree(false);pair(5,1,0);PUT(REASON,"v1 5 1 0");
    observed_profile("truncated-reason-slot0",0,false);
    tree(false);pair(5,1,0);rm(STATUS,false);observed_profile("missing-status-slot0",0,false);
    tree(false);pair(5,1,0);rm(REASON,false);observed_profile("missing-reason-slot0",0,false);
    tree(false);pair(6,1,0);rm(REASON,false);link_at(REASON,"oneli_fdt_status");
    observed_profile("reason-symlink-slot0",0,false);
    tree(false);pair(6,1,0);property_error=true;observed_profile("read-error-slot0",0,false);
    tree(false);pair(6,1,0);PUT(REASON,"v2 6 1 0\n");observed_profile("unknown-version-slot0",0,false);
    tree(false);pair(6,1,0);PUT(REASON,"v1 6 1 0\nx");observed_profile("trailing-byte-slot0",0,false);
    tree(false);pair(6,1,0);PUT(REASON,"v1 6 1\0 0\n");observed_profile("embedded-nul-slot0",0,false);
    tree(false);pair(6,1,0);PUT(REASON,"v1 6 1 123456789\n");observed_profile("oversized-reason-slot0",0,false);
    tree(false);pair(6,1,0);chunk_read=true;observed_profile("fragmented-chosen-slot8",8,false);
    tree(false);pair(1,1,0);observed_profile("selected-on-stock-hold",1,true);
    tree(true);pair(5,1,0);observed_profile("memory-on-native-hold",7,true);
    tree(true);pair(1,1,0);release="7.3.0-rc6-g991ea663ec98";
    observed_profile("old-release-native-slot15",0,false);
    tree(false);pair(6,1,0);release="7.3.0-rc6-g991ea663ec98";
    observed_profile("old-release-stock-slot15",0,false);
    tree(true);pair(1,1,0);uname_fail=true;observed_profile("uname-failure-slot15",0,false);
    tree(false);pair(6,1,0);unterminated=true;observed_profile("unterminated-release-slot15",0,false);
    tree(false);pair(6,1,0);writable=true;observed_profile("writable-sysfs-hold",0,false);
    tree(false);pair(6,1,0);bad_id=true;observed_profile("unknown-mount-hold",0,false);
    tree(false);pair(6,1,0);nonram=true;observed_profile("nonram-root-hold",0,false);
    tree(false);pair(6,1,0);bad_class=true;observed_profile("foreign-of-hold",0,false);
    tree(false);pair(6,1,0);PUT(OF "/compatible","unknown,board\0");
    observed_profile("unknown-root-hold",0,false);
    tree(false);pair(6,1,0);PUT(OF "/qcom,board-id","\0\0\0\x45\0\0\x40\0");
    observed_profile("wrong-board-hold",0,false);
    tree(false);pair(6,1,0);PUT(OF "/qcom,msm-id","\0\0\2\x13\0\1\0\0");
    observed_profile("wrong-soc-hold",0,false);
    tree(false);pair(6,1,0);assert(handset_identity()==BOUNDS_INVALID);
    release="7.3.0-rc6-g991ea663ec98";
    assert(status_observe()==OTHER_RELEASE&&!handset_record_opens);clear_tree();
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=OTHER_RELEASE;
    run_main("old-release-second-worker-slot15",1,1,405,0);
}
int main(void)
{
    assert(!strcmp(EXPECTED_RELEASE,"7.3.0-rc6-gf7de4e49f691"));
    /* Existing tests exercise original reason observations and every
     * transport slot/deadline in the exact new entry. */
    actual_reads();timing_and_reset();
    all_pairs();profile_reads();
    printf("STATUS_PROFILE_HOST_PASS cases=%u\n",cases);
    return 0;
}
