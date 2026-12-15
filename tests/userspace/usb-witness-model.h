/* SPDX-License-Identifier: GPL-2.0-only */
/* HOST FIXTURE ONLY. Appended to the accepted wrapped discard control test.
 * No device-facing syscall exists in the helper model. The parent is the
 * disposable exact control body with one injected mock-launch hook.
 * The child is a deterministic independent event schedule, NOT a real
 * process, kernel scheduler, gadget, module loader or cancellation proof. */
enum action { MOD_COMPOSITE, MOD_SERIAL, MOD_ACM, DEV_MOUNT, CFG_MOUNT,
    UDC_CHECK, CFG_CREATE, BIND, BIND_CHECK, PORT_CHECK, TTY_OPEN,
    TTY_WRITE, TTY_CLOSE, UNBIND, CFG_REMOVE, ACTIONS };
enum fault { OK, BLOCK, FAIL, EXIT_EARLY };
enum host_kind { HOST_READY, HOST_NONE, HOST_LATE, HOST_PARTIAL,
    HOST_AGAIN, HOST_AGAIN_FOREVER, HOST_ENQUEUE_ONLY };
enum udc_kind { UDC_OWNED, UDC_WRONG, UDC_MULTI, UDC_BUSY, UDC_NONE };
static const char frame[] =
    "ONELI_USB_WITNESS_V1 7.3.0-rc6-g781ee925acae NATIVE PID1_ACCEPTED RESTART_ARMED_41S\n";
enum { FRAME_BYTES=sizeof(frame)-1, SEND_MS=20000, CLEAN_MS=38000 };
static const char *const actions[]={"libcomposite","u_serial","usb_f_acm",
    "devtmpfs","configfs","udc-check","config-create","bind","bind-readback",
    "port-check","tty-open","tty-write","tty-close","unbind","config-remove"};
static struct scenario {
    enum action at;
    enum fault fault;
    enum host_kind host;
    enum udc_kind udc;
    bool bad_port, launch_fail, race_at_deadline;
} plan;
static struct witness_model {
    bool launched, alive, blocked, exited, reaped, stop_requested, failed;
    bool cfg, bound, tty, uncertain, fresh_frame;
    unsigned modules, calls[ACTIONS], attempts, copies, bytes, host_bytes;
    unsigned reap_polls, blocking_parent_waits, launches;
    int64_t start, next, deadline, child_exit_at;
    enum action pc;
    char rx[FRAME_BYTES];
} w;
static bool enable_witness;
static int64_t return_latency_ms;
static unsigned checked_cases;

static bool host_accept(const char *p,size_t n,bool fresh,bool matched)
{
    if(!fresh||!matched||!n||n%FRAME_BYTES||n>3*FRAME_BYTES)return false;
    for(size_t i=0;i<n;i+=FRAME_BYTES)
        if(memcmp(p+i,frame,FRAME_BYTES))return false;
    return true;
}
static void model_reset(void)
{
    memset(&w,0,sizeof(w));
    plan=(struct scenario){.at=ACTIONS,.fault=OK,.host=HOST_READY,.udc=UDC_OWNED};
    enable_witness=true;return_latency_ms=0;
}
static void exit_child(int64_t at)
{
    w.alive=false;w.exited=true;w.child_exit_at=at;
}
/* No cleanup of another gadget, no unload/rebind, no arbitrary path.
 * A failed or in-flight op can leave unknown kernel state: record it. */
static void cleanup(void)
{
    w.pc=w.tty?TTY_CLOSE:w.bound?UNBIND:w.cfg?CFG_REMOVE:ACTIONS;
}
static void step(int64_t at)
{
    assert(w.alive&&!w.blocked&&w.pc<ACTIONS);
    enum action op=w.pc;
    if(op<=TTY_WRITE&&at>=w.start+SEND_MS){cleanup();return;}
    ++w.calls[op];
    if(op==plan.at&&plan.fault!=OK){
        if(plan.fault==BLOCK){w.blocked=true;w.uncertain=true;return;}
        w.failed=true;
        if(plan.fault==EXIT_EARLY){w.uncertain=true;exit_child(at);return;}
        if(op>=TTY_CLOSE){w.uncertain=true;exit_child(at);return;}
        /* Failed setup may have partial effects. No claim of quiescence. */
        w.uncertain=true;cleanup();return;
    }
    switch(op){
    case MOD_COMPOSITE:case MOD_SERIAL:case MOD_ACM:
        assert(w.modules==(unsigned)op);++w.modules;break;
    case DEV_MOUNT:case CFG_MOUNT:assert(w.modules==3);break;
    case UDC_CHECK:
        if(plan.udc!=UDC_OWNED){w.failed=true;cleanup();return;}
        break;
    case CFG_CREATE:w.cfg=true;break;
    case BIND:assert(w.cfg&&plan.udc==UDC_OWNED);w.bound=true;break;
    case BIND_CHECK:assert(w.bound);break;
    case PORT_CHECK:
        if(plan.bad_port){w.failed=true;cleanup();return;}
        break;
    case TTY_OPEN:assert(w.bound&&!plan.bad_port);w.tty=true;break;
    case TTY_WRITE:{
        assert(w.tty&&w.copies<=3&&w.bytes<=FRAME_BYTES);
        ++w.attempts;
        if(plan.host==HOST_NONE||plan.host==HOST_LATE||
           plan.host==HOST_AGAIN_FOREVER||(plan.host==HOST_AGAIN&&w.attempts<=2)){
            /* EAGAIN: advance only child clock, no parent wait, no ACK. */
            w.next=at+250;return;
        }
        unsigned left=FRAME_BYTES-w.bytes;
        unsigned n=plan.host==HOST_PARTIAL&&left>7?7:left;
        if(plan.host!=HOST_ENQUEUE_ONLY){
            memcpy(w.rx+w.host_bytes,frame+w.bytes,n);w.host_bytes+=n;
        }
        w.bytes+=n;
        if(w.bytes==FRAME_BYTES){
            ++w.copies;
            w.fresh_frame=host_accept(w.rx,w.host_bytes,true,true);
            cleanup();return;
        }
        w.next=at+100;return;
    }
    case TTY_CLOSE:assert(w.tty);w.tty=false;cleanup();return;
    case UNBIND:assert(w.bound&&w.cfg&&!w.tty);w.bound=false;cleanup();return;
    case CFG_REMOVE:assert(w.cfg&&!w.bound&&!w.tty);w.cfg=false;cleanup();return;
    default:assert(0);
    }
    w.pc=(enum action)(op+1);
}
/* The mock child can remain blocked past the deadline even after a stop
 * request. Observe exit using a simulated nonblocking reap only.
 * In-flight kernel work is never declared cancelled by this model. */
static void witness_tick(int64_t target)
{
    if(!w.launched)return;
    int64_t parent_before=tick;
    unsigned steps=0;
    while(w.alive&&!w.blocked&&w.next<=target){
        assert(++steps<1000);
        int64_t at=w.next;
        if(at>=w.start+CLEAN_MS){w.stop_requested=true;w.uncertain=true;exit_child(at);break;}
        if(w.pc==ACTIONS){
            if(plan.race_at_deadline&&at<w.deadline){w.next=w.deadline;break;}
            exit_child(at);break;
        }
        int64_t next=w.next;
        step(at);
        if(w.next==next)w.next=at+100;
    }
    if(w.alive&&target>=w.start+CLEAN_MS)w.stop_requested=true;
    if(w.alive&&plan.race_at_deadline&&w.pc==ACTIONS&&target>=w.deadline)
        exit_child(w.deadline);
    if(!w.reaped){++w.reap_polls;if(w.exited)w.reaped=true;}
    assert(tick==parent_before);
}
static void mock_launch(enum result identity,enum result report,int64_t start,int64_t deadline)
{
    if(!enable_witness||identity!=SELECTED||report!=SELECTED||deadline<0)return;
    assert(deadline==start+41000&&tick>=start&&tick<start+10000);
    assert(++w.launches==1);
    if(plan.launch_fail)return;
    w.launched=w.alive=true;w.start=start;w.next=tick;w.deadline=deadline;
    w.pc=MOD_COMPOSITE;
}
/* End fixture model. The runner inserts the accepted control body here. */
