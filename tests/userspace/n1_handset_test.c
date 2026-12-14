/* SPDX-License-Identifier: GPL-2.0-only */
/* Appended to the disposable R42 host fixture. Never run on hardware. */
#include "n1_consumer.h"
#include "../../userspace/n1-handset/handset.h"

#define OF FW "/devicetree/base"
#define REASON FW "/oneli_fdt_reason"
static const unsigned char native_compat[]="motorola,oneli\0qcom,sm8475";
static const unsigned char stock_compat[]="qcom,cape-mtp\0qcom,cape\0qcom,mtp\0moto,oneli";
static const unsigned char board_id[]={0,0,0,0x45,0,0,0xc0,0};
static const unsigned char msm_id[]={0,0,2,0x12,0,1,0,0};
static const unsigned char two[]={0,0,0,2};

int __real_openat(int,const char *,int,...);
int __wrap_openat(int fd,const char *name,int flags,...)
{
    assert(!(flags&(O_CREAT|O_WRONLY|O_RDWR)));
    assert(flags&O_NOFOLLOW);
    char p[1024];fd_path(fd,p);
    if(!strcmp(name,"oneli_fdt_status")||!strcmp(name,"oneli_fdt_reason"))
        ++handset_record_opens;
    return __real_openat(fd,name,flags);
}
static void put(const char *suffix,const void *data,size_t n)
{
    char p[1024];path(p,suffix);
    FILE *f=fopen(p,"wb");
    assert(f && fwrite(data,1,n,f)==n && !fclose(f));
}
#define PUT(s,v) put(s,v,sizeof(v)-1)
static void handset_reset(void)
{
    reset();
    handset_fake=handset_early_sleep=handset_short_retry=false;
    handset_identity_result=SELECTED;handset_report=n1_encoded(1);
    handset_identity_ms=100;handset_observation_ms=200;
    handset_record_opens=0;
}
static void tree(bool native)
{
    handset_reset();setup(true);
    mk(FW "/devicetree");mk(OF);
    if(native)put(OF "/compatible",native_compat,sizeof(native_compat));
    else {
        put(OF "/compatible",stock_compat,sizeof(stock_compat));
        put(OF "/qcom,board-id",board_id,sizeof(board_id));
        put(OF "/qcom,msm-id",msm_id,sizeof(msm_id));
        put(OF "/#address-cells",two,sizeof(two));
        put(OF "/#size-cells",two,sizeof(two));
    }
}
static void pair(unsigned s,unsigned v,unsigned r)
{
    char a[32],b[32];
    int an=snprintf(a,sizeof(a),"v1 %u %u\n",s,v);
    int bn=snprintf(b,sizeof(b),"v1 %u %u %u\n",s,v,r);
    assert(an>0&&an<(int)sizeof(a)&&bn>0&&bn<(int)sizeof(b));
    status_bytes(a,(size_t)an);put(REASON,b,(size_t)bn);
}
static void identity_case(const char *label,enum result want)
{
    assert(handset_identity()==want);
    assert(!handset_record_opens);
    clear_tree();pass(label);
}
static void observation_case(const char *label,unsigned expected,bool consistent)
{
    enum result identity=handset_identity();
    assert(identity==SELECTED||identity==BOUNDS_INVALID);
    assert(!handset_record_opens);
    enum result report=n1_observe();
    assert(n1_slot(report)==expected && coherent(identity,report)==consistent);
    clear_tree();pass(label);
}
static void actual_reads(void)
{
    tree(true);identity_case("native-exact-identity",SELECTED);
    tree(false);identity_case("stock-exact-board-and-soc",BOUNDS_INVALID);
    tree(false);release="7.3.0-rc6-g01ace3b60993";
    identity_case("known-stock-other-release",OTHER_RELEASE);
    tree(true);uname_fail=true;identity_case("known-native-uname-failure",OTHER_RELEASE);
    tree(true);unterminated=true;identity_case("known-native-unterminated-release",OTHER_RELEASE);
    tree(true);PUT(OF "/compatible","motorola,oneli\0qcom,sm8475");
    identity_case("unterminated-compatible",SYS_UNSAFE);
    tree(true);PUT(OF "/compatible","linux,dummy-virt\0moto,oneli\0");
    identity_case("emulator-mixed-rejected",SYS_UNSAFE);
    tree(false);PUT(OF "/compatible","motorola,oneli\0moto,oneli\0");
    identity_case("mixed-native-stock",SYS_UNSAFE);
    tree(false);PUT(OF "/compatible","moto,oneli-extra\0");
    identity_case("substring-not-identity",SYS_UNSAFE);
    tree(false);PUT(OF "/compatible","moto,oneli\0moto,oneli\0");
    identity_case("duplicate-compatible",SYS_UNSAFE);
    tree(false);PUT(OF "/compatible","moto,oneli\0\0");
    identity_case("empty-compatible-token",SYS_UNSAFE);
    tree(false);PUT(OF "/qcom,board-id","\0\0\0\x45\0\0\x40\0");
    identity_case("wrong-board-revision",SYS_UNSAFE);
    tree(false);PUT(OF "/qcom,msm-id","\0\0\2\x13\0\1\0\0");
    identity_case("wrong-msm",SYS_UNSAFE);
    tree(false);rm(OF "/qcom,msm-id",false);
    identity_case("absent-msm",SYS_UNSAFE);
    tree(false);PUT(OF "/qcom,msm-id","\0\0\2\x12\0\1\0");
    identity_case("truncated-msm",SYS_UNSAFE);
    tree(false);PUT(OF "/#address-cells","\0\0\0\1");
    identity_case("wrong-cell-width",SYS_UNSAFE);
    tree(false);rm(OF "/qcom,board-id",false);
    link_at(OF "/qcom,board-id","qcom,msm-id");
    identity_case("board-symlink",SYS_UNSAFE);
    tree(true);rm(OF "/compatible",false);link_at(OF "/compatible","../base");
    identity_case("compatible-symlink",SYS_UNSAFE);
    tree(true);rm(OF "/compatible",false);rm(OF,true);link_at(OF,".");
    identity_case("base-symlink",SYS_UNSAFE);
    tree(true);writable=true;identity_case("writable-sysfs",SYS_UNSAFE);
    tree(true);nonram=true;identity_case("nonram-root",SYS_UNSAFE);
    tree(true);bad_id=true;identity_case("unverified-mount-id",SYS_UNSAFE);
    tree(true);bad_class=true;identity_case("foreign-of-filesystem",SYS_UNSAFE);
    tree(true);pair(1,1,0);observation_case("selected-pair-native",1,true);
    tree(false);pair(1,1,0);observation_case("selected-pair-stock-contradiction",1,false);
    tree(true);pair(9,1,3);observation_case("fallback-pair-native-contradiction",4,false);
    tree(false);pair(4,1,0);observation_case("identity-fallback-pair",14,true);
    tree(false);pair(2,0,0);observation_case("bounds-fallback-pair",14,true);
    tree(false);pair(3,0,0);observation_case("malformed-fallback-pair",14,true);
    for(unsigned r=1;r<=12;++r){
        char label[64];snprintf(label,sizeof(label),"stock-reason-%u",r);
        tree(false);pair(9,1,r);observation_case(label,r+1,true);
    }
    tree(false);pair(9,1,13);observation_case("unknown-reason-slot0",0,true);
    tree(false);pair(9,0,3);observation_case("invalid-valid-slot0",0,true);
    tree(false);pair(9,1,0);observation_case("zero-reason-slot0",0,true);
    tree(false);pair(9,1,3);PUT(REASON,"v1 8 1 3\n");
    observation_case("inconsistent-pair-slot0",0,true);
    tree(true);pair(1,1,0);rm(REASON,false);
    observation_case("missing-reason-slot0",0,true);
    tree(false);pair(9,1,3);PUT(REASON,"v1 9 1 3");
    observation_case("truncated-reason-slot0",0,true);
    tree(false);pair(9,1,3);rm(REASON,false);link_at(REASON,"oneli_fdt_status");
    observation_case("reason-symlink-slot0",0,true);
    tree(false);pair(9,1,3);chunk_read=true;
    observation_case("fragmented-both-records",4,true);
    tree(false);pair(9,1,3);property_error=true;
    observation_case("status-eof-error-slot0",0,true);
}
static void run_main(const char *label,int want_terminal,int count,int first,int second)
{
    fake_time=fake_ipc=handset_fake=true;
    switch(setjmp(finish)){
    case 0:assert(handset_main()==2);terminal=3;break;
    case 1:terminal=1;break;
    case 2:terminal=2;break;
    default:assert(0);
    }
    assert(terminal==want_terminal&&reboots==count);
    if(count)assert(reboot_at[0]==1000+(int64_t)first*1000);
    if(count==2)assert(reboot_at[1]==1000+(int64_t)second*1000);
    assert(kills==waits);
    pass(label);
}
static void timing_and_reset(void)
{
    static const int secs[]={15,41,67,93,119,145,171,197,223,249,275,301,327,353,379,405};
    for(unsigned slot=0;slot<16;++slot){
        char label[64];snprintf(label,sizeof(label),"slot-%u-ordinary-restart",slot);
        handset_reset();
        handset_identity_result=slot==15?OTHER_RELEASE:slot==1?SELECTED:BOUNDS_INVALID;
        handset_report=n1_encoded(slot);
        run_main(label,1,1,secs[slot],0);
        assert(pipe_calls==(slot==15?1:2));
        assert(n1_host_slot((secs[slot]+23)*1000,true,true,false)==(int)slot);
    }
    handset_reset();mock_pid=2;run_main("not-pid1",3,0,0,0);assert(!pipe_calls);
    handset_reset();bad_clock=true;run_main("initial-clock-fail-hold",2,0,0,0);assert(!pipe_calls);
    handset_reset();handset_identity_result=SYS_UNSAFE;
    run_main("unknown-identity-hold",2,0,0,0);assert(pipe_calls==1);
    handset_reset();pipe_fail=true;run_main("identity-pipe-fail-hold",2,0,0,0);
    handset_reset();handset_identity_ms=10000;
    run_main("identity-cutoff-hold",2,0,0,0);assert(pipe_calls==1);
    handset_reset();handset_identity_ms=3000;handset_observation_ms=7000;
    run_main("shared-cutoff-observation-slot0",1,1,15,0);
    handset_reset();handset_identity_ms=3000;handset_observation_ms=6999;
    run_main("shared-cutoff-just-before",1,1,41,0);
    handset_reset();handset_identity_result=BOUNDS_INVALID;handset_report=n1_encoded(1);
    run_main("selected-on-stock-hold",2,0,0,0);
    handset_reset();handset_report=n1_encoded(4);
    run_main("fallback-on-native-hold",2,0,0,0);
    handset_reset();bad_sleep=true;run_main("absolute-sleep-failure-hold",2,0,0,0);
    handset_reset();handset_early_sleep=true;run_main("early-wake-hold",2,0,0,0);
    handset_reset();interrupts=2;run_main("absolute-eintr",1,1,41,0);
    handset_reset();returning_reboots=1;retry_interrupts=1;
    run_main("ordinary-retry-with-remainder",1,2,41,56);
    handset_reset();returning_reboots=2;
    run_main("two-returned-restarts-hold",2,2,41,56);
    handset_reset();returning_reboots=1;retry_fail=true;
    run_main("retry-sleep-failure-hold",2,1,41,0);
    handset_reset();returning_reboots=1;handset_short_retry=true;
    run_main("short-retry-hold",2,1,41,0);
}
int main(void)
{
    assert(!strcmp(EXPECTED_RELEASE,"7.3.0-rc6-g991ea663ec98"));
    actual_reads();timing_and_reset();
    printf("N1_HANDSET_HOST_PASS cases=%u\n",cases);
    return 0;
}
