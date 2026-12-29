// SPDX-License-Identifier: GPL-2.0-only
/* Read the three PMIC output configurations, including after returning
 * to unmodified margay4. Offsets from pinctrl-spmi-gpio.c (6ae44419).
 * No GPIO request, pinctrl selection, write, or general debugfs walk.
 */
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/regmap.h>

static int pin(const char *path, unsigned int number, char *buf)
{
	static const unsigned int offsets[] = { 4, 5, 0x40, 0x41, 0x44, 0x45, 0x46 };
	unsigned int i, base, v[ARRAY_SIZE(offsets)];
	struct platform_device *pdev;
	struct device_node *np;
	struct regmap *map;
	int ret;

	np = of_find_node_by_path(path);
	if (!np)
		return -ENODEV;
	ret = of_property_read_u32(np, "reg", &base);
	pdev = of_find_device_by_node(np);
	of_node_put(np);
	if (!pdev)
		return -ENODEV;
	map = dev_get_regmap(pdev->dev.parent, NULL);
	if (!map || ret || base != 0x8800) {
		ret = -ENODEV;
		goto done;
	}
	base += (number - 1) * 0x100;
	for (i = 0; i < ARRAY_SIZE(v); i++) {
		ret = regmap_read(map, base + offsets[i], &v[i]);
		if (ret)
			goto done;
	}
	ret = sprintf(buf, "%u %u %u %u %u %u %u\n", v[0], v[1], v[2],
		      v[3], v[4], v[5], v[6]);
done:
	put_device(&pdev->dev);
	return ret;
}

#define PMIC(n) "/soc@0/spmi@c400000/pmic@" n "/gpio@8800"

static int outputs(char *buf, const struct kernel_param *kp)
{
	int ce, low, high;

	ce = pin(PMIC("2"), 2, buf);
	if (ce < 0)
		return ce;
	low = pin(PMIC("3"), 1, buf + ce);
	if (low < 0)
		return low;
	high = pin(PMIC("3"), 3, buf + ce + low);
	return high < 0 ? high : ce + low + high;
}

static const struct kernel_param_ops pin_ops = { .get = outputs };
module_param_cb(outputs, &pin_ops, NULL, 0400);

static int __init pins_init(void)
{
	return of_machine_is_compatible("motorola,oneli") ? 0 : -ENODEV;
}

static void __exit pins_exit(void) {}
module_init(pins_init);
module_exit(pins_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Oneli CE and load switch configuration readback");
