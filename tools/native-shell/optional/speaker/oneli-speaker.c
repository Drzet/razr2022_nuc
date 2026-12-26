// SPDX-License-Identifier: GPL-2.0-only
/*
 * Adds the loudspeaker parts to the running device tree, one at a time and only in this order:
 *   echo parts > /sys/module/oneli_speaker/parameters/add     then clocks, pins-on, va-on, wsa-on, swr-on, link-both or link-right
 * As own-sound/oneli-parts.c, with the two clocks of the loudspeaker part.
 * Reading .../va, .../wsa and .../swr gives registers as the hardware has them, not as the kernel remembers them.
 * They answer only once the six clocks are on, which are never switched off again, and swr only while SoundWire runs.
 *   echo clear > .../poke    clears the frame counter of the loudspeaker part, as Motorola's driver does
 *   echo older > .../poke    asks for the two older clocks of the loudspeaker part too
 */
#include <linux/clk.h>
#include <linux/io.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/pm_runtime.h>
#include "blobs.h"

static const struct { const char *name; const u8 *dt; u32 size; } part[] = {
	{ "parts", parts_dtbo, sizeof(parts_dtbo) }, { "clocks" }, { "pins-on", pins_on_dtbo, sizeof(pins_on_dtbo) }, { "va-on", va_on_dtbo, sizeof(va_on_dtbo) },
	{ "wsa-on", wsa_on_dtbo, sizeof(wsa_on_dtbo) }, { "swr-on", swr_on_dtbo, sizeof(swr_on_dtbo) },
	{ "link-both", link_both_dtbo, sizeof(link_both_dtbo) }, { "link-right", link_right_dtbo, sizeof(link_right_dtbo) },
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

#define CLOCKS 1	/* place of "clocks" in the list */
#define LINKS 6		/* place of the first of the two links, only one is taken */
static int add_set(const char *val, const struct kernel_param *kp)
{
	int id, ret, n;

	guard(mutex)(&lock);
	n = done == LINKS && sysfs_streq(val, part[LINKS + 1].name) ? LINKS + 1 : done;
	if (broken || done > LINKS || !sysfs_streq(val, part[n].name))
		return -EINVAL;
	ret = part[n].dt ? of_overlay_fdt_apply(part[n].dt, part[n].size, &id, NULL) : clocks_on();
	pr_info("oneli-speaker: %s: %d\n", part[n].name, ret);
	if (ret) {
		broken = true;
		return ret;
	}
	if (!done)
		__module_get(THIS_MODULE);
	done++;
	return 0;
}

static void __iomem *va, *wsa, *swr;

static int map_all(void)
{
	if (done <= CLOCKS)
		return -EAGAIN;
	if (!va)
		va = ioremap(0x33f0000, 0x1000);
	if (!wsa)
		wsa = ioremap(0x3240000, 0x1000);
	if (!swr)
		swr = ioremap(0x3250000, 0x2000);
	return va && wsa && swr ? 0 : -ENOMEM;
}

/* what the drivers themselves read or write, nothing whose reading changes anything */
static const u16 va_regs[] = { 0x00, 0x04, 0x08, 0x80, 0x84, 0xc0, 0xc4, 0xc8 };
static const u16 wsa_regs[] = { 0x00, 0x04, 0x08, 0x80, 0x84, 0x88, 0x100, 0x104, 0x108, 0x10c, 0x110,
	0x400, 0x404, 0x408, 0x40c, 0x410, 0x414, 0x418, 0x41c, 0x44c, 0x480, 0x484, 0x488, 0x48c, 0x490, 0x494, 0x498, 0x49c, 0x4cc };
static const u16 wsa_25_regs[] = { 0xac, 0xb0, 0xdc };	/* only from hardware version 2.5 on */
static const u16 swr_regs[] = { 0x00, 0x04, 0x14, 0x100, 0x104, 0x200, 0x30c, 0x101c, 0x105c, 0x1044, 0x1048, 0x104c, 0x1090 };

static int regs(char *b, int n, void __iomem *base, const u16 *r, int count)
{
	while (count--) {
		n += scnprintf(b + n, PAGE_SIZE - n, "%03x=%x ", *r, readl(base + *r));
		r++;
	}
	return n;
}
static int va_get(char *b, const struct kernel_param *kp)
{
	int ret, n;

	guard(mutex)(&lock);
	ret = map_all();
	if (ret)
		return ret;
	n = regs(b, 0, va, va_regs, ARRAY_SIZE(va_regs));
	return n + scnprintf(b + n, PAGE_SIZE - n, "version %u.%u.%u\n", readl(va + 0xc0) & 0xff, readl(va + 0xc8) >> 4 & 0xf, readl(va + 0xc8) & 0xf);
}
static int wsa_get(char *b, const struct kernel_param *kp)
{
	int ret, n;

	guard(mutex)(&lock);
	ret = map_all();
	if (ret)
		return ret;
	n = regs(b, 0, wsa, wsa_regs, ARRAY_SIZE(wsa_regs));
	if ((readl(va + 0xc0) & 0xff) == 2 && (readl(va + 0xc8) >> 4 & 0xf) >= 5)
		n = regs(b, n, wsa, wsa_25_regs, ARRAY_SIZE(wsa_25_regs));
	return n + scnprintf(b + n, PAGE_SIZE - n, "\n");
}
static int swr_get(char *b, const struct kernel_param *kp)
{
	struct platform_device *pd = NULL;
	struct device_node *np;
	int ret, n, p;

	guard(mutex)(&lock);
	ret = map_all();
	if (ret)
		return ret;
	np = of_find_node_by_path("/soc@0/soundwire-oneli@3250000");
	if (np)
		pd = of_find_device_by_node(np);
	of_node_put(np);
	if (!pd)
		return scnprintf(b, PAGE_SIZE, "no SoundWire\n");
	/* its clock comes from the loudspeaker part and is off while it sleeps */
	if (pm_runtime_get_if_active(&pd->dev) <= 0) {
		n = scnprintf(b, PAGE_SIZE, "asleep\n");
	} else {
		if (!(readl(wsa) & 1) || !(readl(wsa + 8) & 1)) {
			n = scnprintf(b, PAGE_SIZE, "awake without its clock, not read\n");
		} else {
			n = regs(b, 0, swr, swr_regs, ARRAY_SIZE(swr_regs));
			for (p = 1; p <= 8; p++)
				n += scnprintf(b + n, PAGE_SIZE - n, "port%d=%x/%x ", p, readl(swr + 0x1024 + 0x100 * p), readl(swr + 0x1064 + 0x100 * p));
			n += scnprintf(b + n, PAGE_SIZE - n, "\n");
		}
		pm_runtime_put(&pd->dev);
	}
	put_device(&pd->dev);
	return n;
}

/* WSA_CORE_MCLK and WSA_CORE_NPL_MCLK, the numbers of qcom,q6dsp-lpass-ports.h */
static int older_clocks(void)
{
	static const int id[] = { 54, 55 };
	struct of_phandle_args a = { .args_count = 2 };
	struct clk *c;
	int i, ret = 0;

	a.np = of_find_node_by_path("/soc@0/remoteproc@3000000/glink-edge/gpr/service@2/clock-controller");
	for (i = 0; i < ARRAY_SIZE(id) && !ret; i++) {
		a.args[0] = id[i];
		a.args[1] = 1;
		c = of_clk_get_from_provider(&a);
		ret = PTR_ERR_OR_ZERO(c);
		if (!ret)
			ret = clk_set_rate(c, 19200000);
		if (!ret)
			ret = clk_prepare_enable(c);
		pr_info("oneli-speaker: older clock %d: %d\n", id[i], ret);
	}
	of_node_put(a.np);
	return ret;
}
static int poke_set(const char *val, const struct kernel_param *kp)
{
	int ret;
	u32 v;

	guard(mutex)(&lock);
	ret = map_all();
	if (ret)
		return ret;
	if (sysfs_streq(val, "older"))
		return older_clocks();
	if (!sysfs_streq(val, "clear"))
		return -EINVAL;
	v = readl(wsa + 4);
	writel(v | 2, wsa + 4);
	writel(v & ~2, wsa + 4);
	pr_info("oneli-speaker: frame counter cleared, was %x, is %x\n", v, readl(wsa + 4));
	return 0;
}
static const struct kernel_param_ops add_ops = { .set = add_set };
module_param_cb(add, &add_ops, NULL, 0200);
MODULE_PARM_DESC(add, "next part: parts, clocks, pins-on, va-on, wsa-on, swr-on, link-both or link-right");
static const struct kernel_param_ops va_ops = { .get = va_get }, wsa_ops = { .get = wsa_get }, swr_ops = { .get = swr_get }, poke_ops = { .set = poke_set };
module_param_cb(va, &va_ops, NULL, 0400);
module_param_cb(wsa, &wsa_ops, NULL, 0400);
module_param_cb(swr, &swr_ops, NULL, 0400);
module_param_cb(poke, &poke_ops, NULL, 0200);

static int __init parts_init(void) { return 0; }
module_init(parts_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("loudspeaker parts and registers for the running device tree");
