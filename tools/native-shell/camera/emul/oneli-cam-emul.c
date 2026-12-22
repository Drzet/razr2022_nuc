// SPDX-License-Identifier: GPL-2.0-only
/*
 * Test only: emulates oneli's camera hardware for QEMU so that the real
 * sensor, lens and power chip drivers can be exercised without a phone.
 *
 * One device provides the I2C bus with register models of the WL2864C,
 * Hi1336, OV32C4C and lens, the reset GPIOs and the MCLKs. Sensors answer
 * only when their supplies and clock are on and reset is released. A media
 * notifier stands in for CAMSS, then runs the checks and logs "T:" lines.
 */
#include <linux/clk-provider.h>
#include <linux/delay.h>
#include <linux/gpio/driver.h>
#include <linux/i2c.h>
#include <linux/kthread.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/pm_runtime.h>
#include <linux/reboot.h>
#include <media/v4l2-async.h>
#include <media/v4l2-ctrls.h>
#include <media/v4l2-device.h>
#include <media/v4l2-fwnode.h>

static bool lens_nack;
core_param(lens_nack, lens_nack, bool, 0444);
static bool dump;
core_param(emul_dump, dump, bool, 0444);

static struct {
	u8 ldo[16];
	u8 hi[0x10000], ov[0x10000], lens[16];
	bool mclk[2], reset[2];		/* 0: Hi1336, 1: OV32C4C; reset = held */
	unsigned int hi_writes, ov_writes, lens_writes, dead, sys_writes;
	bool trace;
	int fails;
} e;

#define TR(fmt, ...) do { if (e.trace) pr_info("T:   " fmt "\n", ##__VA_ARGS__); } while (0)
#define CHECK(c, fmt, ...) do { bool _ok = (c); if (!_ok) e.fails++; \
	pr_info("T: %s " fmt "\n", _ok ? "ok  " : "FAIL", ##__VA_ARGS__); } while (0)

static bool alive(int s)
{
	/* LDO1, 3, 7 for the Hi1336; LDO2 and 7 for the OV32C4C (AVDD is a fixed one) */
	u8 need = s ? 0x42 : 0x45;

	return (e.ldo[14] & need) == need && e.mclk[s] && !e.reset[s];
}

static int xfer(struct i2c_adapter *a, struct i2c_msg *m, int n)
{
	static u16 ptr;
	u8 *mem;
	int i, j;

	for (i = 0; i < n; i++) {
		int aw = 2;

		switch (m[i].addr) {
		case 0x29: mem = e.ldo; aw = 1; break;
		case 0x0c: mem = e.lens; aw = 1;
			if (lens_nack || (e.ldo[14] & 0x48) != 0x48)
				return -ENXIO;
			e.lens_writes++;
			break;
		case 0x20: mem = e.hi; if (!alive(0)) { e.dead++; return -ENXIO; } break;
		case 0x10: mem = e.ov; if (!alive(1)) { e.dead++; return -ENXIO; } break;
		case 0x18: if (!alive(1)) return -ENXIO; e.sys_writes++; continue;
		default: return -ENXIO;
		}
		if (m[i].flags & I2C_M_RD) {
			for (j = 0; j < m[i].len; j++)
				m[i].buf[j] = mem[ptr + j];
			continue;
		}
		ptr = aw == 2 ? m[i].buf[0] << 8 | m[i].buf[1] : m[i].buf[0];
		for (j = aw; j < m[i].len; j++) {
			if (m[i].addr == 0x29 && ptr + j - aw == 14 && mem[14] != m[i].buf[j])
				TR("LDO enable %02x -> %02x", mem[14], m[i].buf[j]);
			mem[ptr + j - aw] = m[i].buf[j];
		}
		if (m[i].len > aw && m[i].addr == 0x20)
			e.hi_writes++;
		if (m[i].len > aw && m[i].addr == 0x10)
			e.ov_writes++;
	}
	return n;
}

static u32 func(struct i2c_adapter *a) { return I2C_FUNC_I2C; }
static const struct i2c_algorithm algo = { .xfer = xfer, .functionality = func };
static struct i2c_adapter adap = { .owner = THIS_MODULE, .algo = &algo, .name = "oneli-emul" };

static int gset(struct gpio_chip *c, unsigned int o, int v)
{
	if (e.reset[o] != !v)
		TR("reset %u %s", o, v ? "released" : "held");
	e.reset[o] = !v;
	/* registers are lost while in reset */
	if (!v && !o) { memset(e.hi, 0, sizeof(e.hi)); e.hi[0x716] = 0x13; e.hi[0x717] = 0x36; }
	if (!v && o) { memset(e.ov, 0, sizeof(e.ov)); e.ov[0x300b] = 0x32; e.ov[0x300c] = 0x43; }
	return 0;
}
static int gout(struct gpio_chip *c, unsigned int o, int v) { return gset(c, o, v); }
static struct gpio_chip gc = { .label = "emul", .ngpio = 2, .base = -1, .set = gset,
			       .direction_output = gout, .owner = THIS_MODULE };

static int c_on(struct clk_hw *h);
static void c_off(struct clk_hw *h);
static unsigned long c_rate(struct clk_hw *h, unsigned long p) { return 24000000; }
static const struct clk_ops cops = { .prepare = c_on, .unprepare = c_off, .recalc_rate = c_rate };
static struct clk_init_data ci[2] = { { .name = "mclk0", .ops = &cops }, { .name = "mclk1", .ops = &cops } };
static struct clk_hw chw[2] = { { .init = &ci[0] }, { .init = &ci[1] } };
static int c_on(struct clk_hw *h) { e.mclk[h - chw] = true; TR("MCLK %d on", (int)(h - chw)); return 0; }
static void c_off(struct clk_hw *h) { e.mclk[h - chw] = false; TR("MCLK %d off", (int)(h - chw)); }
static struct clk_hw_onecell_data *cd;

static struct v4l2_device vdev;
static struct v4l2_async_notifier nf;
static struct v4l2_subdev *found[4];
static int nfound;

static s64 ctl(struct v4l2_subdev *sd, u32 id)
{
	struct v4l2_ctrl *c = v4l2_ctrl_find(sd->ctrl_handler, id);

	if (!c)
		return -1;
	return c->type == V4L2_CTRL_TYPE_INTEGER64 ? v4l2_ctrl_g_ctrl_int64(c) : v4l2_ctrl_g_ctrl(c);
}
static int setctl(struct v4l2_subdev *sd, u32 id, s32 v)
{
	struct v4l2_ctrl *c = v4l2_ctrl_find(sd->ctrl_handler, id);

	return c ? v4l2_ctrl_s_ctrl(c, v) : -ENOENT;
}
static int setfmt(struct v4l2_subdev *sd, u32 w, u32 h, struct v4l2_subdev_format *f)
{
	struct v4l2_subdev_state *st = v4l2_subdev_lock_and_get_active_state(sd);
	int ret;

	*f = (struct v4l2_subdev_format){ .which = V4L2_SUBDEV_FORMAT_ACTIVE,
					  .format = { .width = w, .height = h } };
	ret = v4l2_subdev_call(sd, pad, set_fmt, st, f);
	v4l2_subdev_unlock_state(st);
	return ret;
}
#define R16(m, a) ((m)[a] << 8 | (m)[(a) + 1])

static void test_mode(struct v4l2_subdev *sd, bool hi, u32 w, u32 h, u32 rate_khz, u32 mfps)
{
	struct v4l2_subdev_format f;
	u8 *m = hi ? e.hi : e.ov;
	s64 rate, frame;
	u32 fps, vts, on;
	int ret, i;

	ret = setfmt(sd, w, h, &f);
	CHECK(!ret && f.format.width == w && f.format.height == h, "%s set %ux%u code %04x",
	      sd->name, w, h, f.format.code);
	rate = ctl(sd, V4L2_CID_PIXEL_RATE);
	vts = h + ctl(sd, V4L2_CID_VBLANK);
	frame = (w + ctl(sd, V4L2_CID_HBLANK)) * (s64)vts;
	fps = div64_s64(rate * 1000, frame);
	CHECK(abs((int)fps - (int)mfps) < 60, "pixel rate %lld, %u.%03u fps", rate, fps / 1000, fps % 1000);
	CHECK(v4l2_get_link_freq(&sd->entity.pads[0], 0, 0) == rate_khz * 1000LL, "link frequency %lld",
	      v4l2_get_link_freq(&sd->entity.pads[0], 0, 0));

	e.trace = true;
	ret = v4l2_subdev_call(sd, video, s_stream, 1);
	e.trace = false;
	on = hi ? R16(m, 0x0b00) == 0x0100 : m[0x0100] == 1;
	CHECK(!ret && on, "stream on, ret %d", ret);
	CHECK(hi ? R16(m, 0x0b12) == w && R16(m, 0x0b14) == h : R16(m, 0x3808) == w && R16(m, 0x380a) == h,
	      "sensor output size registers match");
	CHECK((hi ? R16(m, 0x020e) : R16(m, 0x380e)) == vts, "frame length register %u", vts);
	if (dump) {
		for (i = 0; i < 0x10000; i += 2)
			if (hi && R16(m, i))
				pr_info("D: %u %04x %04x\n", w, i, R16(m, i));
	}
	CHECK(setfmt(sd, hi ? 1280 : 100, 720, &f) == (hi && w != 1920 ? -EBUSY : 0), "mode change while streaming refused");
	ret = setctl(sd, V4L2_CID_VBLANK, ctl(sd, V4L2_CID_VBLANK) + 100);
	CHECK(!ret && (hi ? R16(m, 0x020e) : R16(m, 0x380e)) == vts + 100, "longer frame applied live");
	ret = setctl(sd, V4L2_CID_EXPOSURE, 1234);
	CHECK(!ret && (hi ? R16(m, 0x020a) : R16(m, 0x3501)) == 1234, "exposure applied live");
	ret = setctl(sd, V4L2_CID_ANALOGUE_GAIN, hi ? 48 : 1024);
	CHECK(!ret && (hi ? m[0x0213] : R16(m, 0x3508)) == (hi ? 48 : 1024), "gain applied live");
	ret = v4l2_subdev_call(sd, video, s_stream, 0);
	on = hi ? R16(m, 0x0b00) : m[0x0100];
	CHECK(!ret && !on, "stream off");
	e.trace = true;
	msleep(1500);
	e.trace = false;
	CHECK(!alive(!hi) && !e.mclk[!hi] && (e.ldo[14] & (hi ? 0x05 : 0x02)) == 0, "powered down, LDO enable %02x", e.ldo[14]);
}

static int run(void *d)
{
	struct v4l2_subdev_format f;
	int i;

	msleep(1500);
	CHECK(nfound >= 1, "%d sensors bound", nfound);
	CHECK(e.dead == 0, "no access to an unpowered sensor during probe");
	/* Sensor and lens suspend one second after their last use */
	for (i = 0; e.ldo[14] && i < 50; i++)
		msleep(100);
	CHECK(e.ldo[14] == 0, "all LDOs off %d ms after probe (%02x)", 1500 + i * 100, e.ldo[14]);
	CHECK(e.ldo[3] == 40 && e.ldo[5] == 128 && e.ldo[6] == 128 && e.ldo[9] == 48,
	      "LDO codes %u %u %u %u = 1.1, 2.8, 2.8, 1.8 V", e.ldo[3], e.ldo[5], e.ldo[6], e.ldo[9]);
	for (i = 0; i < nfound; i++) {
		struct v4l2_subdev *sd = found[i];

		if (sd->entity.function != MEDIA_ENT_F_CAM_SENSOR)
			continue;
		if (!strncmp(sd->name, "hi1336", 6)) {
			struct media_link *l;
			bool lens = false;

			list_for_each_entry(l, &sd->entity.links, list)
				if ((l->flags & MEDIA_LNK_FL_LINK_TYPE) == MEDIA_LNK_FL_ANCILLARY_LINK)
					lens = true;
			CHECK(lens, "lens linked to the sensor");
			test_mode(sd, true, 2104, 1560, 357000, 30010);
			test_mode(sd, true, 1920, 1080, 357000, 30010);
			CHECK(!setfmt(sd, 1920, 1080, &f) && !setctl(sd, V4L2_CID_VBLANK, 585), "1080p at 60 fps accepted");
			test_mode(sd, true, 4208, 3120, 714000, 30010);
			/* flips change the Bayer order */
			setctl(sd, V4L2_CID_HFLIP, 1);
			setfmt(sd, 2104, 1560, &f);
			CHECK(f.format.code == MEDIA_BUS_FMT_SBGGR10_1X10, "mirrored code %04x", f.format.code);
			setctl(sd, V4L2_CID_HFLIP, 0);
			setctl(sd, V4L2_CID_VFLIP, 1);
			setfmt(sd, 2104, 1560, &f);
			CHECK(f.format.code == MEDIA_BUS_FMT_SRGGB10_1X10, "flipped code %04x", f.format.code);
		} else {
			test_mode(sd, false, 3264, 2448, 400000, 30004);
			CHECK(e.sys_writes == 2, "system address written (%u)", e.sys_writes);
		}
	}
	pr_info("T: lens writes %u, Hi1336 writes %u, OV32C4C writes %u\n", e.lens_writes, e.hi_writes, e.ov_writes);
	pr_info("T: RESULT %s (%d failures)\n", e.fails ? "FAILED" : "PASSED", e.fails);
	kernel_power_off();
	return 0;
}

static int bound(struct v4l2_async_notifier *n, struct v4l2_subdev *sd, struct v4l2_async_connection *a)
{
	pr_info("T: bound %s\n", sd->name);
	found[nfound++] = sd;
	return 0;
}
static int complete_(struct v4l2_async_notifier *n)
{
	pr_info("T: notifier complete\n");
	if (v4l2_device_register_subdev_nodes(&vdev))
		pr_info("T: FAIL subdev nodes\n");
	kthread_run(run, NULL, "emul-test");
	return 0;
}
static const struct v4l2_async_notifier_operations nops = { .bound = bound, .complete = complete_ };
static struct media_device mdev;

static int probe(struct platform_device *p)
{
	struct device *dev = &p->dev;
	struct fwnode_handle *ep;
	int i, ret;

	gset(NULL, 0, 0);
	gset(NULL, 1, 0);
	gc.parent = dev;
	ret = devm_gpiochip_add_data(dev, &gc, NULL);
	if (ret)
		return ret;
	cd = devm_kzalloc(dev, struct_size(cd, hws, 2), GFP_KERNEL);
	cd->num = 2;
	for (i = 0; i < 2; i++) {
		ret = devm_clk_hw_register(dev, &chw[i]);
		if (ret)
			return ret;
		cd->hws[i] = &chw[i];
	}
	ret = devm_of_clk_add_hw_provider(dev, of_clk_hw_onecell_get, cd);
	if (ret)
		return ret;
	strscpy(mdev.model, "emul");
	mdev.dev = dev;
	media_device_init(&mdev);
	vdev.mdev = &mdev;
	ret = v4l2_device_register(dev, &vdev);
	if (ret)
		return ret;
	v4l2_async_nf_init(&nf, &vdev);
	nf.ops = &nops;
	fwnode_graph_for_each_endpoint(dev_fwnode(dev), ep) {
		struct v4l2_async_connection *c =
			v4l2_async_nf_add_fwnode_remote(&nf, ep, struct v4l2_async_connection);
		if (IS_ERR(c))
			return PTR_ERR(c);
	}
	ret = v4l2_async_nf_register(&nf);
	if (ret)
		return ret;
	adap.dev.parent = dev;
	adap.dev.of_node = of_get_child_by_name(dev->of_node, "i2c-bus");
	return i2c_add_adapter(&adap);
}

/* A sensor that never binds leaves the notifier waiting: report that too */
static int watchdog(void *d)
{
	ssleep(60);
	pr_info("T: RESULT TIMEOUT, %d bound, %u dead accesses\n", nfound, e.dead);
	kernel_power_off();
	return 0;
}

static const struct of_device_id ids[] = { { .compatible = "oneli,cam-emul" }, { } };
static struct platform_driver drv = { .probe = probe, .driver = { .name = "oneli-cam-emul", .of_match_table = ids } };
static int __init emul_init(void)
{
	kthread_run(watchdog, NULL, "emul-dog");
	return platform_driver_register(&drv);
}
late_initcall(emul_init);
