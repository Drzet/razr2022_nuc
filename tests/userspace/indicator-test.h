
static void indicator_tests(void)
{
    /* Exercise actual bound hooks, with all mmap/fork effects wrapped.
     * USB fixture identity stays disabled; no child ever runs a backend. */
    fresh();fake_time=fake_ipc=true;
    assert(INDICATOR_PRODUCER_BOUND==1&&DESCRIPTOR_LAB_APPROVED==0);
    assert(!indicator_maps&&!indicator_fork_calls&&!indicator_mail);
    indicator_prepare(BOUNDS_INVALID,SELECTED,1000,42000);assert(!indicator_mail);
    indicator_prepare(SELECTED,BAD_RECORD,1000,42000);assert(!indicator_mail);
    indicator_prepare(SELECTED,SELECTED,1000,41999);assert(!indicator_mail);
    tick=11000;indicator_prepare(SELECTED,SELECTED,1000,42000);assert(!indicator_mail);
    tick=999;indicator_prepare(SELECTED,SELECTED,1000,42000);assert(!indicator_mail);
    tick=1000;bad_clock=true;indicator_prepare(SELECTED,SELECTED,1000,42000);assert(!indicator_mail);
    indicator_bound();indicator_start(1000);
    assert(!indicator_maps&&!indicator_fork_calls&&!indicator_mail);
    pass("bound-real-hooks-reject-invalid-native-gate");
    bad_clock=false;indicator_prepare(SELECTED,SELECTED,1000,42000);
    assert(indicator_maps==1&&indicator_mail==&fixture_mail&&atomic_load(&fixture_mail.stage)==1);
    indicator_prepare(SELECTED,SELECTED,1000,42000);assert(indicator_maps==1);
    descriptor_launch(SELECTED,SELECTED,1000,42000);assert(!indicator_fork_calls);
    indicator_start(1000);assert(indicator_fork_calls==1&&real_child==-1);
    indicator_bound();assert(atomic_load(&fixture_mail.stage)==2);
    pass("bound-real-hooks-fake-map-fork-publish");
    fresh();fake_time=fake_ipc=true;indicator_map_failure=true;
    indicator_prepare(SELECTED,SELECTED,1000,42000);indicator_start(1000);
    assert(indicator_maps==1&&!indicator_mail&&!indicator_fork_calls);
    pass("bound-real-map-failure-omit");
    fresh();fake_time=fake_ipc=true;fork_fail=true;
    indicator_prepare(SELECTED,SELECTED,1000,42000);indicator_start(1000);
    assert(indicator_maps==1&&indicator_mail&&indicator_fork_calls==1&&real_child==-1);
    pass("bound-real-fork-failure-omit");
    fresh();fake_time=fake_ipc=true;
    indicator_prepare(SELECTED,SELECTED,1000,42000);
    tick=16000;indicator_start(1000);assert(!indicator_fork_calls);
    pass("bound-real-late-start-omit");
    tree(true);release="7.3.0-rc6-uartdiag-g839fbb81db10";
    enum result oldid=handset_identity();assert(oldid==OTHER_RELEASE);
    clear_tree();fresh();handset_identity_result=oldid;
    trace("indicator-old-release-rejected",2,0,0,0);
    assert(!led.admitted&&!led.calls);
    static const unsigned qemu[][4]={{4,1,0,0},{9,1,3,0},{9,1,4,0},{6,1,0,3},
        {6,1,0,2},{6,1,0,7},{5,1,0,0},{6,1,0,1},{6,1,0,2},{1,1,0,0},{1,1,0,0},{1,1,0,0},{6,1,0,11}};
    for(unsigned j=0;j<sizeof(qemu)/sizeof(qemu[0]);j++){
        bool native=qemu[j][0]==1;
        tree(native);triple(qemu[j][0],qemu[j][1],qemu[j][2],qemu[j][3]);
        enum result id=handset_identity(),r=site_observe(id);
        assert(id==(native?SELECTED:BOUNDS_INVALID)&&r==SELECTED);
        clear_tree();fresh();handset_identity_result=id;handset_report=r;
        char label[80];snprintf(label,sizeof(label),"indicator-producer-qemu-tuple-%u",j);
        trace(label,1,1,41,0);
        if(native)assert(led.positive==3&&model.success);
        else{zero_transport();assert(!led.admitted&&!led.calls);}
    }
    fresh();trace("indicator-1-then-2",1,1,41,0);
    assert(led.admitted&&led.launched&&led.positive==3&&led.zero==3&&led.finish==1);
    assert(led.times[1]-led.times[0]>=IND_GROUP_GAP+IND_SETTLE&&
           led.times[2]-led.times[1]>=IND_GAP+IND_SETTLE);
    unsigned max=led.calls;assert(max>80);
    fresh();led.fault_after_pulse=true;trace("indicator-timer-fault-stops-next-group",1,1,41,0);
    assert(led.positive==1&&led.zero==1&&model.success);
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
