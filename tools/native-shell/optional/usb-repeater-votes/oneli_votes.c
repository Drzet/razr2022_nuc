// SPDX-License-Identifier: GPL-2.0
/* Oneli #142/#101: two additional consumer votes, no USB programming. */
#include <linux/device.h>
#include <linux/err.h>
#include <linux/kernel.h>
#include <linux/kstrtox.h>
#include <linux/module.h>
#include <linux/moduleparam.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/regulator/consumer.h>
#include <linux/string.h>

struct rail {
	const char *supply;
	const char *name;
	u32 dt_min, min, max;
	struct regulator *reg;
	bool voted, enabled;
};

/* Enable 1.8 V before 3 V; unwind in reverse order, as PTN3222 does. */
static struct rail rails[] = {
	{ "vdd1v8", "oneli-s10b-radio-io-usb-dp", 1800000, 1800000, 1800000 },
	{ "vdd3v3", "oneli-l2b-usb-dp", 2700000, 3075000, 3300000 },
};
static struct device *consumer;
static DEFINE_MUTEX(lock);
static int status;
/* 1 = held; 2 = released; -1 = init failed, -2 = cleanup failure. */
module_param(status, int, 0444);
MODULE_PARM_DESC(status, "1 held, 2 released, -1 incomplete init, -2 cleanup fault");
static bool armed;
static bool uncertain_disable;

static int verify_provider(struct device_node *np, const struct rail *r)
{
	struct device_node *provider;
	const char *name;
	char prop[32];
	u32 min, max;
	int ret = -EINVAL;

	snprintf(prop, sizeof(prop), "%s-supply", r->supply);
	provider = of_parse_phandle(np, prop, 0);
	if (!provider)
		return -ENODEV;

	if (!of_property_read_string(provider, "regulator-name", &name) &&
	    !strcmp(name, r->name) &&
	    !of_property_read_u32(provider, "regulator-min-microvolt", &min) &&
	    !of_property_read_u32(provider, "regulator-max-microvolt", &max) &&
	    min == r->dt_min && max == r->max &&
	    !of_find_property(provider, "regulator-coupled-with", NULL))
		ret = 0;
	of_node_put(provider);
	return ret;
}

/* Return only when all known votes are removed; never force-disable. */
static int release_votes(void)
{
	struct rail *r;
	int i, ret;

	if (uncertain_disable)
		return -EIO; /* public API cannot establish count after error */

	for (i = ARRAY_SIZE(rails) - 1; i >= 0; i--) {
		r = &rails[i];
		if (!r->reg)
			continue;
		if (r->enabled) {
			ret = regulator_disable(r->reg);
			if (ret) {
				/* Some error paths occur after count decrement. */
				uncertain_disable = true;
				pr_err("oneli_votes: %s disable uncertain (%d)\n",
				       r->name, ret);
				return ret;
			}
			r->enabled = false;
		}
		if (r->voted) {
			/* Same relaxation as the stock-equivalent native driver. */
			ret = regulator_set_voltage(r->reg, 0, r->max);
			if (ret) {
				pr_err("oneli_votes: %s relax failed (%d)\n",
				       r->name, ret);
				return ret;
			}
			r->voted = false;
		}
		regulator_put(r->reg);
		r->reg = NULL;
	}
	if (consumer) {
		root_device_unregister(consumer);
		consumer = NULL;
	}
	return 0;
}

/* A normal rmmod cannot discard unresolved regulator references. */
static int release_set(const char *val, const struct kernel_param *kp)
{
	bool request;
	int ret;

	ret = kstrtobool(val, &request);
	if (ret || !request)
		return -EINVAL;
	mutex_lock(&lock);
	if (!armed) {
		ret = status == 2 ? 0 : -EINVAL;
		mutex_unlock(&lock);
		return ret;
	}
	ret = release_votes();
	if (ret) {
		status = -2;
		mutex_unlock(&lock);
		return ret;
	}
	status = 2;
	armed = false;
	mutex_unlock(&lock);
	module_put(THIS_MODULE);
	return 0;
}
static const struct kernel_param_ops release_ops = { .set = release_set };
module_param_cb(release, &release_ops, NULL, 0200);
MODULE_PARM_DESC(release, "Write 1 after restoring USB on/active, then rmmod");

static int __init votes_init(void)
{
	struct device_node *np, *second;
	const char *profile;
	struct rail *r;
	u32 addr;
	int i, ret, uv;

	if (!of_machine_is_compatible("motorola,oneli"))
		return -ENODEV;
	np = of_find_compatible_node(NULL, NULL, "nxp,ptn3222");
	if (!np)
		return -ENODEV;
	second = of_find_compatible_node(of_node_get(np), NULL, "nxp,ptn3222");
	if (second) {
		of_node_put(second);
		ret = -EINVAL;
		goto put_np;
	}
	if (!of_device_is_available(np) ||
	    of_property_read_string(np, "nxp,usb2-tuning-profile", &profile) ||
	    strcmp(profile, "motorola,oneli") ||
	    of_property_read_u32(np, "reg", &addr) || addr != 0x4f) {
		ret = -EINVAL;
		goto put_np;
	}
	for (i = 0; i < ARRAY_SIZE(rails); i++) {
		ret = verify_provider(np, &rails[i]);
		if (ret)
			goto put_np;
	}

	consumer = root_device_register("oneli_repeater_votes");
	if (IS_ERR(consumer)) {
		ret = PTR_ERR(consumer);
		consumer = NULL;
		goto put_np;
	}
	/* Use a separate consumer identity, and phandles, not aliases/dummies. */
	for (i = 0; i < ARRAY_SIZE(rails); i++) {
		r = &rails[i];
		r->reg = of_regulator_get_optional(consumer, np, r->supply);
		if (IS_ERR(r->reg)) {
			ret = PTR_ERR(r->reg);
			r->reg = NULL;
			goto unwind;
		}
		/* Do not experimentally power a rail from the off state at load. */
		ret = regulator_is_enabled(r->reg);
		if (ret <= 0) {
			ret = ret < 0 ? ret : -EIO;
			goto unwind;
		}
		uv = regulator_get_voltage(r->reg);
		if (uv < 0 || uv < r->min || uv > r->max) {
			ret = uv < 0 ? uv : -ERANGE;
			goto unwind;
		}
	}
	of_node_put(np);
	np = NULL;
	for (i = 0; i < ARRAY_SIZE(rails); i++) {
		r = &rails[i];
		ret = regulator_set_voltage(r->reg, r->min, r->max);
		if (ret)
			goto unwind;
		r->voted = true;
		ret = regulator_enable(r->reg);
		if (ret)
			goto unwind;
		r->enabled = true;
	}
	__module_get(THIS_MODULE);
	armed = true;
	status = 1;
	pr_info("oneli_votes: two additional rail votes held\n");
	return 0;

unwind:
	of_node_put(np);
	if (release_votes()) {
		/* Keep handles and module alive; script reports a failed trial. */
		__module_get(THIS_MODULE);
		armed = true;
		status = -1;
		pr_err("oneli_votes: initialization failed (%d), cleanup incomplete\n", ret);
		return 0;
	}
	return ret;
put_np:
	of_node_put(np);
	return ret;
}

static void __exit votes_exit(void)
{
	/* A self-reference prevents normal unload until release succeeds. */
	WARN_ON(armed || consumer);
}
module_init(votes_init);
module_exit(votes_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Temporary Oneli eUSB2 repeater supply votes");
