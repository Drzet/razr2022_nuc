/* SPDX-License-Identifier: GPL-2.0-only */
/* Only the fixed operation sequence is exercised with simulated backend.
 * The actual syscall backend is compiled but never invoked. */
static jmp_buf blocked_op;
static struct model {
    int64_t now,start,launch_at,latency;
    enum desc_action fault;
    unsigned mode,calls[DESC_ACTIONS],loads,launches;
    bool launched,blocked,uncertain,bind_attempt,bound,linked,gadget,config,strings,
        function,mounted,mountpoint,success,fail_launch;
    unsigned udc_count;
    bool right_udc,free_udc,pins,changed_udc;
} model;
static bool mock_step(void *ctx,enum desc_action a,int64_t start)
{
    struct model *m=ctx;
    assert(start==m->start&&m->now>=m->launch_at);
    ++m->calls[a];
    if(a==m->fault&&m->mode){
        m->uncertain=true;
        if(m->mode==1){m->blocked=true;longjmp(blocked_op,1);}
        if(m->mode==3){m->now=start+41001;return true;}
        return false;
    }
    m->now+=m->latency;
    switch(a){
    case CHECK_UDC:return m->udc_count==1&&m->right_udc&&m->free_udc;
    case CHECK_MODULES:return m->pins;
    case LOAD_COMPOSITE:case LOAD_SERIAL:case LOAD_ACM:
        assert(m->pins&&m->loads==(unsigned)(a-LOAD_COMPOSITE));++m->loads;break;
    case MAKE_MOUNTPOINT:m->mountpoint=true;break;
    case MOUNT_CONFIG:assert(m->mountpoint&&m->loads==3);m->mounted=true;break;
    case CHECK_EMPTY:assert(m->mounted);break;
    case MAKE_GADGET:m->gadget=true;break;
    case SET_VID:case SET_PID:case SET_USB:case SET_DEVICE:case SET_CLASS:
    case SET_SUBCLASS:case SET_PROTOCOL:assert(m->gadget);break;
    case MAKE_STRINGS:m->strings=true;break;
    case SET_PRODUCT:assert(m->strings);break;
    case MAKE_CONFIG:m->config=true;break;
    case SET_POWER:case SET_ATTRS:assert(m->config);break;
    case MAKE_FUNCTION:m->function=true;break;
    case LINK_FUNCTION:assert(m->function&&m->config);m->linked=true;break;
    case RECHECK_UDC:return !m->changed_udc&&m->udc_count==1&&m->right_udc&&m->free_udc;
    case BIND_UDC:assert(m->linked&&!m->changed_udc);m->bind_attempt=m->bound=true;break;
    case CHECK_BIND:assert(m->bound);m->success=true;break;
    case OBSERVE_UNTIL:m->now=start+DESC_SEND_MS;break;
    case UNBIND_UDC:if(m->bind_attempt){m->bound=false;m->bind_attempt=false;}break;
    case UNLINK_FUNCTION:assert(!m->bound);m->linked=false;break;
    case REMOVE_FUNCTION:assert(!m->linked);m->function=false;break;
    case REMOVE_CONFIG:m->config=false;break;
    case REMOVE_STRINGS:m->strings=false;break;
    case REMOVE_GADGET:assert(!m->config&&!m->function&&!m->strings&&!m->bound);m->gadget=false;break;
    case UNMOUNT_CONFIG:assert(!m->gadget);m->mounted=false;break;
    case REMOVE_MOUNTPOINT:assert(!m->mounted);m->mountpoint=false;break;
    default:assert(0);
    }
    return true;
}
static int64_t mock_clock(void *ctx){return ((struct model*)ctx)->now;}
static void descriptor_model_tick(int64_t target)
{
    if(!model.launched||model.blocked)return;
    /* Run child schedule once when parent reaches restart/hold; this is
     * independent fake time, not a real concurrent scheduler. */
    model.launched=false;
    int64_t parent=tick;
    if(target>=model.launch_at){
        const struct desc_ops ops={mock_step,mock_clock};
        if(!setjmp(blocked_op))descriptor_cycle(&ops,&model,model.start);
    }
    assert(tick==parent);
}
static void mock_launch(enum result identity,enum result report,int64_t start,int64_t deadline)
{
    /* Exact launch gate from real source, with fixture approval modeled. */
    if(identity!=SELECTED||report!=SELECTED||deadline!=start+41000)return;
    int64_t now=now_ms();if(now<start||now>=start+OBSERVE_MS)return;
    assert(++model.launches==1);
    if(model.fail_launch)return;
    model.start=start;model.now=model.launch_at=now;model.launched=true;
}
