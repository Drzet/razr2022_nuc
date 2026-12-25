/* SPDX-License-Identifier: GPL-2.0-only */
/* QEMU only, forced into the real pin, macro and SoundWire drivers: their registers are kept by fake-adsp, which complains about every access without clocks. */
#include <linux/io.h>
#include <linux/regmap.h>
struct device;
u32 guard_read(const volatile void __iomem *a);
void guard_write(u32 v, volatile void __iomem *a);
struct regmap *guard_regmap(struct device *dev, void __iomem *base, const struct regmap_config *c);
#undef readl
#undef writel
#undef ioread32
#undef iowrite32
#undef devm_regmap_init_mmio
#define readl(a) guard_read(a)
#define writel(v, a) guard_write(v, a)
#define ioread32(a) guard_read(a)
#define iowrite32(v, a) guard_write(v, a)
#define devm_regmap_init_mmio(dev, base, c) guard_regmap(dev, base, c)
