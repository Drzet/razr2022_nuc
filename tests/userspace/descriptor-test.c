
#define SITE FW "/oneli_fdt_site"
static void triple(unsigned s,unsigned v,unsigned r,unsigned f)
{
    pair(s,v,r);char b[32];int n=snprintf(b,sizeof(b),"v1 %u %u %u\n",s,v,f);
    assert(n>0&&n<(int)sizeof(b));put(SITE,b,(size_t)n);
}
static void fresh(void)
{
    handset_reset();model=(struct model){.fault=DESC_ACTIONS,.latency=20,
        .udc_count=1,.right_udc=true,.free_udc=true,.pins=true};
}
static void trace(const char *label,int term,int count,int first,int second)
{
    fake_time=fake_ipc=handset_fake=true;
    switch(setjmp(finish)){
    case 0:assert(descriptor_parent()==2);terminal=3;break;
    case 1:terminal=1;break;
    case 2:terminal=2;break;
    default:assert(0);
    }
    assert(terminal==term&&reboots==count&&kills==waits);
    if(count)assert(reboot_at[0]==1000+(int64_t)first*1000);
    if(count==2)assert(reboot_at[1]==1000+(int64_t)second*1000);
    pass(label);
}
static void zero_transport(void)
{
    assert(!model.launches&&!model.loads);
    for(unsigned i=0;i<DESC_ACTIONS;i++)assert(!model.calls[i]);
}
static void gate_tests(void)
{
    fresh();fake_time=fake_ipc=true;
    /* Actual disabled production launch must make no fork on fixture ID. */
    assert(DESCRIPTOR_LAB_APPROVED==0);
    descriptor_launch(SELECTED,SELECTED,1000,42000);assert(!model.launches&&real_child==-1);
    pass("fixture-identity-production-disabled");
    for(unsigned n=0;n<2;++n){
        tree(n);triple(n?1:6,1,0,n?0:3);
        enum result id=handset_identity(),report=site_observe(id);
        assert(report==SELECTED);
        clear_tree();fresh();handset_identity_result=id;handset_report=report;
        trace(n?"native-real-triple":"stock-real-triple-zero-transport",1,1,41,0);
        if(n){assert(model.success&&model.loads==3&&!model.mounted&&!model.bound&&!model.mountpoint);
            for(unsigned i=0;i<DESC_ACTIONS;i++)assert(model.calls[i]==1);}
        else zero_transport();
    }
    for(unsigned i=0;i<8;i++){
        tree(i!=1);triple(i==0?6:1,1,0,i==0?1:0);
        if(i==2)PUT(SITE,"v1 1 1 1\n");
        if(i==3)release="7.3.0-rc6-g931a386b0fe0";
        if(i==4)PUT(OF "/compatible","motorola,oneli\0moto,oneli\0");
        if(i==5)nonram=true;
        if(i==6)writable=true;
        if(i==7)rm(SITE,false);
        enum result id=handset_identity(),report=BAD_RECORD;
        if(id==SELECTED||id==BOUNDS_INVALID)report=site_observe(id);
        clear_tree();fresh();handset_identity_result=id;handset_report=report;
        char label[64];snprintf(label,sizeof(label),"invalid-gate-%u",i);
        trace(label,2,0,0,0);zero_transport();
    }
    for(unsigned i=0;i<5;i++){
        fresh();
        if(i==0)handset_identity_ms=10000;
        if(i==1){handset_identity_ms=3000;handset_observation_ms=7000;}
        if(i==2)bad_clock=true;
        if(i==3)handset_report=OTHER_RELEASE;
        if(i==4)handset_report=BAD_RECORD;
        char label[64];snprintf(label,sizeof(label),"late-or-failed-%u",i);
        trace(label,2,0,0,0);zero_transport();
    }
    fresh();handset_identity_result=BOUNDS_INVALID;returning_reboots=1;
    trace("stock-retry-no-transport",1,2,41,56);zero_transport();
    fresh();handset_identity_result=BOUNDS_INVALID;returning_reboots=2;
    trace("stock-hold-no-transport",2,2,41,56);zero_transport();
}
static void faults(void)
{
    for(unsigned i=0;i<DESC_ACTIONS;i++)for(unsigned f=1;f<=3;f++){
        fresh();model.fault=(enum desc_action)i;model.mode=f;
        char label[96];snprintf(label,sizeof(label),"fault-%s-%u",desc_actions[i],f);
        trace(label,1,1,41,0);
        assert(model.calls[i]==1&&model.uncertain&&model.launches==1);
        if(f==1)assert(model.blocked);
        if(f==1||f==3)for(unsigned j=i+1;j<DESC_ACTIONS;j++)assert(!model.calls[j]);
        if(i<LOAD_ACM)assert(model.loads<=2);
        if(i<BIND_UDC)assert(!model.calls[BIND_UDC]);
    }
    for(unsigned i=0;i<6;i++){
        fresh();
        if(i==0)model.udc_count=0;
        if(i==1)model.udc_count=2;
        if(i==2)model.right_udc=false;
        if(i==3)model.free_udc=false;
        if(i==4)model.pins=false;
        if(i==5)model.changed_udc=true;
        char label[64];snprintf(label,sizeof(label),"reject-input-%u",i);
        trace(label,1,1,41,0);assert(!model.calls[BIND_UDC]);
        if(i<5)assert(!model.loads);
    }
    fresh();model.fail_launch=true;trace("fork-failure-independent",1,1,41,0);
    assert(model.launches==1&&!model.loads);
    fresh();handset_identity_ms=3000;handset_observation_ms=6999;model.latency=1000;
    trace("pressured-deadline-no-late-bind",1,1,41,0);
    assert(!model.calls[BIND_UDC]);
    fresh();bad_sleep=true;trace("parent-sleep-fail-hold",2,0,0,0);
    fresh();handset_early_sleep=true;trace("parent-early-wake-hold",2,0,0,0);
    fresh();interrupts=2;trace("parent-eintr",1,1,41,0);
    for(unsigned i=0;i<DESC_ACTIONS;i++)for(unsigned v=0;v<4;v++){
        fresh();model.fault=(enum desc_action)i;model.mode=1;returning_reboots=1;
        int term=1,count=2;
        if(v==0)retry_interrupts=1;
        if(v==1){returning_reboots=2;term=2;}
        if(v==2){retry_fail=true;term=2;count=1;}
        if(v==3){handset_short_retry=true;term=2;count=1;}
        char label[96];snprintf(label,sizeof(label),"blocked-%s-restart-%u",desc_actions[i],v);
        trace(label,term,count,41,56);assert(model.blocked&&model.calls[i]==1);
    }
}
static void hash_checks(void)
{
    char hex[65];
    desc_sha256((const unsigned char*)"",0,hex);
    assert(!strcmp(hex,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"));
    desc_sha256((const unsigned char*)"abc",3,hex);
    assert(!strcmp(hex,"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"));
    static const char v[]="abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq";
    desc_sha256((const unsigned char*)v,sizeof(v)-1,hex);
    assert(!strcmp(hex,"248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"));
    pass("sha256-known-vectors");
    const char *dir=getenv("DESCRIPTOR_TEST_MODULES");assert(dir);
    static unsigned char b[90745];
    for(unsigned i=0;i<3;i++){
        char p[4096];assert(desc_path(p,sizeof(p),dir,descriptor_modules[i].name));
        FILE *f=fopen(p,"rb");assert(f);
        size_t n=fread(b,1,sizeof(b),f);assert(feof(f)&&!ferror(f)&&!fclose(f));
        assert(desc_digest(b,n,&descriptor_modules[i]));
        assert(!desc_digest(b,n-1,&descriptor_modules[i]));
        b[n/2]^=1;assert(!desc_digest(b,n,&descriptor_modules[i]));b[n/2]^=1;
        assert(!desc_digest(b,n,&descriptor_modules[(i+1)%3]));
        char label[64];snprintf(label,sizeof(label),"exact-module-pin-%u",i);pass(label);
    }
}
int main(void)
{
    assert(!strcmp(EXPECTED_RELEASE,DESCRIPTOR_RELEASE));
    hash_checks();gate_tests();faults();
    printf("DESCRIPTOR_FIXTURE_PASS cases=%u\n",cases);
    return 0;
}
