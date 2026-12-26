// SPDX-License-Identifier: GPL-2.0-only
/*
 * Adds the microphone parts to the running device tree, one at a time and only in this order:
 *   echo parts > /sys/module/oneli_parts/parameters/add      then clocks, pins-on, va-on
 * "clocks" asks the ADSP for the four clocks of the audio registers, checks every answer and keeps them on.
 * The drivers of the pins and the macro do ask too, but they go on when the ADSP refuses (pm_clk_resume()
 * drops the error), and a register read without its clock resets the phone without a word.
 * There is no way to take them out again but a restart: drivers hold on to the nodes.
 */
#include <linux/clk.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include "blobs.h"

static const struct { const char *name; const u8 *dt; u32 size; } part[] = {
	{ "parts", parts_dtbo, sizeof(parts_dtbo) }, { "clocks" }, { "pins-on", pins_on_dtbo, sizeof(pins_on_dtbo) }, { "va-on", va_on_dtbo, sizeof(va_on_dtbo) },
};
static unsigned int done;
static bool broken;
static DEFINE_MUTEX(lock);

/* the two votes for the block first, then the two clocks, at the rate the macro driver wants */
static int clocks_on(void)
{
	static const char * const name[] = { "macro", "dcodec", "mclk", "npl" };
	struct device_node *np = of_find_node_by_path("/soc@0/codec@33f0000");
	struct clk *c;
	int i, ret;

	for (i = 0; i < ARRAY_SIZE(name); i++) {
		c = of_clk_get_by_name(np, name[i]);
		if (IS_ERR(c)) {
			ret = PTR_ERR(c);
			break;
		}
		ret = i < 2 ? 0 : clk_set_rate(c, 19200000);
		if (!ret)
			ret = clk_prepare_enable(c);	/* kept, also when a later one fails */
		if (ret)
			break;
	}
	of_node_put(np);
	pr_info("oneli-parts: clock %s: %d\n", name[min_t(int, i, 3)], ret);
	return ret;
}

static int add_set(const char *val, const struct kernel_param *kp)
{
	int id, ret;

	guard(mutex)(&lock);
	if (broken || done == ARRAY_SIZE(part) || !sysfs_streq(val, part[done].name))
		return -EINVAL;
	ret = part[done].dt ? of_overlay_fdt_apply(part[done].dt, part[done].size, &id, NULL) : clocks_on();
	pr_info("oneli-parts: %s: %d\n", part[done].name, ret);
	if (ret) {
		broken = true;
		return ret;
	}
	if (!done)
		__module_get(THIS_MODULE);
	done++;
	return 0;
}
static const struct kernel_param_ops add_ops = { .set = add_set };
module_param_cb(add, &add_ops, NULL, 0200);
MODULE_PARM_DESC(add, "next part: parts, clocks, pins-on, va-on");

static int __init parts_init(void) { return 0; }
module_init(parts_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("oneli microphone parts for the running device tree");
