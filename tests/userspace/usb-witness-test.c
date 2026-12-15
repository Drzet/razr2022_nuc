
#define SITE FW "/oneli_fdt_site"
static void triple(unsigned s,unsigned v,unsigned r,unsigned f)
{
    pair(s,v,r);char b[32];int n=snprintf(b,sizeof(b),"v1 %u %u %u\n",s,v,f);
    assert(n>0&&n<(int)sizeof(b));put(SITE,b,(size_t)n);
}
struct trace { int terminal,count;int64_t first,second; };
static struct trace parent_trace(void)
{
    fake_time=fake_ipc=handset_fake=true;
    switch(setjmp(finish)){
    case 0:assert(witness_parent()==2);terminal=3;break;
    case 1:terminal=1;break;
    case 2:terminal=2;break;
    default:assert(0);
    }
    assert(kills==waits&&w.blocking_parent_waits==0);
    return (struct trace){terminal,reboots,reboots?reboot_at[0]:0,reboots>1?reboot_at[1]:0};
}
static void trace_expect(struct trace t,int end,int n,int64_t first,int64_t second)
{
    assert(t.terminal==end&&t.count==n&&t.first==first&&t.second==second);
}
static void prep(void){handset_reset();model_reset();}
static void passed(const char *label){++checked_cases;pass(label);}
static void clean_native(const char *label)
{
    struct trace t=parent_trace();trace_expect(t,1,1,42000,0);
    assert(w.launched&&w.launches==1&&w.bytes<=FRAME_BYTES&&w.copies<=1);
    passed(label);
}
static void gates(void)
{
    prep();enable_witness=false;trace_expect(parent_trace(),1,1,42000,0);
    assert(!w.launches);passed("baseline-control");
    prep();clean_native("native-normal");
    assert(w.fresh_frame&&w.exited&&w.reaped&&!w.cfg&&!w.bound&&!w.tty&&w.modules==3);
    for(int i=0;i<ACTIONS;++i)assert(w.calls[i]==1);
    /* Real disposable files and exact accepted triple/root gate, then
     * simulate accepted one-byte worker results through parent. */
    for(unsigned n=0;n<2;++n){
        tree(n);triple(n?1:6,1,0,n?0:3);
        enum result identity=handset_identity();assert(!handset_record_opens);
        enum result report=site_observe(identity);assert(report==SELECTED);
        clear_tree();prep();handset_identity_result=identity;handset_report=report;
        trace_expect(parent_trace(),1,1,42000,0);
        assert(w.launches==n);passed(n?"real-native-triple":"real-stock-triple-no-witness");
    }
    prep();handset_identity_result=BOUNDS_INVALID;returning_reboots=1;
    trace_expect(parent_trace(),1,2,42000,57000);assert(!w.launches);
    passed("fallback-returned-restart-no-witness");
    prep();handset_identity_result=BOUNDS_INVALID;returning_reboots=2;
    trace_expect(parent_trace(),2,2,42000,57000);assert(!w.launches);
    passed("fallback-two-returned-restarts-hold");
    for(unsigned i=0;i<5;++i){
        bool native=i!=1;
        tree(native);triple(i==0?6:1,1,0,i==0?1:0);
        if(i==2)PUT(SITE,"v1 1 1 1\n");
        if(i==3)release="7.3.0-rc6-g931a386b0fe0";
        if(i==4)PUT(OF "/compatible","motorola,oneli\0moto,oneli\0");
        enum result identity=handset_identity(),report=BAD_RECORD;
        if(identity==SELECTED||identity==BOUNDS_INVALID)report=site_observe(identity);
        clear_tree();prep();handset_identity_result=identity;handset_report=report;
        trace_expect(parent_trace(),2,0,0,0);assert(!w.launches);
        char name[64];snprintf(name,sizeof(name),"incoherent-or-invalid-%u",i);passed(name);
    }
    for(unsigned i=0;i<5;++i){
        prep();
        if(i==0)handset_identity_ms=10000;
        if(i==1){handset_identity_ms=3000;handset_observation_ms=7000;}
        if(i==2)bad_clock=true;
        if(i==3)handset_report=OTHER_RELEASE;
        if(i==4)handset_report=BAD_RECORD;
        trace_expect(parent_trace(),2,0,0,0);assert(!w.launches);
        char name[64];snprintf(name,sizeof(name),"late-or-failed-gate-%u",i);passed(name);
    }
}
static void faults(void)
{
    for(unsigned f=BLOCK;f<=EXIT_EARLY;++f)for(unsigned i=0;i<ACTIONS;++i){
        prep();plan.at=(enum action)i;plan.fault=(enum fault)f;
        char name[96];snprintf(name,sizeof(name),"fault-%u-%s",f,actions[i]);
        clean_native(name);
        assert(w.calls[i]==1&&w.uncertain);
        if(f==BLOCK){
            assert(w.blocked&&w.alive&&w.stop_requested&&!w.reaped);
            witness_tick(1000+57000);
            assert(w.blocked&&w.alive&&!w.exited&&!w.reaped);
        }else assert(w.exited&&w.reaped);
        if(i<MOD_ACM)assert(w.modules==i);
        if(i<BIND)assert(!w.calls[BIND]);
        if(i<TTY_OPEN)assert(!w.calls[TTY_OPEN]);
        assert(w.calls[UNBIND]<=1&&w.calls[CFG_REMOVE]<=1);
    }
    for(unsigned i=UDC_WRONG;i<=UDC_NONE;++i){
        prep();plan.udc=(enum udc_kind)i;
        char name[64];snprintf(name,sizeof(name),"reject-udc-%u",i);clean_native(name);
        assert(w.failed&&!w.calls[CFG_CREATE]&&!w.calls[BIND]&&!w.calls[TTY_OPEN]);
    }
    prep();plan.bad_port=true;clean_native("reject-port-identity");
    assert(w.failed&&!w.calls[TTY_OPEN]&&w.calls[UNBIND]==1&&!w.bound);
    prep();plan.launch_fail=true;trace_expect(parent_trace(),1,1,42000,0);
    assert(w.launches==1&&!w.launched);passed("launch-failure-independent");
    prep();plan.race_at_deadline=true;clean_native("exit-at-deadline-race");
    assert(w.exited&&w.reaped&&w.child_exit_at==w.deadline&&!w.uncertain);
    prep();plan.race_at_deadline=true;bad_sleep=true;
    trace_expect(parent_trace(),2,0,0,0);assert(w.launches==1);passed("late-sleep-failure-hold");
    prep();handset_early_sleep=true;
    trace_expect(parent_trace(),2,0,0,0);assert(w.launches==1);passed("early-wake-hold");
}
static void hosts(void)
{
    for(unsigned i=HOST_READY;i<=HOST_ENQUEUE_ONLY;++i){
        prep();plan.host=(enum host_kind)i;char label[64];
        snprintf(label,sizeof(label),"host-%u",i);clean_native(label);
        bool want=i==HOST_READY||i==HOST_PARTIAL||i==HOST_AGAIN;
        assert(w.fresh_frame==want&&w.exited&&!w.bound&&!w.tty&&!w.cfg);
        if(i==HOST_PARTIAL||i==HOST_AGAIN)assert(w.attempts>1);
        if(i==HOST_NONE||i==HOST_LATE||i==HOST_AGAIN_FOREVER)assert(!w.bytes);
        if(i==HOST_ENQUEUE_ONLY)assert(w.bytes==FRAME_BYTES&&!w.host_bytes);
        assert(w.attempts<=80);
    }
    char b[4*FRAME_BYTES];for(unsigned i=0;i<4;++i)memcpy(b+i*FRAME_BYTES,frame,FRAME_BYTES);
    for(unsigned i=1;i<=3;++i)assert(host_accept(b,i*FRAME_BYTES,true,true));
    assert(!host_accept(b,sizeof(b),true,true)&&!host_accept(b,FRAME_BYTES-1,true,true));
    assert(!host_accept(b,FRAME_BYTES,false,true)&&!host_accept(b,FRAME_BYTES,true,false));
    b[0]='X';assert(!host_accept(b,FRAME_BYTES,true,true));passed("fixed-frame-fresh-complete-only");
}
static void restart_independence(void)
{
    /* Every blocking phase crossed with ordinary/retry/hold variants.
     * The independent mock hook never modifies the parent clock. */
    for(unsigned i=0;i<ACTIONS;++i)for(unsigned variant=0;variant<6;++variant){
        prep();plan.at=(enum action)i;plan.fault=BLOCK;
        int end=1,count=1;int64_t second=0;
        if(variant==1){returning_reboots=1;retry_interrupts=1;count=2;second=57000;}
        if(variant==2){returning_reboots=2;end=2;count=2;second=57000;}
        if(variant==3){returning_reboots=1;retry_fail=true;end=2;}
        if(variant==4){returning_reboots=1;handset_short_retry=true;end=2;}
        if(variant==5){returning_reboots=1;return_latency_ms=1375;count=2;second=58375;}
        trace_expect(parent_trace(),end,count,42000,second);
        assert(w.blocked&&w.alive&&!w.reaped&&w.stop_requested);
        char label[96];snprintf(label,sizeof(label),"blocked-%s-restart-%u",actions[i],variant);passed(label);
    }
    prep();interrupts=2;clean_native("parent-absolute-eintr");
    prep();handset_identity_ms=3000;handset_observation_ms=6999;clean_native("shared-cutoff-just-before");
}
int main(void)
{
    assert(!strcmp(EXPECTED_RELEASE,"7.3.0-rc6-g781ee925acae"));
    gates();faults();hosts();restart_independence();
    printf("USB_WITNESS_MODEL_PASS cases=%u\n",checked_cases);
    return 0;
}
