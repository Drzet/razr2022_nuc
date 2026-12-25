// SPDX-License-Identifier: GPL-2.0-only
/*
 * Adds the parts of the bottom loudspeaker to the running device tree, one at a time and only in this order:
 *   echo parts > /sys/module/oneli_speaker/parameters/add     then clocks, pins-on, va-on, wsa-on, swr-on
 * As own-sound/oneli-parts.c, with the two clocks of the loudspeaker part.
 * "clocks" asks the ADSP for the six clocks of the audio registers, checks every answer and keeps them on.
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
	{ "wsa-on", wsa_on_dtbo, sizeof(wsa_on_dtbo) }, { "swr-on", swr_on_dtbo, sizeof(swr_on_dtbo) },
};
static unsigned int done;
static bool broken;
static DEFINE_MUTEX(lock);

/* the two votes for the block first, then the two clocks of each part, at the rate its driver wants */
static int clocks_on(void)
{
	static const struct { const char *node, *name; } want[] = {
		{ "/soc@0/codec@33f0000", "macro" }, { "/soc@0/codec@33f0000", "dcodec" }, { "/soc@0/codec@33f0000", "mclk" }, { "/soc@0/codec@33f0000", "npl" },
		{ "/soc@0/codec@3240000", "mclk" }, { "/soc@0/codec@3240000", "npl" },
	};
	struct device_node *np;
	struct clk *c;
	int i, ret = 0;

	for (i = 0; i < ARRAY_SIZE(want) && !ret; i++) {
		np = of_find_node_by_path(want[i].node);
		c = of_clk_get_by_name(np, want[i].name);
		of_node_put(np);
		if (IS_ERR(c)) {
			ret = PTR_ERR(c);
		} else {
			ret = i < 2 ? 0 : clk_set_rate(c, 19200000);
			if (!ret)
				ret = clk_prepare_enable(c);	/* kept, also when a later one fails */
		}
		pr_info("oneli-speaker: clock %s %s: %d\n", want[i].node, want[i].name, ret);
	}
	return ret;
}

static int add_set(const char *val, const struct kernel_param *kp)
{
	int id, ret;

	guard(mutex)(&lock);
	if (broken || done == ARRAY_SIZE(part) || !sysfs_streq(val, part[done].name))
		return -EINVAL;
	ret = part[done].dt ? of_overlay_fdt_apply(part[done].dt, part[done].size, &id, NULL) : clocks_on();
	pr_info("oneli-speaker: %s: %d\n", part[done].name, ret);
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
MODULE_PARM_DESC(add, "next part: parts, clocks, pins-on, va-on, wsa-on, swr-on");

static int __init parts_init(void) { return 0; }
module_init(parts_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("parts of the bottom loudspeaker for the running device tree");
