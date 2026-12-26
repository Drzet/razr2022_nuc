// SPDX-License-Identifier: GPL-2.0-only
/* QEMU only. The real controls of the WSA883x driver without SoundWire, to see if the card's level limit reaches them. */
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/soundwire/sdw_type.h>
#undef module_sdw_driver
#define module_sdw_driver(x) static struct sdw_driver * const unused_driver __maybe_unused = &x
#include "wsa883x.c"

static int fr(void *c, unsigned int reg, unsigned int *v) { *v = ((u8 *)c)[reg & 0xfff]; return 0; }
static int fw(void *c, unsigned int reg, unsigned int v) { ((u8 *)c)[reg & 0xfff] = v; return 0; }
static const struct regmap_config flat = { .reg_bits = 32, .val_bits = 8, .reg_read = fr, .reg_write = fw };
static struct snd_soc_dai_driver fake_dai = { .name = "fake-wsa", .playback = { .stream_name = "SPKR Playback", .rates = SNDRV_PCM_RATE_48000, .formats = SNDRV_PCM_FMTBIT_S16_LE, .channels_min = 1, .channels_max = 2 } };
static int fake_probe(struct platform_device *p)
{
	struct wsa883x_priv *w = devm_kzalloc(&p->dev, sizeof(*w), GFP_KERNEL); u8 *r = devm_kzalloc(&p->dev, 0x1000, GFP_KERNEL);

	if (!w || !r) return -ENOMEM;
	r[WSA883X_DRE_CTL_1 & 0xfff] = 0x3e;	/* a level far above the limit, as it could be left behind */
	w->dev = &p->dev; w->regmap = devm_regmap_init(&p->dev, NULL, r, &flat); mutex_init(&w->sp_lock); dev_set_drvdata(&p->dev, w);
	return PTR_ERR_OR_ZERO(w->regmap) ?: devm_snd_soc_register_component(&p->dev, &wsa883x_component_drv, &fake_dai, 1);
}
static const struct of_device_id ids[] = { { .compatible = "fake,wsa883x" }, {} };
static struct platform_driver drv = { .probe = fake_probe, .driver = { .name = "fake-wsa", .of_match_table = ids } };
module_platform_driver(drv);
