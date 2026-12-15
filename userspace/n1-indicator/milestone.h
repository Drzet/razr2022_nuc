/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ONELI_INDICATOR_MILESTONE_H
#define ONELI_INDICATOR_MILESTONE_H
#include <stdbool.h>
#include <stdint.h>
#include <stdatomic.h>
#include <string.h>
#include <stddef.h>

/* Exact retained indicator producer bound; USB fixture approval remains 0.
 * Never enable against the old discard release. No runtime override. */
#define INDICATOR_PRODUCER_BOUND 1
#define INDICATOR_KERNEL_COMMIT "026dc9430077222e734a0edc551b72a85c892fc4"
#define INDICATOR_MARKER "N1_NATIVE_INDICATOR_25D4C756_V1"
_Static_assert(ATOMIC_INT_LOCK_FREE==2,"mailbox must be lock-free");
enum { IND_FIRST_END=15000, IND_BIND_END=22000, IND_ON_END=24000,
       IND_FINISH=26000, IND_SETTLE=150, IND_GAP=250, IND_GROUP_GAP=1000,
       IND_POLL=50 };
enum ind_attr { IND_MAX_CURRENT, IND_MAX_TIMEOUT, IND_ORDINARY, IND_TRIGGER,
    IND_FAULT, IND_STROBE, IND_CURRENT, IND_TIMEOUT, IND_ATTRS };
static const char *const ind_names[]={
    "max_flash_brightness","max_flash_timeout","brightness","trigger",
    "flash_fault","flash_strobe","flash_brightness","flash_timeout"
};
struct ind_mail { atomic_uint stage; };
/* Exactly one producer after checked bind readback, no syscall or wait.
 * Stage 1 is the accepted native gate, not an acknowledgment from LED. */
static void ind_publish_bound(struct ind_mail *m)
{
    if(m)atomic_store_explicit(&m->stage,2,memory_order_release);
}
struct ind_ops {
    int64_t (*now)(void *);
    bool (*sleep_until)(void *,int64_t);
    bool (*prepare)(void *);
    bool (*read)(void *,enum ind_attr,char *,size_t);
    bool (*write)(void *,enum ind_attr,const char *,int64_t);
    void (*finish)(void *);
};
struct ind_run {
    const struct ind_ops *ops;
    void *ctx;
    const struct ind_mail *mail;
    int64_t start,last;
};
static bool ind_before(struct ind_run *r,int64_t end)
{
    int64_t now=r->ops->now(r->ctx);
    if(now<r->start||now<r->last||now>=end)return false;
    r->last=now;return true;
}
static bool ind_read_eq(struct ind_run *r,enum ind_attr a,const char *want,int64_t end)
{
    char b[512]={0};
    return ind_before(r,end)&&r->ops->read(r->ctx,a,b,sizeof(b))&&
        ind_before(r,end)&&memchr(b,0,sizeof(b))&&!strcmp(b,want);
}
/* If trigger support is present, require the single selected token [none].
 * A disabled trigger attribute must be proved by the bound producer config
 * and normalized by the backend; missing unexpectedly is failure. */
static bool ind_trigger_none(const char *s)
{
    unsigned selected=0;
    while(*s){
        while(*s==' '||*s=='\n'||*s=='\t')++s;
        if(!*s)break;
        const char *p=s;
        while(*s&&*s!=' '&&*s!='\n'&&*s!='\t')++s;
        size_t n=(size_t)(s-p);
        if(n==7&&!memcmp(p,"default",7))return false;
        if(memchr(p,'[',n)||memchr(p,']',n)){
            if(n!=6||memcmp(p,"[none]",6))return false;
            ++selected;
        }
    }
    return selected==1;
}
static bool ind_idle(struct ind_run *r,int64_t end)
{
    char b[512]={0};
    return ind_read_eq(r,IND_MAX_CURRENT,"100000\n",end)&&
        ind_read_eq(r,IND_MAX_TIMEOUT,"100000\n",end)&&
        ind_read_eq(r,IND_ORDINARY,"0\n",end)&&
        ind_before(r,end)&&r->ops->read(r->ctx,IND_TRIGGER,b,sizeof(b))&&
        ind_before(r,end)&&memchr(b,0,sizeof(b))&&ind_trigger_none(b)&&
        ind_read_eq(r,IND_STROBE,"0\n",end)&&ind_read_eq(r,IND_FAULT,"\n",end);
}
static bool ind_wait(struct ind_run *r,int64_t when,int64_t end)
{
    if(when>=end||!ind_before(r,end))return false;
    if(r->last<when&&!r->ops->sleep_until(r->ctx,when))return false;
    return ind_before(r,end)&&r->last>=when;
}
/* 50mA/50ms are on exact class step grids and below both 100k caps.
 * A positive strobe is never retried, even when its return is uncertain.
 * Driver cached enabled may stay 1 after hardware expiry: explicitly
 * deassert and require idle before any next pulse. Faults stop all pulses. */
static bool ind_pulse(struct ind_run *r,int64_t end)
{
    const struct ind_ops *o=r->ops;void *c=r->ctx;
    if(!ind_idle(r,end)||
       !ind_before(r,end)||!o->write(c,IND_CURRENT,"50000\n",end)||
       !ind_read_eq(r,IND_CURRENT,"50000\n",end)||
       !ind_before(r,end)||!o->write(c,IND_TIMEOUT,"50000\n",end)||
       !ind_read_eq(r,IND_TIMEOUT,"50000\n",end)||
       !ind_idle(r,end)||!ind_before(r,end)||r->last>end-IND_SETTLE-1)
        return false;
    bool on=o->write(c,IND_STROBE,"1\n",end);
    bool waited=false;
    if(on&&ind_before(r,end))waited=ind_wait(r,r->last+IND_SETTLE,end);
    /* Even short write/failure may have reached hardware. One best-effort
     * zero only, in this worker, never from parent. No positive retry.
     * A blocked kernel write cannot be cancelled by a userspace deadline. */
    bool off=o->write(c,IND_STROBE,"0\n",r->start+IND_FINISH);
    return on&&waited&&off&&ind_idle(r,end);
}
static void ind_cycle(const struct ind_ops *ops,void *ctx,const struct ind_mail *mail,int64_t start)
{
    if(!mail||start<0||start>INT64_MAX-41000)return;
    unsigned stage=atomic_load_explicit(&mail->stage,memory_order_acquire);
    if(stage!=1&&stage!=2)return;
    struct ind_run r={ops,ctx,mail,start,start};
    if(!ind_before(&r,start+IND_FIRST_END)||!ops->prepare(ctx))goto done;
    if(!ind_pulse(&r,start+IND_FIRST_END))goto done;
    int64_t earliest=r.last+IND_GROUP_GAP;
    while(ind_before(&r,start+IND_BIND_END)){
        stage=atomic_load_explicit(&mail->stage,memory_order_acquire);
        if(stage!=1&&stage!=2)break;
        if(stage==2&&r.last>=earliest){
            if(ind_pulse(&r,start+IND_ON_END)&&
               ind_wait(&r,r.last+IND_GAP,start+IND_ON_END))
                (void)ind_pulse(&r,start+IND_ON_END);
            break;
        }
        int64_t next=r.last+IND_POLL;
        if(!ind_wait(&r,next,start+IND_BIND_END))break;
    }
done:
    ops->finish(ctx);
}
/* No third marker. Starting a three-pulse train immediately before
 * RB_AUTOBOOT either races shutdown or requires a new parent wait. */
#endif
