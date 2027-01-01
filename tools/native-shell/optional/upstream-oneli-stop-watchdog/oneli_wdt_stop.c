// SPDX-License-Identifier: GPL-2.0-only
/*
 * Gunyah ABI adapted from flip's existing watchdog.patch + split.patch.
 * Copyright (c) Qualcomm Technologies, Inc. and/or its subsidiaries.
 * Original Gunyah watchdog author: Hrishabh Rajput.
 *
 * One deliberately disruptive Oneli Margay6 diagnostic; no watchdog device.
 */
#include <linux/arm-smccc.h>
#include <linux/bitops.h>
#include <linux/cpumask.h>
#include <linux/errno.h>
#include <linux/init.h>
#include <linux/irqflags.h>
#include <linux/kernel.h>
#include <linux/limits.h>
#include <linux/math64.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/power_supply.h>
#include <linux/processor.h>
#include <linux/stop_machine.h>
#include <linux/string.h>
#include <linux/utsname.h>
#include <asm/arch_timer.h>
#include <clocksource/arm_arch_timer.h>
#include <generated/utsrelease.h>

#if !defined(CONFIG_ARM64) || !defined(CONFIG_SMP) || !defined(CONFIG_ARM_ARCH_TIMER)
#error "This external diagnostic requires ARM64 SMP and the architectural timer"
#endif
#if IS_ENABLED(CONFIG_GUNYAH_WATCHDOG)
#error "Do not build with the competing native Gunyah watchdog driver"
#endif

#define WDT_CALL(n) ARM_SMCCC_CALL_VAL(ARM_SMCCC_FAST_CALL, ARM_SMCCC_SMC_32, \
				       ARM_SMCCC_OWNER_VENDOR_HYP, (n))
#define WDT_CONTROL WDT_CALL(5)
#define WDT_STATUS  WDT_CALL(6)
#define WDT_PET     WDT_CALL(7)
#define WDT_TIME    WDT_CALL(8)
#define WDT_DISABLE 2U
#define WDT_ENABLE  3U
#define BARK_MS     9000U
#define BITE_MS     10000U
#define WAIT_SEC    30U
#define NCORES      8U
#define ONELI_CNTFRQ 19200000U
#define COUNTER_MASK GENMASK_ULL(55, 0)
#define ANY_STATUS U32_MAX
/* A second, finite instruction-count bound if the counter stops advancing.
 * It cannot provide a wall-time bound if EL2/SMC/counter access itself hangs.
 */
#define ITERATION_CAP (1ULL << 31)

static bool execute;
module_param(execute, bool, 0400);
MODULE_PARM_DESC(execute, "Explicit owner-approved one-shot test (default false)");

enum stage {
	PRE_START, DEADLINES, ENABLE, FIRST_PET, POST_PET,
	BEFORE_DISABLE, DISABLE, AFTER_DISABLE, NR_STAGES
};

static const char * const stage_name[NR_STAGES] = {
	"pre-start", "deadlines", "enable", "first-pet", "post-pet",
	"before-disable", "disable", "after-disable"
};

struct reply {
	bool seen;
	u32 a0, a1, a2;
	int error;
};

struct result {
	struct reply replies[NR_STAGES];
	u32 rate;
	u64 deadline_ticks, elapsed_ticks, armed_ticks;
	bool entered, owned, off, post_pet, deadline_reached;
	bool iteration_limit, counter_anomaly;
	int setup_error, cleanup_error;
};

static bool all_cores_online(void)
{
	return num_possible_cpus() == NCORES &&
	       num_present_cpus() == NCORES &&
	       num_online_cpus() == NCORES &&
	       cpumask_equal(cpu_online_mask, cpu_present_mask) &&
	       cpumask_equal(cpu_online_mask, cpu_possible_mask);
}

/* Process-context GLINK queries; none is run inside stop_machine. */
static int require_unplugged(const char *name)
{
	struct power_supply *psy;
	union power_supply_propval val = {};
	int ret;

	psy = power_supply_get_by_name(name);
	if (!psy)
		return -ENODEV;

	ret = power_supply_get_property(psy, POWER_SUPPLY_PROP_ONLINE, &val);
	power_supply_put(psy);
	if (ret)
		return ret;
	return val.intval == 0 ? 0 : -EBUSY;
}

static int require_flip_not_charging(void)
{
	struct power_supply *psy;
	union power_supply_propval val = {};
	int ret;

	psy = power_supply_get_by_name("oneli-flip");
	if (!psy)
		return -ENODEV;
	ret = power_supply_get_property(psy, POWER_SUPPLY_PROP_STATUS, &val);
	power_supply_put(psy);
	if (ret)
		return ret;
	switch (val.intval) {
	case POWER_SUPPLY_STATUS_DISCHARGING:
	case POWER_SUPPLY_STATUS_NOT_CHARGING:
	case POWER_SUPPLY_STATUS_FULL:
		return 0;
	default:
		return -EBUSY;
	}
}

/* SMCCC 1.0 wrapper, as in the actual successful split module. No printk,
 * locks, allocation, wait queues, GLINK or Linux timer in the stopped world.
 */
static int call(struct result *r, enum stage stage, unsigned long fn,
		u32 arg1, u32 arg2, u32 expect)
{
	struct arm_smccc_res res = {};
	struct reply *p = &r->replies[stage];

	arm_smccc_smc(fn, arg1, arg2, 0, 0, 0, 0, 0, &res);
	p->seen = true;
	p->a0 = (u32)res.a0;
	p->a1 = (u32)res.a1;
	p->a2 = (u32)res.a2;
	if ((s32)p->a0 == -1)
		p->error = -EOPNOTSUPP;
	else if (p->a0)
		p->error = -EINVAL;
	else if (fn == WDT_STATUS && expect != ANY_STATUS && p->a1 != expect)
		p->error = -EBUSY;
	return p->error;
}

static u64 ticks_since(u64 start)
{
	return (arch_timer_read_counter() - start) & COUNTER_MASK;
}

/* stop_machine(fn, ..., NULL) stops every online CPU but invokes fn on exactly
 * one of them. The hotplug read lock is held by stop_machine itself. Taking a
 * second read lock in the caller is wrong, and cpuslocked is not exported.
 *
 * Arm only in MULTI_STOP_RUN, after every stopper has disabled interrupts.
 * This intentionally eliminates the gap in which the guest could go idle
 * between first pet and rendezvous. No bark handler is installed here.
 */
static int stopped(void *data)
{
	struct result *r = data;
	u64 start, pet_start, i;
	int ret, disable_ret, off_ret;

	r->entered = true;
	if (!irqs_disabled() || !all_cores_online() ||
	    arch_timer_get_cntfrq() != r->rate) {
		r->setup_error = -EBUSY;
		return r->setup_error;
	}
	start = arch_timer_read_counter();

	ret = call(r, PRE_START, WDT_STATUS, 0, 0, 0);
	if (ret)
		goto failed;
	ret = call(r, DEADLINES, WDT_TIME, BARK_MS, BITE_MS, 0);
	if (ret)
		goto failed;
	/* Do not arm if SMC setup consumed a material part of the window. */
	if (ticks_since(start) >= r->rate) {
		ret = -ETIMEDOUT;
		goto failed;
	}

	/* After attempting enable, even an error may mean firmware owns a
	 * running timer. From here every returning path attempts disarm.
	 */
	r->owned = true;
	ret = call(r, ENABLE, WDT_CONTROL, WDT_ENABLE, 0, 0);
	if (ret)
		goto disarm;
	ret = call(r, FIRST_PET, WDT_PET, 0, 0, 0);
	if (ret)
		goto disarm;
	pet_start = arch_timer_read_counter();
	ret = call(r, POST_PET, WDT_STATUS, 0, 0, 1);
	if (ret)
		goto disarm;
	r->post_pet = true;

	for (i = 0; i < ITERATION_CAP; i++) {
		r->elapsed_ticks = ticks_since(start);
		if (r->elapsed_ticks > r->deadline_ticks + r->rate) {
			r->counter_anomaly = true;
			break;
		}
		if (r->elapsed_ticks >= r->deadline_ticks) {
			r->deadline_reached = true;
			break;
		}
		cpu_relax();
	}
	r->armed_ticks = ticks_since(pet_start);
	if (!r->deadline_reached && !r->counter_anomaly)
		r->iteration_limit = true;

disarm:
	r->setup_error = ret;
	/* Capture raw status before any disable; bit 31 is the queued-bite
	 * indication in public Gunyah. A survivor can have any state here.
	 * Do not interpret that bit as a completed physical reset.
	 */
	call(r, BEFORE_DISABLE, WDT_STATUS, 0, 0, ANY_STATUS);
	disable_ret = call(r, DISABLE, WDT_CONTROL, WDT_DISABLE, 0, 0);
	off_ret = call(r, AFTER_DISABLE, WDT_STATUS, 0, 0, 0);
	r->cleanup_error = disable_ret ? disable_ret : off_ret;
	r->off = !r->cleanup_error;
	r->owned = !r->off;
	r->elapsed_ticks = ticks_since(start);
	return r->cleanup_error ? r->cleanup_error : ret;

failed:
	/* No enable attempted. Do not disable anything we do not own. */
	r->setup_error = ret;
	r->elapsed_ticks = ticks_since(start);
	return ret;
}

static u64 to_ms(u64 ticks, u32 rate)
{
	/* A broken counter must not wrap the diagnostic's multiplication. */
	if (ticks > U64_MAX / 1000)
		return U64_MAX;
	return div_u64(ticks * 1000, rate);
}

static void report(const struct result *r, int ret)
{
	unsigned int i;

	for (i = 0; i < NR_STAGES; i++) {
		const struct reply *p = &r->replies[i];

		if (p->seen)
			pr_info("oneli-wdt-stop: %s a0=%08x a1=%08x a2=%08x error=%d\n",
				stage_name[i], p->a0, p->a1, p->a2, p->error);
	}
	pr_info("oneli-wdt-stop: stop_machine=%d entered=%d setup=%d cleanup=%d post_pet=%d off=%d elapsed_ms=%llu unfed_ms=%llu deadline=%d iteration_limit=%d counter_anomaly=%d\n",
		ret, r->entered, r->setup_error, r->cleanup_error,
		r->post_pet, r->off,
		(unsigned long long)to_ms(r->elapsed_ticks, r->rate),
		(unsigned long long)to_ms(r->armed_ticks, r->rate),
		r->deadline_reached, r->iteration_limit, r->counter_anomaly);
}

static int __init test_init(void)
{
	struct result r = {};
	int ret;

	if (!execute)
		return -EPERM;
	if (!of_machine_is_compatible("motorola,oneli") ||
	    strcmp(UTS_RELEASE, "7.3.0-rc6-margay6") ||
	    strcmp(init_utsname()->release, UTS_RELEASE))
		return -ENODEV;
	if (!all_cores_online())
		return -EBUSY;

	ret = require_flip_not_charging();
	if (ret)
		goto refuse;
	ret = require_unplugged("qcom-battmgr-usb");
	if (ret)
		goto refuse;
	ret = require_unplugged("qcom-battmgr-wls");
	if (ret)
		goto refuse;

	r.rate = arch_timer_get_cntfrq();
	if (r.rate != ONELI_CNTFRQ)
		return -ENODEV;
	r.deadline_ticks = (u64)r.rate * WAIT_SEC;

	pr_notice("oneli-wdt-stop: entering all-core stop, 9s bark/10s bite; no auto-retry\n");
	ret = stop_machine(stopped, &r, NULL);
	report(&r, ret);

	if (r.owned) {
		/* Do NOT return a failed init if ownership is unresolved. Retain
		 * the module and pin it permanently until a normal reboot. There
		 * are no workers, callbacks or automatic pets left running.
		 * This is an error, NOT a successfully completed test.
		 */
		__module_get(THIS_MODULE);
		pr_crit("oneli-wdt-stop: STOP: disarm unconfirmed; reset possible; module pinned; remain unplugged and recover normally, do not repeat\n");
		return 0;
	}
	if (ret || !r.post_pet || !r.off) {
		pr_err("oneli-wdt-stop: STOP: setup refused/failed; no successful expiry test; do not repeat\n");
		return ret < 0 ? ret : -EIO;
	}
	if (r.iteration_limit || r.counter_anomaly ||
	    r.armed_ticks < (u64)r.rate * (WAIT_SEC - 1) ||
	    r.armed_ticks > r.deadline_ticks + r.rate) {
		pr_err("oneli-wdt-stop: STOP: counter/iteration guard; off confirmed, inconclusive, do not repeat\n");
		return -ECANCELED;
	}
	pr_notice("oneli-wdt-stop: STOP: survived full bounded freeze; off confirmed; expiry not observed, do not repeat\n");
	return -ECANCELED; /* No resident module on verified off. */
refuse:
	pr_err("oneli-wdt-stop: STOP: charger/flip state not clear (%d), no arm\n", ret);
	return ret;
}

static void __exit test_exit(void)
{
	/* A retained unresolved-ownership module is pinned and cannot get here. */
}

module_init(test_init);
module_exit(test_exit);
MODULE_AUTHOR("Hrishabh Rajput (ABI), flip (split diagnostic), upstream (stop test)");
MODULE_DESCRIPTION("One-shot Oneli Margay6 all-core Gunyah watchdog test");
MODULE_LICENSE("GPL");
