// SPDX-License-Identifier: GPL-2.0-only
/* Host-only substitutes for the extracted module. No device I/O. */
#include <assert.h>
#include <errno.h>
#include <limits.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define MODULE
#define CONFIG_ARM64
#define CONFIG_OF
#define CONFIG_HAVE_ARM_SMCCC
#define __init
#define __exit
#define MODULE_AUTHOR(x)
#define MODULE_DESCRIPTION(x)
#define MODULE_LICENSE(x)
#define module_init(x)
#define module_exit(x)
#define module_param_cb(a,b,c,d)
#define DEFINE_MUTEX(x) int x
#define mutex_lock(x) assert(!(*(x))++)
#define mutex_unlock(x) assert((*(x))-- == 1)
#define BIT(x) (1U << (x))
#define ARM_SMCCC_CALL_VAL(a,b,c,d) (0x86000000U | (d))
#define THIS_MODULE NULL
#define WDIOF_KEEPALIVEPING 1
#define WDIOF_MAGICCLOSE 2
static char diagnostic[256];
#define pr_err(...) snprintf(diagnostic, sizeof(diagnostic), __VA_ARGS__)
#define pr_info(...) printf(__VA_ARGS__)
#define pr_crit(...) ((void)0)
typedef uint32_t u32;
typedef int32_t s32;
enum { NOTIFY_DONE, NOTIFY_BAD, PM_SUSPEND_PREPARE, PM_POST_SUSPEND,
       PM_HIBERNATION_PREPARE, PM_POST_HIBERNATION, PM_RESTORE_PREPARE, PM_POST_RESTORE };
struct pid { int n; };
struct kernel_param { int n; };
struct kernel_param_ops { int (*set)(const char *, const struct kernel_param *);
	int (*get)(char *, const struct kernel_param *); };
struct notifier_block {
	int (*notifier_call)(struct notifier_block *, unsigned long, void *);
	int priority;
};
struct watchdog_device;
struct watchdog_ops {
	void *owner;
	int (*start)(struct watchdog_device *);
	int (*stop)(struct watchdog_device *);
	int (*ping)(struct watchdog_device *);
};
struct watchdog_info { const char *identity; int options; };
struct watchdog_device {
	const struct watchdog_info *info;
	const struct watchdog_ops *ops;
	int min_timeout, max_timeout, timeout;
};
struct arm_smccc_res { unsigned long a0, a1, a2; };
static struct pid threads[3], *current = threads + 1;
static int oneli, refs, pins, count, fail_at, stuck, flags, registrations;
static bool queued, stale;
static unsigned long logfn[64];
#define is_global_init(t) ((t) == threads)
#define task_pid(t) (t)
#define get_pid(t) (refs++, (t))
#define put_pid(t) do { if (t) refs--; } while (0)
#define __module_get(t) (pins++)
#define module_put(t) assert(pins-- == 1)
#define sysfs_streq(x,y) (!strcmp(x,y))
#define of_machine_is_compatible(x) (oneli && !strcmp(x,"motorola,oneli"))
#define register_reboot_notifier(x) ((void)(x), registrations++, 0)
#define register_pm_notifier(x) register_reboot_notifier(x)
#define watchdog_register_device(x) register_reboot_notifier(x)
#define unregister_reboot_notifier(x) (registrations--)
#define unregister_pm_notifier(x) (registrations--)
#define watchdog_unregister_device(x) (registrations--)

static void arm_smccc_smc(unsigned long fn, u32 a, u32 b, int c, int d, int e,
			  int f, int g, struct arm_smccc_res *r)
{
	assert(!(c | d | e | f | g) && count < 64);
	logfn[count++] = fn;
	if (count == fail_at) {
		r->a0 = 0xffffffffU;
		return;
	}
	switch (fn) {
	case 0x86000006: assert(!a && !b); r->a1 = flags | ((queued && flags) || (stale && !flags) ? BIT(31) : 0); r->a2 = 23; break;
	case 0x86000008: assert(!flags && a == 9000 && b == 10000); break;
	case 0x86000005:
		assert((a == 2 || a == 3) && !b);
		if (!stuck || a == 3)
			flags = a == 3;
		break;
	case 0x86000007: assert(flags && !a && !b); break;
	default: assert(0);
	}
}

#include "module.inc"

static void fresh(void)
{
	assert(!refs && !registrations && !pins);
	ready = used = owned = sleeping = shutting_down = false;
	count = fail_at = flags = stuck = 0;
	assert(!oneli_init() && count == 1 && logfn[0] == GUNYAH_WDT_STATUS);
	assert(wdt.ops->ping(&wdt) == -ESHUTDOWN && count == 1);
	assert(wdt.ops->start(&wdt) == -EPERM && count == 1);
}

int main(void)
{
	assert(oneli_init() == -ENODEV && !count);
	oneli = 1;
	for (unsigned int i = 1; i; i <<= 1) {
		flags = i;
		assert(oneli_init() == -EBUSY && !registrations);
		assert(logfn[count-1] == GUNYAH_WDT_STATUS);
	}
	fail_at = count + 1;
	assert(oneli_init() == -EOPNOTSUPP && !registrations);
	fresh();
	assert(power_event(NULL, PM_SUSPEND_PREPARE, NULL) == NOTIFY_DONE);
	assert(allow_once("1", NULL) == -EPERM);
	power_event(NULL, PM_POST_SUSPEND, NULL);
	assert(!permit_ops.set("1", NULL));
	current = threads + 2;
	assert(wdt.ops->start(&wdt) == -EPERM && count == 1);
	current = threads + 1;
	flags = 1;
	assert(wdt.ops->start(&wdt) == -EBUSY && count == 2);
	oneli_exit();
	assert(count == 2 && flags);
	char buf[16];
	fresh();
	queued = true;
	assert(!allow_once("1", NULL));
	assert(wdt.ops->start(&wdt) == -EBUSY);
	assert(strstr(diagnostic, "post-ping failed a0=00000000 a1=80000001 a2=00000017"));
	assert(!flags && !pins && !owned);
	assert(owned_ops.get(buf, NULL) == 2 && !strcmp(buf, "0\n"));
	queued = false;
	oneli_exit();
	for (int i = 2; i <= 6; ++i) {
		fresh();
		assert(!allow_once("1", NULL));
		fail_at = i;
		assert(wdt.ops->start(&wdt) && !flags && !owned && !pins);
		oneli_exit();
	}
	fresh();
	assert(!allow_once("1", NULL));
	assert(!wdt.ops->start(&wdt) && flags && count == 6);
	assert(!wdt.ops->ping(&wdt));
	stale = true;
	assert(wdt.ops->stop(&wdt) == -EBUSY && owned && pins == 1);
	assert(strstr(diagnostic, "disarm failed a0=00000000 a1=80000000"));
	stale = false;
	assert(!wdt.ops->stop(&wdt) && !owned && !pins);
	oneli_exit();
	fresh();
	assert(!allow_once("1", NULL));
	assert(!wdt.ops->start(&wdt));
	assert(power_event(NULL, PM_SUSPEND_PREPARE, NULL) == NOTIFY_BAD);
	assert(!wdt.ops->stop(&wdt) && !flags);
	assert(allow_once("1", NULL) == -EPERM);
	oneli_exit();
	fresh();
	assert(!allow_once("1", NULL));
	assert(!wdt.ops->start(&wdt));
	stuck = 1;
	assert(wdt.ops->stop(&wdt) && owned && pins == 1);
	stuck = 0;
	fail_at = count + 1;
	shutdown_event(NULL, 0, NULL);
	assert(!flags && !owned && wdt.ops->ping(&wdt) == -ESHUTDOWN);
	oneli_exit();
	fresh();
	assert(!allow_once("1", NULL));
	stuck = 1;
	fail_at = 5;
	assert(wdt.ops->start(&wdt) && owned && pins == 1);
	assert(owned_ops.get(buf, NULL) == 2 && !strcmp(buf, "1\n"));
	puts("PASS: status gate, single opener, lifecycle and error paths");
}
