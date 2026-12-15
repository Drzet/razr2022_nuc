/* SPDX-License-Identifier: GPL-2.0-only */
/* Fake LED worker, separate clock and injected call outcomes; never opens
 * actual sysfs or forks. The descriptor model publishes only at readback. */
static struct ind_mail fixture_mail;
static volatile unsigned indicator_maps;
static volatile bool indicator_map_failure;
void *__wrap_mmap(void *addr,size_t len,int prot,int flags,int fd,off_t off)
{
    assert(fake_ipc&&!addr&&len==sizeof(fixture_mail)&&prot==(PROT_READ|PROT_WRITE)&&
           flags==(MAP_SHARED|MAP_ANONYMOUS)&&fd==-1&&!off);
    ++indicator_maps;
    return indicator_map_failure?MAP_FAILED:&fixture_mail;
}
static struct led_model {
    int64_t now,start,launch,bind_at;
    unsigned calls,fail_at,mode,positive,zero,prepare,finish;
    bool admitted,launched,blocked,done,busy,bad_limits,bad_trigger,bad_fault,
         launch_fail,map_fail,bad_readback,late_bind,fault_after_pulse;
    char current[16],timeout[16],strobe[4];
    int64_t times[3];
} led;
static jmp_buf led_block;
static void ind_fixture_reset(void)
{
    memset(&led,0,sizeof(led));led.bind_at=-1;
    strcpy(led.current,"100000\n");strcpy(led.timeout,"100000\n");strcpy(led.strobe,"0\n");
    atomic_init(&fixture_mail.stage,0);indicator_mail=NULL;
    indicator_maps=indicator_fork_calls=0;indicator_map_failure=false;
}
static void fixture_bind_success(int64_t now){if(led.admitted)led.bind_at=now;}
static void mock_indicator_prepare(enum result id,enum result report,int64_t start,int64_t deadline)
{
    if(id!=SELECTED||report!=SELECTED||deadline!=start+41000)return;
    int64_t now=now_ms();if(now<start||now>=start+OBSERVE_MS||led.map_fail)return;
    assert(!led.admitted);led.admitted=true;led.start=start;led.now=now;
    atomic_store_explicit(&fixture_mail.stage,1,memory_order_release);
}
static void mock_indicator_start(int64_t start)
{
    if(!led.admitted||led.launch_fail)return;
    assert(led.start==start&&model.launches==1); /* existing gadget launch first */
    led.launched=true;led.launch=now_ms();led.now=led.launch;
}
static void led_clock_publish(void)
{
    if(led.bind_at>=0&&led.now>=led.bind_at)ind_publish_bound(&fixture_mail);
}
static bool led_op(void)
{
    ++led.calls;
    if(led.calls==led.fail_at){
        if(led.mode==1){led.blocked=true;longjmp(led_block,1);}
        if(led.mode==2)return false;
        if(led.mode==3)led.now=led.start+41001;
        if(led.mode==4)led.now=-1;
    }
    return true;
}
static int64_t led_now(void *c){(void)c;led_clock_publish();return led.now;}
static bool led_sleep(void *c,int64_t t)
{
    (void)c;
    if(!led_op())return false;
    if(led.now>=0&&led.now<t)led.now=t;
    led_clock_publish();return true;
}
static bool led_prepare(void *c){(void)c;++led.prepare;return led_op();}
static bool led_read(void *c,enum ind_attr a,char *out,size_t cap)
{
    (void)c;if(!led_op())return false;
    const char *s=NULL;
    switch(a){
    case IND_MAX_CURRENT:s=led.bad_limits?"1500000\n":"100000\n";break;
    case IND_MAX_TIMEOUT:s=led.bad_limits?"1280000\n":"100000\n";break;
    case IND_ORDINARY:s="0\n";break;
    case IND_TRIGGER:s=led.bad_trigger?"none [timer]\n":"[none] timer\n";break;
    case IND_FAULT:s=(led.bad_fault||(led.fault_after_pulse&&led.positive))?"timeout \n":"\n";break;
    case IND_STROBE:s=led.busy?"1\n":led.strobe;break;
    case IND_CURRENT:s=led.bad_readback?"100000\n":led.current;break;
    case IND_TIMEOUT:s=led.timeout;break;
    default:assert(0);
    }
    assert(strlen(s)<cap);strcpy(out,s);return true;
}
static bool led_write(void *c,enum ind_attr a,const char *s,int64_t end)
{
    (void)c;
    /* Simulate uncertain side effect followed by a failed/blocked return.
     * No retry or extra positive strobe is permitted. */
    if(led.now<led.start||led.now>=end)return false;
    switch(a){
    case IND_CURRENT:assert(!strcmp(s,"50000\n"));strcpy(led.current,s);break;
    case IND_TIMEOUT:assert(!strcmp(s,"50000\n"));strcpy(led.timeout,s);break;
    case IND_STROBE:
        if(!strcmp(s,"1\n")){
            assert(!strcmp(led.strobe,"0\n")&&!strcmp(led.current,"50000\n")&&
                   !strcmp(led.timeout,"50000\n")&&led.positive<3);
            if(led.positive>=1)assert(led.bind_at>=0&&led.now>=led.bind_at);
            led.times[led.positive++]=led.now;strcpy(led.strobe,"1\n");
        }else{assert(!strcmp(s,"0\n"));++led.zero;strcpy(led.strobe,"0\n");}
        break;
    default:assert(0); /* positive ordinary brightness impossible */
    }
    return led_op();
}
static void led_finish(void *c){(void)c;++led.finish;(void)led_op();}
static void indicator_model_tick(void)
{
    if(!led.launched||led.done)return;
    led.done=true;int64_t parent=tick;
    const struct ind_ops ops={led_now,led_sleep,led_prepare,led_read,led_write,led_finish};
    if(!setjmp(led_block))ind_cycle(&ops,NULL,&fixture_mail,led.start);
    assert(tick==parent&&led.positive<=3);
}
