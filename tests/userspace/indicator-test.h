
static void indicator_tests(void)
{
    /* Disabled real launch hooks must not allocate/fork, irrespective of
     * fake coherent native identity. Real backend compiled, never invoked. */
    fresh();fake_time=fake_ipc=true;
    assert(INDICATOR_PRODUCER_BOUND==0&&DESCRIPTOR_LAB_APPROVED==0);
    indicator_prepare(SELECTED,SELECTED,1000,42000);
    indicator_bound();indicator_start(1000);assert(!indicator_mail&&real_child==-1);
    pass("indicator-unbound-real-hooks-inert");
    fresh();trace("indicator-1-then-2",1,1,41,0);
    assert(led.admitted&&led.launched&&led.positive==3&&led.zero==3&&led.finish==1);
    assert(led.times[1]-led.times[0]>=IND_GROUP_GAP+IND_SETTLE&&
           led.times[2]-led.times[1]>=IND_GAP+IND_SETTLE);
    unsigned max=led.calls;assert(max>80);
    fresh();handset_identity_result=BOUNDS_INVALID;trace("indicator-fallback-zero",1,1,41,0);
    assert(!led.admitted&&!led.calls&&!led.positive);
    fresh();handset_report=BAD_RECORD;trace("indicator-invalid-zero",2,0,0,0);
    assert(!led.admitted&&!led.calls);
    fresh();led.map_fail=true;trace("indicator-map-fail-usb-independent",1,1,41,0);
    assert(model.success&&!led.admitted&&!led.calls);
    fresh();led.launch_fail=true;trace("indicator-fork-fail-usb-independent",1,1,41,0);
    assert(model.success&&!led.launched&&!led.calls);
    fresh();model.fail_launch=true;trace("indicator-usb-fork-fail-one",1,1,41,0);
    assert(!model.success&&led.positive==1&&led.zero==1);
    for(unsigned i=0;i<=CHECK_BIND;i++){
        fresh();model.fault=(enum desc_action)i;model.mode=1;
        char label[80];snprintf(label,sizeof(label),"indicator-no-two-without-readback-%u",i);
        trace(label,1,1,41,0);assert(!model.success&&led.bind_at<0&&led.positive==1);
    }
    for(unsigned i=0;i<5;i++){
        fresh();
        if(i==0)led.busy=true;
        if(i==1)led.bad_limits=true;
        if(i==2)led.bad_trigger=true;
        if(i==3)led.bad_fault=true;
        if(i==4)led.bad_readback=true;
        char label[80];snprintf(label,sizeof(label),"indicator-fail-closed-%u",i);
        trace(label,1,1,41,0);assert(model.success&&led.positive==0);
    }
    /* Every operation position in the successful run crossed with a
     * blocked, returned failure, late return and invalid-clock return.
     * Parent first restart, returned-call retry and terminal hold remain
     * exact; no claim the simulated worker completed or hardware went off. */
    for(unsigned i=1;i<=max;i++)for(unsigned mode=1;mode<=4;mode++){
        fresh();led.fail_at=i;led.mode=mode;
        returning_reboots=mode==1?1:mode==2?2:0;
        char label[80];snprintf(label,sizeof(label),"indicator-op-%u-mode-%u",i,mode);
        trace(label,mode==2?2:1,mode<=2?2:1,41,56);
        assert(model.success&&led.calls>=i&&led.positive<=3);
        if(mode==1)assert(led.blocked);
    }
    fresh();handset_identity_ms=3000;handset_observation_ms=6999;
    trace("indicator-late-native-gate",1,1,41,0);
    assert(led.positive==3&&model.success);
    fresh();model.latency=1000;
    trace("indicator-setup-too-late-one-only",1,1,41,0);
    assert(!model.success&&led.positive==1);
    fresh();bad_sleep=true;trace("indicator-parent-hold-preserved",2,0,0,0);
    fresh();returning_reboots=1;retry_fail=true;
    trace("indicator-retry-failure-hold",2,1,41,0);
    assert(ind_trigger_none("[none] timer\n")&&!ind_trigger_none("none [timer]\n")&&
           !ind_trigger_none("[none] [timer]\n")&&!ind_trigger_none("[none] default\n"));
    pass("indicator-trigger-token-grammar");
}
