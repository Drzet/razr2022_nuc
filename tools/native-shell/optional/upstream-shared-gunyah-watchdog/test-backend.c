/* SPDX-License-Identifier: GPL-2.0-only
 * Actual shared state machine + explicitly mocked SMC, CPU and scheduler APIs.
 * Host only. check.py extracts backend through the lease interface.
 */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
#include <sys/types.h>
typedef uint32_t u32;
typedef int32_t s32;
typedef uint64_t u64;
typedef int64_t s64;
typedef int64_t ktime_t;
#define U64_MAX UINT64_MAX
#define THIS_MODULE NULL
#define IS_ENABLED(x) (x)
#define CONFIG_CPU_IDLE_GOV_MENU 1
#define CONFIG_CPU_IDLE_GOV_TEO 0
#define CONFIG_CPU_IDLE_GOV_LADDER 0
#define CONFIG_CPU_IDLE_GOV_HALTPOLL 0
#define CONFIG_IDLE_INJECT 0
#define CONFIG_ARM_PSCI_CPUIDLE 1
#define CONFIG_HOTPLUG_CPU 1
#define ARM_SMCCC_FAST_CALL 1U
#define ARM_SMCCC_SMC_32 0
#define ARM_SMCCC_OWNER_VENDOR_HYP 6
#define ARM_SMCCC_CALL_VAL(t,c,o,n) (((t)<<31U)|((c)<<30U)|((o)<<24U)|(n))
#define pr_info(...) ((void)0)
#define pr_err(...) ((void)0)
#define pr_err_ratelimited(...) ((void)0)
#define pr_warn_ratelimited(...) ((void)0)
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x,v) ((x)=(v))
#define smp_store_release(p,v) (*(p)=(v))
#define smp_load_acquire(p) (*(p))
#define EXPORT_SYMBOL_GPL(x)
typedef struct { int v; } atomic_t;
#define ATOMIC_INIT(v) { v }
static void atomic_inc(atomic_t *a){a->v++;}
#define DECLARE_WAIT_QUEUE_HEAD(x) int x
static void wake_up(int *q){}
struct mutex { bool held; };
#define DEFINE_MUTEX(x) struct mutex x
static void mutex_lock(struct mutex *m){assert(!m->held);m->held=true;}
static bool mutex_trylock(struct mutex *m){if(m->held)return false; m->held=true;return true;}
static void mutex_unlock(struct mutex *m){assert(m->held);m->held=false;}
struct pm_qos_request { bool active; };
struct wdt_fake_state { int exit_latency_ns; const char *name; };
struct cpuidle_driver { const char *name; int state_count; struct wdt_fake_state states[2]; };
struct arm_smccc_res { unsigned long a0,a1,a2,a3; };
struct task_struct; struct kobject; struct kobj_attribute;
struct notifier_block { int dummy; };
#define PM_SUSPEND_PREPARE 1
#define PM_HIBERNATION_PREPARE 2
#define PM_RESTORE_PREPARE 3
#define PM_POST_SUSPEND 4
#define PM_POST_HIBERNATION 5
#define PM_POST_RESTORE 6
#define NOTIFY_BAD 2
#define NOTIFY_OK 1
#define NOTIFY_DONE 0
#define sysfs_emit sprintf
static int kstrtobool(const char *s,bool *b){if(!strcmp(s,"1")){*b=true;return 0;}if(!strcmp(s,"0")){*b=false;return 0;}return -EINVAL;}
typedef struct { void (*func)(void *); void *info; } call_single_data_t;
#define INIT_CSD(c,f,d) do { (c)->func=(f); (c)->info=(d); } while(0)
#define DEFINE_PER_CPU(type,name) type name[8]
#define per_cpu_ptr(p,c) (&(*(p))[c])
#define this_cpu_ptr(p) per_cpu_ptr(p,cpu)
#define for_each_online_cpu(c) for(c=0;c<(int)online;c++)
#define for_each_possible_cpu(c) for(c=0;c<8;c++)
static unsigned int online=8, hotplug, cpu, badcpu=99, misscpu=99;
static unsigned long online_mask=255,present_mask=255,possible_mask=255;
#define cpu_online_mask (&online_mask)
#define cpu_present_mask (&present_mask)
#define cpu_possible_mask (&possible_mask)
static bool cpus_locked, qos_fail, firmware_owned;
static ktime_t now_ms;
static call_single_data_t *late;
static unsigned int late_cpu;
static struct cpuidle_driver drv={"psci_idle",2,{{1000,"WFI"},{750000,"PC"}}};
static unsigned int num_possible_cpus(void){return 8;}
static unsigned int num_present_cpus(void){return 8;}
static unsigned int num_online_cpus(void){return online;}
static bool cpumask_equal(const unsigned long *a,const unsigned long *b){return *a==*b;}
static bool cpus_read_trylock(void){if(cpus_locked)return false;cpus_locked=true;return true;}
static void cpus_read_unlock(void){assert(cpus_locked);cpus_locked=false;}
static void cpu_hotplug_disable(void){assert(!cpus_locked);hotplug++;}
static void cpu_hotplug_enable(void){assert(hotplug && !cpus_locked);hotplug--;}
static bool cpu_latency_qos_request_active(struct pm_qos_request *r){return r->active;}
static void cpu_latency_qos_add_request(struct pm_qos_request *r,int v)
{assert(hotplug && v==0);if(!qos_fail)r->active=true;}
static void cpu_latency_qos_remove_request(struct pm_qos_request *r)
{assert(r->active);r->active=false;}
static struct cpuidle_driver *cpuidle_get_driver(void){return cpu==badcpu?NULL:&drv;}
static ktime_t ktime_get(void){return now_ms;}
static ktime_t ktime_add_ms(ktime_t a,int b){return a+b;}
static s64 ktime_ms_delta(ktime_t a,ktime_t b){return a-b;}
static int ktime_compare(ktime_t a,ktime_t b){return a<b?-1:a>b;}
static void usleep_range(int a,int b){now_ms+=1;}
static void msleep(int a){now_ms+=a;}
static int smp_call_function_single_async(int n,call_single_data_t *c)
{assert(cpus_locked);cpu=n;if(cpu==misscpu){assert(!late);late=c;late_cpu=cpu;return 0;}c->func(c->info);return 0;}
struct step { unsigned long fn; u32 a,b,x,y,z; };
static struct step seq[64];
static unsigned int n,pos;
static void step(unsigned long fn,u32 a,u32 b,u32 x,u32 y,u32 z)
{assert(n<64);seq[n++]=(struct step){fn,a,b,x,y,z};}
static void arm_smccc_smc(unsigned long fn,u32 a,u32 b,u32 c,u32 d,u32 e,u32 f,u32 g,struct arm_smccc_res *r)
{struct step s;assert(pos<n);s=seq[pos++];assert(fn==s.fn && a==s.a && b==s.b);
 r->a0=s.x;r->a1=s.y;r->a2=s.z;
 if((fn&255)==5 && a==3)firmware_owned=true;
 if((fn&255)==5 && a==2 && !s.x)firmware_owned=false;
}
#include "backend.inc"
static void clear_seq(void){assert(pos==n);n=pos=0;}
static void arm_steps(u32 enable,u32 post)
{step(WDT_STATUS,0,0,0,0,0);step(WDT_TIME,16000,19000,0,0,0);
 step(WDT_CONTROL,3,0,enable,0,0);if(!enable){step(WDT_PET,0,0,0,0,0);step(WDT_STATUS,0,0,0,post,0);}}
static void feed_steps(void)
{step(WDT_STATUS,0,0,0,1,0);step(WDT_PET,0,0,0,0,0);step(WDT_STATUS,0,0,0,1,0);}
static void off_steps(u32 disable,u32 status)
{step(WDT_CONTROL,2,0,disable,0,0);step(WDT_STATUS,0,0,0,status,0);}
int main(void)
{
 int c;
 u64 token=0, old;
 ready=wanted=true;
 for_each_possible_cpu(c){struct oneli_cpu_ack *a=per_cpu_ptr(&acks,c);INIT_CSD(&a->csd,ack_cpu,a);}
 step(WDT_STATUS,0,0,0,1,0);assert(run_round(OP_ARM));assert(!owned && unowned_unclear);clear_seq();
 arm_steps(1,0);off_steps(0,0);assert(run_round(OP_ARM));assert(!owned && !firmware_owned);clear_seq();
 arm_steps(0,1);assert(!run_round(OP_ARM));assert(owned && healthy);clear_seq();
 /* Missed and late IPI. No SMC writes in either failed round; a full
  * fresh round is needed after the delayed callback completes. */
 misscpu=3;assert(run_round(OP_FEED)==-ETIMEDOUT);assert(!healthy && late);clear_seq();
 assert(run_round(OP_FEED)==-EAGAIN);clear_seq();
 misscpu=99;cpu=late_cpu;late->func(late->info);late=NULL;
 feed_steps();assert(!run_round(OP_FEED));assert(healthy);clear_seq();
 online=7;assert(oneli_watchdog_flip_join(&token));assert(!guards && !hotplug);online=8;
 badcpu=2;assert(oneli_watchdog_flip_join(&token));assert(!guards && !hotplug);badcpu=99;
 qos_fail=true;assert(oneli_watchdog_flip_join(&token));assert(!guards && !hotplug);qos_fail=false;
 step(WDT_STATUS,0,0,0,1,0);assert(!oneli_watchdog_flip_join(&token));assert(token && client==CLIENT_ACTIVE && guards && hotplug);clear_seq();
 assert(enabled_store(NULL,NULL,"0",1)==-EBUSY);assert(watch_pm_event(NULL,PM_SUSPEND_PREPARE,NULL)==NOTIFY_BAD);clear_seq();
 assert(oneli_watchdog_flip_age(token)==0);
 now_ms+=2000;step(WDT_STATUS,0,0,0,1,0);assert(!oneli_watchdog_flip_heartbeat(token));clear_seq();
 now_ms+=2000;feed_steps();assert(!run_round(OP_FEED));clear_seq();
 now_ms+=501;assert(run_round(OP_FEED)==-ESTALE);assert(client_bad && guards && hotplug);clear_seq();
 assert(oneli_watchdog_flip_heartbeat(token));clear_seq();
 assert(oneli_watchdog_flip_leave(token+1));assert(client==CLIENT_ACTIVE && guards);
 old=token;assert(!oneli_watchdog_flip_leave(token));assert(client==CLIENT_NONE && !guards && !hotplug && owned);clear_seq();
 feed_steps();assert(!run_round(OP_FEED));clear_seq();
 step(WDT_STATUS,0,0,0,1,0);assert(!oneli_watchdog_flip_join(&token));assert(token!=old);clear_seq();
 assert(oneli_watchdog_flip_heartbeat(old));clear_seq();
 step(WDT_STATUS,0,0,0,0x80000001,0);assert(oneli_watchdog_flip_heartbeat(token));assert(fatal && client_bad && guards);clear_seq();
 assert(oneli_watchdog_flip_age(token)==-1);
 assert(!oneli_watchdog_flip_leave(token));assert(!guards && owned);clear_seq();
 off_steps(1,1);assert(disable_locked());assert(owned && fatal);clear_seq();
 off_steps(0,0);assert(!disable_locked());assert(!owned && !fatal);clear_seq();
 arm_steps(0,1);assert(!run_round(OP_ARM));clear_seq();
 off_steps(0,0);assert(watch_pm_event(NULL,PM_SUSPEND_PREPARE,NULL)==NOTIFY_OK);assert(sleeping && !owned);clear_seq();
 assert(watch_pm_event(NULL,PM_POST_SUSPEND,NULL)==NOTIFY_OK);assert(!sleeping);clear_seq();
 arm_steps(0,1);assert(!run_round(OP_ARM));clear_seq();
 step(WDT_STATUS,0,0,0,1,0);assert(!oneli_watchdog_flip_join(&token));clear_seq();
 assert(watch_reboot(NULL,0,NULL)==NOTIFY_DONE);assert(owned && guards && shutting_down);clear_seq();
 off_steps(0,0);assert(!oneli_watchdog_flip_leave(token));assert(!owned && !guards);clear_seq();
 puts("PASS shared watchdog state machine: fresh CPU acknowledgments, checked SMC, flip lease and guards");
 return 0;
}
