// SPDX-License-Identifier: GPL-2.0-only
/*
 * Host program for test-switch. The functions in real.h are cut out of the kernel source, not
 * rewritten: recovery, hangcheck, retiring, preemption, fences. This file only stands in for the
 * rest of the kernel and for the chip. One thread, 1 ms per step, everything in a fixed order.
 *   switch-sim CASE       prints what happened, then the end state as name=value
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint32_t u32; typedef int32_t s32; typedef uint64_t u64; typedef uint16_t u16;

/* ---- kernel ---- */
#define container_of(p, t, m) ((t *)((char *)(p) - offsetof(t, m)))
#define unlikely(x) (x)
#define min(a, b) ((a) < (b) ? (a) : (b))
#define BIT(n) (1u << (n))
#define GFP_KERNEL 0
#define WARN_ON(x) do { if (x) { say("KERNEL WARNING: %s", #x); warnings++; } } while (0)
#define do_div(a, b) ((a) /= (b))
#define msecs_to_jiffies(x) (x)
#define round_jiffies_up(x) (x)
#define timer_container_of(v, t, f) container_of(t, typeof(*v), f)
#define lower_32_bits(x) ((u32)(x))
#define smp_rmb() do { } while (0)
#define smp_mb__before_atomic() do { } while (0)
#define smp_mb__after_atomic() do { } while (0)
#define __iomem
static unsigned long jiffies; static int warnings, quiet;
#define say(f, ...) do { if (!quiet) printf("%6lu " f "\n", jiffies, ##__VA_ARGS__); } while (0)
#define DRM_DEV_ERROR(d, f, ...) do { if (!quiet) printf("%6lu log: " f, jiffies, ##__VA_ARGS__); } while (0)
#define dev_err DRM_DEV_ERROR
typedef struct { int v; } atomic_t;
static int atomic_read(const atomic_t *a) { return a->v; }
static void atomic_set(atomic_t *a, int v) { a->v = v; }
static int atomic_cmpxchg(atomic_t *a, int o, int n) { int c = a->v; if (c == o) a->v = n; return c; }
typedef struct { bool held; } spinlock_t;
struct mutex { bool held; };
#define spin_lock_init(l) ((l)->held = false)
#define spin_lock_irqsave(l, f) do { (void)(f); WARN_ON((l)->held); (l)->held = true; } while (0)
#define spin_unlock_irqrestore(l, f) do { (l)->held = false; } while (0)
static void mutex_lock(struct mutex *m) { WARN_ON(m->held); m->held = true; }
static void mutex_unlock(struct mutex *m) { WARN_ON(!m->held); m->held = false; }
static bool mutex_is_locked(struct mutex *m) { return m->held; }
struct list_head { struct list_head *next, *prev; };
static void INIT_LIST_HEAD(struct list_head *h) { h->next = h->prev = h; }
static void list_add_tail(struct list_head *n, struct list_head *h) { n->prev = h->prev; n->next = h; h->prev->next = n; h->prev = n; }
static void list_del(struct list_head *n) { n->prev->next = n->next; n->next->prev = n->prev; }
#define list_for_each_entry(p, h, m) for (p = container_of((h)->next, typeof(*p), m); &p->m != (h); p = container_of(p->m.next, typeof(*p), m))
#define list_first_entry_or_null(h, t, m) ((h)->next == (h) ? NULL : container_of((h)->next, t, m))
struct timer_list { bool pending; unsigned long expires; void (*fn)(struct timer_list *); };
static void mod_timer(struct timer_list *t, unsigned long e) { t->pending = true; t->expires = e; }
static void timer_delete(struct timer_list *t) { t->pending = false; }
struct hrtimer { int x; };
static void hrtimer_cancel(struct hrtimer *t) { (void)t; }
struct kthread_work { bool queued; void (*fn)(struct kthread_work *); };
struct kthread_worker { struct kthread_work *q[8]; int n; };
static void kthread_queue_work(struct kthread_worker *w, struct kthread_work *k)
{ if (!k->queued) { k->queued = true; w->q[w->n++] = k; } }
struct completion { int x; };
#define reinit_completion(c) do { } while (0)
#define dev_pm_genpd_add_notifier(a, b) do { } while (0)
#define dev_pm_genpd_remove_notifier(a) do { } while (0)
#define dev_pm_genpd_synced_poweroff(a) do { } while (0)
#define memalloc_noreclaim_save() 0
#define memalloc_noreclaim_restore(x) ((void)(x))
#define kfree(x) ((void)(x))

/* ---- driver, only the members that the functions use ---- */
#define MSM_GPU_MAX_RINGS 4
#define MSM_GPU_RINGBUFFER_SZ 4096
#define MSM_GPU_SUBMIT_STATS_COUNT 64
#define DRM_MSM_HANGCHECK_PROGRESS_RETRIES 3
struct msm_gpu; struct msm_ringbuffer; struct msm_gem_submit; struct a6xx_gpu;
struct device { int usage; };
struct platform_device { struct device dev; };

struct msm_drm_private { unsigned int hangcheck_period; bool disable_err_irq; void *hangrd; };
struct drm_device { struct device *dev; struct msm_drm_private *dev_private; };
struct msm_gpu_submit_stats { u64 cpcycles_start, cpcycles_end, alwayson_start, alwayson_end; };
struct msm_rbmemptrs { volatile u32 fence; volatile struct msm_gpu_submit_stats stats[MSM_GPU_SUBMIT_STATS_COUNT]; volatile u64 ttbr0; volatile u32 context_idr; };
struct msm_fence_context { u32 last_fence, completed_fence, next_deadline_fence; volatile u32 *fenceptr; spinlock_t spinlock; struct hrtimer deadline_timer; };
struct msm_ringbuffer { struct msm_gpu *gpu; int id; u32 *start, *end, *cur, *next; struct list_head submits; spinlock_t submit_lock, preempt_lock; u64 iova;
	u32 hangcheck_fence; struct msm_rbmemptrs *memptrs; struct msm_fence_context *fctx; int hangcheck_progress_retries; bool restore_wptr; int cur_ctx_seqno; };
struct msm_context { u64 elapsed_ns, cycles; int seqno; };
struct msm_gpu_submitqueue { int faults; struct msm_context *ctx; };
struct msm_gem_vm { int faults; bool managed, unusable; };
struct dma_fence { u32 seqno; struct msm_ringbuffer *ring; };
struct msm_gem_submit { struct list_head node; u32 seqno; struct msm_gpu_submitqueue *queue; struct msm_ringbuffer *ring; struct msm_gem_vm *vm; struct msm_gpu *gpu; void *pid;
	struct dma_fence *hw_fence; int nr_cmds; const char *name; bool hangs, ran, retired; };
struct msm_gpu_funcs {
	int (*hw_init)(struct msm_gpu *); void (*submit)(struct msm_gpu *, struct msm_gem_submit *);
	struct msm_ringbuffer *(*active_ring)(struct msm_gpu *); void (*recover)(struct msm_gpu *);
#ifdef PATCHED
	struct msm_ringbuffer *(*failed_switch)(struct msm_gpu *);
#endif
	u32 (*get_rptr)(struct msm_gpu *, struct msm_ringbuffer *); bool (*progress)(struct msm_gpu *, struct msm_ringbuffer *); };
struct msm_gpu { const char *name; struct drm_device *dev; struct platform_device *pdev; const struct msm_gpu_funcs *funcs; struct msm_ringbuffer *rb[MSM_GPU_MAX_RINGS]; int nr_rings;
	struct mutex lock, active_lock; int active_submits, global_faults; bool needs_hw_init; int irq; int retire_event;
	struct timer_list hangcheck_timer; struct kthread_worker *worker; struct kthread_work retire_work, recover_work; };
struct adreno_gpu; struct adreno_gpu_funcs { bool (*gx_is_on)(struct adreno_gpu *); void (*bus_halt)(struct adreno_gpu *, bool); };
struct adreno_gpu { struct msm_gpu base; const struct adreno_gpu_funcs *funcs; };
struct a6xx_gmu { void *cxpd; struct completion pd_gate; int pd_nb; };
struct a6xx_preempt_record { u32 magic, info, data, cntl, rptr, wptr; u64 rptr_addr, rbase, counter, bv_rptr_addr; };
struct a7xx_cp_smmu_info { u32 magic, asid, context_idr; u64 ttbr0; };
struct a6xx_gpu { struct adreno_gpu base; struct msm_ringbuffer *cur_ring, *next_ring; void *preempt[4]; u64 preempt_iova[4]; void *preempt_smmu[4]; u64 preempt_smmu_iova[4]; u32 last_seqno[4];
	atomic_t preempt_state; spinlock_t eval_lock; struct timer_list preempt_timer; unsigned int preempt_level; bool uses_gmem, skip_save_restore, postamble_enabled; struct a6xx_gmu gmu; bool hung; };
#define to_adreno_gpu(x) container_of(x, struct adreno_gpu, base)
#define to_a6xx_gpu(x) container_of(x, struct a6xx_gpu, base)
#define shadowptr(g, r) (0x1000ull + (r)->id)
#define adreno_has_gmu_wrapper(g) false
#define adreno_has_rgmu(g) false
#define a6xx_gpu_sw_reset(g, a) do { } while (0)
#define adreno_dump_info(g) do { } while (0)
#define a6xx_dump(g) do { } while (0)
#define hang_debug false
#define update_shadow_rptr(g, r) do { } while (0)
#define msm_gpu_sysprof_no_perfcntr_zap(g) false
#define preempt_prepare_postamble(g) do { } while (0)
#define preempt_disable_postamble(g) do { } while (0)
#define trace_msm_gpu_preemption_trigger(a, b) say("switch %d -> %d begins", a, b)
#define trace_msm_gpu_preemption_irq(a) say("switch to %d finished", a)
#define trace_msm_gpu_submit_retired(...) do { } while (0)
#define msm_devfreq_active(g) do { } while (0)
#define msm_devfreq_idle(g) do { } while (0)
#define wake_up_all(x) do { } while (0)
#define disable_irq(x) do { } while (0)
#define enable_irq(x) do { } while (0)
#define msm_gem_submit_get(s) do { } while (0)
#define msm_gem_submit_put(s) do { } while (0)
#define to_msm_vm(v) (v)
#define msm_gem_vm_unusable(v) ((v)->unusable = true)
#define PIDTYPE_PID 0
struct task_struct { int x; }; static struct task_struct a_task;
#define get_pid_task(p, t) ((void)(p), &a_task)
#define put_task_struct(t) ((void)(t))
#define pm_runtime_dont_use_autosuspend(d) do { } while (0)
#define pm_runtime_use_autosuspend(d) do { } while (0)
#define pm_runtime_mark_last_busy(d) do { } while (0)
#define msm_gpu_crashstate_capture(...) do { } while (0)
#define dma_fence_is_signaled(f) msm_fence_completed((f)->ring->fctx, (f)->seqno)
enum { REG_A6XX_CP_RB_WPTR = 1, REG_A6XX_CP_CONTEXT_SWITCH_SMMU_INFO, REG_A6XX_CP_CONTEXT_SWITCH_PRIV_NON_SECURE_RESTORE_ADDR, REG_A6XX_CP_CONTEXT_SWITCH_CNTL,
       REG_A6XX_RB_CONTEXT_SWITCH_GMEM_SAVE_RESTORE_ENABLE, REG_A6XX_CP_SQE_CNTL, REG_A6XX_GMU_PWR_COL_PREEMPT_KEEPALIVE };
#define A6XX_CP_CONTEXT_SWITCH_CNTL_LEVEL(x) ((x) << 6)
#define A6XX_CP_CONTEXT_SWITCH_CNTL_SKIP_SAVE_RESTORE 0x200
#define A6XX_CP_CONTEXT_SWITCH_CNTL_USES_GMEM 0x100
#define A6XX_CP_CONTEXT_SWITCH_CNTL_STOP 1

/* ---- the chip ---- */
static struct a6xx_gpu G; static struct msm_drm_private priv; static struct device gpu_dev; static struct platform_device pdev; static struct drm_device drm;
static struct { bool on, hung, stop_bit, keepalive, irq_lost; int ring; u32 rptr[4], wptr[4], target; bool switching; } hw;
static int resets, fail_switches, fail_starts; static bool cx_stays_on, late_switch, hold_worker; static void (*at_dump)(void);

static void gpu_write(struct msm_gpu *g, u32 r, u32 v) { (void)g; if (r == REG_A6XX_CP_SQE_CNTL && v == 3) hw.on = false; }
static void gpu_write64(struct msm_gpu *g, u32 r, u64 v) { (void)g; (void)r; (void)v; }
static u32 gpu_read(struct msm_gpu *g, u32 r) { (void)g; return r == REG_A6XX_CP_CONTEXT_SWITCH_CNTL ? hw.stop_bit : 0; }
static void gmu_write(struct a6xx_gmu *g, u32 r, u32 v) { (void)g; if (r == REG_A6XX_GMU_PWR_COL_PREEMPT_KEEPALIVE) hw.keepalive = v; }
static int a6xx_fenced_write(struct a6xx_gpu *g, u32 r, u64 v, u32 m, bool w)
{
	(void)g; (void)m; (void)w;
	if (r == REG_A6XX_CP_RB_WPTR) hw.wptr[hw.ring] = v;
	if (r == REG_A6XX_CP_CONTEXT_SWITCH_PRIV_NON_SECURE_RESTORE_ADDR) hw.target = v;
	if (r == REG_A6XX_CP_CONTEXT_SWITCH_CNTL) hw.switching = true;
	return 0;
}
/* asleep 66 ms after the last user, at once for put_sync. Waking up asks for a new start of the chip */
static bool asleep = true; static unsigned long sleep_at;
static void pm_runtime_get_sync(struct device *d) { d->usage++; if (asleep) { asleep = false; G.base.base.needs_hw_init = true; } }
#define pm_runtime_get pm_runtime_get_sync
static void power_off(void) { asleep = true; hw.on = hw.switching = false; if (!cx_stays_on) hw.keepalive = false; }
static void pm_runtime_put(struct device *d) { d->usage--; WARN_ON(d->usage < 0); sleep_at = jiffies + 66; }
#define pm_runtime_put_autosuspend pm_runtime_put
static void pm_runtime_put_sync(struct device *d) { d->usage--; WARN_ON(d->usage < 0); if (!d->usage) power_off(); }
static int wait_for_completion_timeout(struct completion *c, unsigned long t) { (void)c; (void)t; return 1; }
static bool gx_is_on(struct adreno_gpu *g) { (void)g; return true; }
static void get_comm_cmdline(struct msm_gem_submit *s, char **a, char **b) { *a = (char *)s->name; *b = (char *)"x"; }
static void msm_rd_dump_submit(void *rd, struct msm_gem_submit *s, const char *f, ...) { (void)rd; (void)s; (void)f; if (at_dump) { void (*h)(void) = at_dump; at_dump = NULL; h(); } }
static void msm_submit_retire(struct msm_gem_submit *s) { s->retired = true; say("%s retired, %s", s->name, s->ran ? "it ran" : "GIVEN UP"); }

#include "real.h"

/* What a7xx_submit does as far as it matters here: the job into the ring, then the real functions */
static void submit_job(struct msm_gpu *gpu, struct msm_gem_submit *s)
{
	G.last_seqno[s->ring->id] = s->seqno;
	*s->ring->next++ = s->seqno;
	a6xx_flush(gpu, s->ring);
	a6xx_preempt_trigger(gpu);
}
/* hw_init of a6xx up to the preemption part, with what adreno_hw_init does to the rings */
static int start_chip(struct msm_gpu *gpu)
{
	if (fail_starts) { fail_starts--; say("log: Timeout waiting for GMU OOB set GPU_SET"); return -110; }
	memset(hw.rptr, 0, sizeof(hw.rptr)); memset(hw.wptr, 0, sizeof(hw.wptr));
	for (int i = 0; i < gpu->nr_rings; i++) gpu->rb[i]->cur = gpu->rb[i]->next = gpu->rb[i]->start;
	hw.on = true; hw.hung = hw.switching = hw.stop_bit = false; hw.ring = 0;
	a6xx_preempt_hw_init(gpu);
	return 0;
}
static u32 get_rptr(struct msm_gpu *g, struct msm_ringbuffer *r) { (void)g; return hw.rptr[r->id]; }
static void recover(struct msm_gpu *g) { resets++; say("RESET"); a6xx_recover(g); }
static const struct msm_gpu_funcs funcs = { .hw_init = start_chip, .submit = submit_job, .active_ring = a6xx_active_ring, .recover = recover, .get_rptr = get_rptr,
#ifdef PATCHED
	.failed_switch = a6xx_failed_switch,
#endif
};
static const struct adreno_gpu_funcs afuncs = { .gx_is_on = gx_is_on };

/* ---- time ---- */
static struct msm_gem_submit jobs[32]; static int njobs;
static void complete_switch(void)
{
	hw.ring = hw.target; hw.switching = false; hw.wptr[hw.ring] = ((struct a6xx_preempt_record *)G.preempt[hw.ring])->wptr;
	if (hw.irq_lost) { hw.irq_lost = false; return; }
	a6xx_preempt_irq(&G.base.base);
}
static void chip(void)
{
	struct msm_gpu *gpu = &G.base.base;
	if (!hw.on || hw.hung) return;
	if (hw.switching) { if (fail_switches || late_switch) return; complete_switch(); return; }
	int r = hw.ring;
	if (hw.rptr[r] == hw.wptr[r]) return;
	u32 seq = gpu->rb[r]->start[hw.rptr[r]];
	for (int i = 0; i < njobs; i++) if (jobs[i].ring == gpu->rb[r] && jobs[i].seqno == seq) {
		if (jobs[i].hangs && jobs[i].nr_cmds) { hw.hung = true; say("%s hangs", jobs[i].name); return; }
		jobs[i].ran = jobs[i].nr_cmds > 0; }
	hw.rptr[r]++; gpu->rb[r]->memptrs->fence = seq;
	msm_gpu_retire(gpu); a6xx_preempt_trigger(gpu);		/* a6xx_irq, CP_CACHE_FLUSH_TS */
}
static void work(void)
{
	struct kthread_worker *w = G.base.base.worker;
	while (w->n && !hold_worker) { struct kthread_work *k = w->q[0]; memmove(w->q, w->q + 1, --w->n * sizeof(k)); k->queued = false; k->fn(k); }
}
static void run(int ms)
{
	struct timer_list *t[] = { &G.base.base.hangcheck_timer, &G.preempt_timer };
	while (ms--) {
		jiffies++; chip();
		if (!asleep && !pdev.dev.usage && jiffies >= sleep_at) power_off();
		for (int i = 0; i < 2; i++) if (t[i]->pending && jiffies >= t[i]->expires) {
			t[i]->pending = false; bool f = t[i] == &G.preempt_timer && G.preempt_state.v == PREEMPT_TRIGGERED;
			t[i]->fn(t[i]); if (f && fail_switches) { fail_switches--; hw.hung = true; } }	/* a failed switch stays failed until the chip starts anew */
		work();
	}
}
static struct msm_gem_submit *job(int ring, const char *name, bool hangs)
{
	struct msm_gpu *gpu = &G.base.base; struct msm_gem_submit *s = &jobs[njobs++];
	s->name = name; s->ring = gpu->rb[ring]; s->hangs = hangs; s->nr_cmds = 1; s->gpu = gpu; s->hw_fence = calloc(1, sizeof(struct dma_fence));
	s->hw_fence->ring = s->ring; s->hw_fence->seqno = ++s->ring->fctx->last_fence;
	s->queue = calloc(1, sizeof(*s->queue)); s->queue->ctx = calloc(1, sizeof(struct msm_context)); s->vm = calloc(1, sizeof(*s->vm)); s->vm->managed = true;
	say("%s submitted to queue %d", name, ring);
	mutex_lock(&gpu->lock); msm_gpu_submit(gpu, s); mutex_unlock(&gpu->lock);
	return s;
}
static void setup(void)
{
	struct msm_gpu *gpu = &G.base.base;
	drm.dev = &gpu_dev; drm.dev_private = &priv; priv.hangcheck_period = 500; gpu->dev = &drm; gpu->pdev = &pdev; gpu->name = "gpu"; gpu->funcs = &funcs; G.base.funcs = &afuncs;
	gpu->nr_rings = 4; gpu->worker = calloc(1, sizeof(struct kthread_worker)); gpu->retire_work.fn = retire_worker; gpu->recover_work.fn = recover_worker;
	gpu->hangcheck_timer.fn = hangcheck_handler; G.preempt_timer.fn = a6xx_preempt_timer; gpu->needs_hw_init = true; G.preempt_level = 1;
	for (int i = 0; i < 4; i++) {
		struct msm_ringbuffer *r = gpu->rb[i] = calloc(1, sizeof(*r)); r->gpu = gpu; r->id = i; r->start = r->cur = r->next = calloc(1, MSM_GPU_RINGBUFFER_SZ); INIT_LIST_HEAD(&r->submits);
		r->memptrs = calloc(1, sizeof(*r->memptrs)); r->fctx = calloc(1, sizeof(*r->fctx)); r->fctx->fenceptr = &r->memptrs->fence;
		r->memptrs->fence = r->fctx->last_fence = r->fctx->completed_fence = 0xffffff00;
		G.preempt[i] = calloc(1, sizeof(struct a6xx_preempt_record)); G.preempt_smmu[i] = calloc(1, sizeof(struct a7xx_cp_smmu_info)); G.preempt_iova[i] = i; }
	G.cur_ring = gpu->rb[0];
}
static void finish_first(void) { late_switch = false; complete_switch(); chip(); }
static void end(void)
{
	int stuck = 0, given_up = 0, ran = 0, faults = 0;
	for (int i = 0; i < njobs; i++) { stuck += !jobs[i].retired; ran += jobs[i].ran; faults += jobs[i].queue->faults; given_up += jobs[i].retired && !jobs[i].ran; }
	printf("state=%s next_ring=%s keepalive=%d resets=%d ran=%d given_up=%d stuck=%d faults=%d users=%d warnings=%d\n", G.preempt_state.v == PREEMPT_NONE ? "NONE" : G.preempt_state.v == PREEMPT_FAULTED ? "FAULTED" : "OTHER",
	       G.next_ring ? "set" : "empty", hw.keepalive, resets, ran, given_up, stuck, faults, pdev.dev.usage, warnings);
}
/* the state after the fault, then two ordinary jobs: does the chip still work, in the same and in another queue? */
static void still_works(void) { end(); job(1, "next", false); job(3, "other", false); run(3000); }

int main(int argc, char **argv)
{
	const char *c = argc > 1 ? argv[1] : "";
#define CASE(n) (!strcmp(c, n))
	setup();
	job(2, "earlier", false); run(5);	/* the chip stands in queue 2 and has nothing to do there */
	if (CASE("old-queue-empty")) { fail_switches = 1; job(1, "waiting", false); run(11000); still_works();
	} else if (CASE("old-queue-empty, power stays on")) { cx_stays_on = true; fail_switches = 1; job(1, "waiting", false); run(11000); still_works();
	} else if (CASE("old-queue-busy")) { priv.hangcheck_period = 60000; job(2, "hanger", true); run(5); job(1, "waiting", false); run(11000); still_works();
	} else if (CASE("ordinary-hang")) { job(2, "hanger", true); job(2, "behind", false); run(3000); still_works();
	} else if (CASE("ordinary-hang, switch waits")) { job(2, "hanger", true); run(5); job(1, "waiting", false); run(3000); still_works();
	} else if (CASE("just-in-time")) { late_switch = true; job(1, "waiting", false); run(9990); late_switch = false; run(3000); still_works();
	} else if (CASE("finished, interrupt lost")) { hw.irq_lost = true; job(1, "finished", false); run(20); job(3, "waiting", false); run(11000); still_works();
	} else if (CASE("finished before the recovery begins")) { late_switch = true; job(1, "finished", false); job(3, "waiting", false); run(9990); hold_worker = true; run(20); late_switch = false; run(5); hold_worker = false; run(3000); still_works();
	} else if (CASE("finished during the recovery")) { late_switch = true; job(1, "finished", false); job(1, "second", false); at_dump = finish_first; run(11000); still_works();
	} else if (CASE("second fault, switch again")) { fail_switches = 2; job(1, "waiting", false); job(3, "waiting too", false); run(25000); still_works();
	} else if (CASE("second fault, replayed job hangs")) { fail_switches = 1; job(1, "waiting", false); job(1, "hanger", true); run(14000); still_works();
	} else if (CASE("stop bit")) { hw.stop_bit = true; job(1, "waiting", false); run(3000); still_works();
	} else if (CASE("start fails in the recovery")) { fail_switches = 1; job(1, "waiting", false); job(3, "waiting too", false); run(9000); fail_starts = 1; run(5000); still_works();
	} else return fprintf(stderr, "no such case: %s\n", c), 2;
	run(200); end();
	return 0;
}
