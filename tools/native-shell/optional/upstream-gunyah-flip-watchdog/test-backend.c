/* SPDX-License-Identifier: GPL-2.0-only
 * Exercise the actual replacement backend with explicitly mocked Linux,
 * SMC and stopper calls. No phone access. Host test only.
 */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
typedef uint32_t u32;
typedef int32_t s32;
typedef int64_t s64;
typedef int64_t ktime_t;
typedef struct { int v; } atomic_t;
#define ATOMIC_INIT(v) { v }
static void atomic_inc(atomic_t *a) { a->v++; }
static int atomic_inc_return(atomic_t *a) { return ++a->v; }
static int atomic_read(atomic_t *a) { return a->v; }
static void atomic_set(atomic_t *a, int i) { a->v = i; }
static int atomic_cmpxchg(atomic_t *a, int old, int new)
{ int v = a->v; if (v == old) a->v = new; return v; }
#define __init
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x,v) ((x)=(v))
#define PM_SUSPEND_PREPARE 1
#define PM_HIBERNATION_PREPARE 2
#define PM_RESTORE_PREPARE 3
#define NOTIFY_BAD 2
#define NOTIFY_OK 1
#define NOTIFY_DONE 0
struct notifier_block { int (*notifier_call)(struct notifier_block *, unsigned long, void *); int priority; };
static bool pm_registered;
static int register_pm_notifier(struct notifier_block *nb){assert(!pm_registered);pm_registered=true;return 0;}
static void unregister_pm_notifier(struct notifier_block *nb){assert(pm_registered);pm_registered=false;}
#define THIS_MODULE NULL
#define IS_ENABLED(x) (x)
#define CONFIG_CPU_IDLE_GOV_MENU 1
#define CONFIG_CPU_IDLE_GOV_TEO 0
#define CONFIG_CPU_IDLE_GOV_LADDER 0
#define CONFIG_CPU_IDLE_GOV_HALTPOLL 0
#define CONFIG_IDLE_INJECT 0
#define CONFIG_ARM_PSCI_CPUIDLE 1
#define CONFIG_HOTPLUG_CPU 1
#define CONFIG_GUNYAH_WATCHDOG 0
#define ARM_SMCCC_FAST_CALL 1U
#define ARM_SMCCC_SMC_32 0
#define ARM_SMCCC_OWNER_VENDOR_HYP 6
#define ARM_SMCCC_CALL_VAL(t,c,o,n) (((t)<<31U)|((c)<<30U)|((o)<<24U)|(n))
#define pr_info(...) ((void)0)
#define pr_err_ratelimited(...) ((void)0)
#define WARN_ON(x) assert(!(x))
struct pm_qos_request { bool active; };
struct watchdog_device { unsigned int timeout; };
struct wdt_fake_state { int exit_latency_ns; const char *name; };
struct cpuidle_driver { const char *name; int state_count; struct wdt_fake_state states[2]; };
struct arm_smccc_res { unsigned long a0,a1,a2,a3; };
struct device { int dummy; };
static struct cpuidle_driver drv = {"psci_idle", 2, {{1000,"WFI"},{750000,"PC"}}};
static unsigned int online = 8, hotplug, refs, stops, cpu, badcpu = 99;
static bool qos_fail, ref_fail, stop_fail, irq_off, firmware_owned;
static ktime_t time_ms;
static unsigned long online_mask=255, present_mask=255, possible_mask=255;
#define cpu_online_mask (&online_mask)
#define cpu_present_mask (&present_mask)
#define cpu_possible_mask (&possible_mask)
static unsigned int num_possible_cpus(void){return 8;}
static unsigned int num_present_cpus(void){return 8;}
static unsigned int num_online_cpus(void){return online;}
static bool cpumask_equal(const unsigned long *a,const unsigned long *b){return *a==*b;}
static bool of_machine_is_compatible(const char *s){return !strcmp(s,"motorola,oneli");}
static bool try_module_get(void *unused){if(ref_fail)return false; refs++;return true;}
static void module_put(void *unused){assert(refs);refs--;}
static void cpu_hotplug_disable(void){hotplug++;}
static void cpu_hotplug_enable(void){assert(hotplug && !firmware_owned);hotplug--;}
static bool cpu_latency_qos_request_active(struct pm_qos_request *r){return r->active;}
static void cpu_latency_qos_add_request(struct pm_qos_request *r,int v)
{assert(hotplug && refs && v==0);if(!qos_fail)r->active=true;}
static void cpu_latency_qos_remove_request(struct pm_qos_request *r)
{assert(r->active && !firmware_owned);r->active=false;}
static bool irqs_disabled(void){return irq_off;}
static struct cpuidle_driver *cpuidle_get_driver(void){return cpu==badcpu?NULL:&drv;}
static ktime_t ktime_get(void){return time_ms;}
static s64 ktime_ms_delta(ktime_t a,ktime_t b){return a-b;}
static int stop_machine(int(*fn)(void*),void *arg,const unsigned long *mask)
{int ret=0;assert(hotplug && refs);stops++;if(stop_fail)return -EBUSY;irq_off=true;
 for(cpu=0;cpu<online;cpu++){int r=fn(arg);if(r)ret=r;}irq_off=false;return ret;}
static int devm_add_action_or_reset(struct device *d,void(*fn)(void*),void *arg){return 0;}
struct step { unsigned long fn; u32 a,b,x,y,z; };
static struct step seq[32];
static unsigned int n,pos;
static void step(unsigned long fn,u32 a,u32 b,u32 x,u32 y,u32 z)
{ assert(n<32);seq[n++]=(struct step){fn,a,b,x,y,z}; }
static void arm_smccc_smc(unsigned long fn,u32 a,u32 b,u32 c,u32 d,u32 e,u32 f,u32 g,struct arm_smccc_res *r)
{struct step s;assert(pos<n && hotplug && refs);s=seq[pos++];
 assert(fn==s.fn && a==s.a && b==s.b);r->a0=s.x;r->a1=s.y;r->a2=s.z;
 /* even a rejected enable can leave a timer; only successful disable clears it */
 if((fn&255)==5 && a==3)firmware_owned=true;
 if((fn&255)==5 && a==2 && !s.x)firmware_owned=false;
}
#include "backend.inc"
static void clear_seq(void){assert(pos==n);n=pos=0;}
static void start_steps(u32 enable,u32 post)
{step(WDT_STATUS,0,0,0,0,0);step(WDT_TIME,9000,10000,0,0,0);
 step(WDT_CONTROL,3,0,enable,0,0);if(!enable){step(WDT_PET,0,0,0,0,0);step(WDT_STATUS,0,0,0,post,0);}}
static void stop_steps(u32 disable,u32 status)
{step(WDT_CONTROL,2,0,disable,0,0);step(WDT_STATUS,0,0,0,status,0);}
static void assert_off(void)
{assert(!watching && !healthy && !guarded && !refs && !hotplug && !idle_request.active);
 assert(watch_sleep_event(&watch_pm,PM_SUSPEND_PREPARE,NULL)==NOTIFY_OK);clear_seq();}
static void assert_held(void)
{assert(watching && guarded && refs==1 && hotplug==1 && idle_request.active);
 assert(pm_registered && watch_sleep_event(&watch_pm,PM_SUSPEND_PREPARE,NULL)==NOTIFY_BAD);}
int main(void)
{
 struct device dev={0};
 assert(!core_init());
 assert(!claim_watch(&dev));assert(claim_watch(&dev)==-EBUSY);release_watch_claim(NULL);assert(!atomic_read(&watch_claimed));
 online=7; assert(core_start(&wdd));assert_off();online=8;
 qos_fail=true;assert(core_start(&wdd));assert_off();qos_fail=false;
 ref_fail=true;assert(core_start(&wdd));assert_off();ref_fail=false;
 badcpu=4;assert(core_start(&wdd));assert_off();badcpu=99;
 stop_fail=true;assert(core_start(&wdd));assert_off();stop_fail=false;
 step(WDT_STATUS,0,0,0,1,0);assert(core_start(&wdd));assert_off();
 step(WDT_STATUS,0,0,0,0,0);step(WDT_TIME,9000,10000,1,0,0);assert(core_start(&wdd));assert_off();
 start_steps(1,0);assert(core_start(&wdd));assert_held();assert(oneli_watchcat_age_ms()==-1);clear_seq();
 stop_steps(1,1);assert(core_stop(&wdd));assert_held();clear_seq();
 stop_steps(0,0);assert(!core_stop(&wdd));assert_off();
 start_steps(0,0x80000001);assert(core_start(&wdd));assert_held();assert(!healthy);clear_seq();
 stop_steps(0,0);assert(!core_stop(&wdd));assert_off();
 start_steps(0,1);assert(!core_start(&wdd));assert_held();assert(healthy);clear_seq();
 time_ms=1000;step(WDT_STATUS,0,0,0,1,0);step(WDT_PET,0,0,0,0,0);step(WDT_STATUS,0,0,0,1,0);
 assert(!core_ping(&wdd));assert(oneli_watchcat_age_ms()==0);clear_seq();
 step(WDT_STATUS,0,0,0,0x80000001,0);assert(core_ping(&wdd));assert_held();assert(oneli_watchcat_age_ms()==-1);clear_seq();
 assert(core_ping(&wdd));clear_seq(); /* unhealthy: no more pets */
 stop_steps(0,1);assert(core_stop(&wdd));assert_held();clear_seq(); /* disable returned success, off not confirmed */
 stop_steps(0,0);assert(!core_stop(&wdd));assert_off();
 start_steps(0,1);assert(!core_start(&wdd));assert_held();clear_seq();
 step(WDT_STATUS,0,0,0,1,0);step(WDT_PET,0,0,1,0,0);assert(core_ping(&wdd));assert_held();clear_seq();
 stop_steps(0,0);assert(!core_stop(&wdd));assert_off();core_exit();
 puts("PASS actual backend against mocked SMC, stopper, QoS and ownership lifecycle");
 return 0;
}
