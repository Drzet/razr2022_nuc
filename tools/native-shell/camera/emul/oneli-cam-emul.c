// SPDX-License-Identifier: GPL-2.0-only
/*
 * Test only: emulates oneli's camera hardware for QEMU so that the real
 * sensor, lens and power chip drivers can be exercised without a phone.
 *
 * One device provides the I2C bus with register models of the WL2864C,
 * Hi1336, OV32C4C, OV50A and lenses, the reset GPIOs and the MCLKs. Sensors answer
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
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/pm_runtime.h>
#include <linux/reboot.h>
#include <media/v4l2-async.h>
#include <media/v4l2-ctrls.h>
#include <media/v4l2-device.h>
#include <media/v4l2-fwnode.h>
#include "../platform/qcom/camss/camss.h"

static bool lens_nack;
core_param(lens_nack, lens_nack, bool, 0444);
static bool main_nack;
core_param(main_nack, main_nack, bool, 0444);
static int bus_b = -1;
static bool dump;
core_param(emul_dump, dump, bool, 0444);

static struct {
	u8 ldo[16];
	u8 hi[0x10000], ov[0x10000], om[0x10000], lens[16], ak[16];
	bool mclk[3], reset[3];		/* 0: Hi1336, 1: OV32C4C, 2: OV50A; reset = held */
	unsigned int hi_writes, ov_writes, lens_writes, dead, sys_writes, om_writes, ois;
	bool trace;
	int fails;
} e;

#define TR(fmt, ...) do { if (e.trace) pr_info("T:   " fmt "\n", ##__VA_ARGS__); } while (0)
#define CHECK(c, fmt, ...) do { bool _ok = (c); if (!_ok) e.fails++; \
	pr_info("T: %s " fmt "\n", _ok ? "ok  " : "FAIL", ##__VA_ARGS__); } while (0)

static bool alive(int s)
{
	/* LDO1, 3, 7 for the Hi1336; LDO2 and 7 for the OV32C4C (AVDD is a fixed one) */
	/* OV50A: LDO7 only, its other two rails are fixed ones */
	u8 need = s == 2 ? 0x40 : s ? 0x42 : 0x45;

	return (e.ldo[14] & need) == need && e.mclk[s] && !e.reset[s];
}

static int xfer(struct i2c_adapter *a, struct i2c_msg *m, int n)
{
	static u16 ptr;
	bool b = i2c_adapter_id(a) == bus_b;	/* CCI0 master 1 */
	u8 *mem;
	int i, j;

	for (i = 0; i < n; i++) {
		int aw = 2;

		switch (m[i].addr | b << 8) {
		/* The stabiliser must never be touched */
		case 0x172: e.ois++; return -ENXIO;
		case 0x110: mem = e.om; if (main_nack) return -ENXIO; if (!alive(2)) { e.dead++; return -ENXIO; } break;
		case 0x10c: mem = e.ak; aw = 1; if (lens_nack || (e.ldo[14] & 0x60) != 0x60) return -ENXIO; break;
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
		if (m[i].len > aw && mem == e.om)
			e.om_writes++;
		if (m[i].len > aw && m[i].addr == 0x20)
			e.hi_writes++;
		if (m[i].len > aw && mem == e.ov)
			e.ov_writes++;
	}
	return n;
}

static u32 func(struct i2c_adapter *a) { return I2C_FUNC_I2C; }
static const struct i2c_algorithm algo = { .xfer = xfer, .functionality = func };
static struct i2c_adapter adap = { .owner = THIS_MODULE, .algo = &algo, .name = "oneli-emul" };
static struct i2c_adapter adapb = { .owner = THIS_MODULE, .algo = &algo, .name = "oneli-emul-b", .nr = 9 };

static int gset(struct gpio_chip *c, unsigned int o, int v)
{
	if (e.reset[o] != !v)
		TR("reset %u %s", o, v ? "released" : "held");
	e.reset[o] = !v;
	/* registers are lost while in reset */
	if (!v && !o) { memset(e.hi, 0, sizeof(e.hi)); e.hi[0x716] = 0x13; e.hi[0x717] = 0x36; }
	if (!v && o == 2) { memset(e.om, 0, sizeof(e.om)); e.om[0x300b] = 0x50; e.om[0x300c] = 0x41; }
	if (!v && o == 1) { memset(e.ov, 0, sizeof(e.ov)); e.ov[0x300b] = 0x32; e.ov[0x300c] = 0x43; }
	return 0;
}
static int gout(struct gpio_chip *c, unsigned int o, int v) { return gset(c, o, v); }
static struct gpio_chip gc = { .label = "emul", .ngpio = 3, .base = -1, .set = gset,
			       .direction_output = gout, .owner = THIS_MODULE };

static int c_on(struct clk_hw *h);
static void c_off(struct clk_hw *h);
static unsigned long c_rate(struct clk_hw *h, unsigned long p) { return 24000000; }
static const struct clk_ops cops = { .prepare = c_on, .unprepare = c_off, .recalc_rate = c_rate };
static struct clk_init_data ci[3] = { { .name = "mclk0", .ops = &cops }, { .name = "mclk1", .ops = &cops }, { .name = "mclk2", .ops = &cops } };
static struct clk_hw chw[3] = { { .init = &ci[0] }, { .init = &ci[1] }, { .init = &ci[2] } };
static int c_on(struct clk_hw *h) { e.mclk[h - chw] = true; TR("MCLK %d on", (int)(h - chw)); return 0; }
static void c_off(struct clk_hw *h) { e.mclk[h - chw] = false; TR("MCLK %d off", (int)(h - chw)); }
static unsigned long any_rate = 400000000;
static unsigned long a_rate(struct clk_hw *h, unsigned long p) { return any_rate; }
static int a_det(struct clk_hw *h, struct clk_rate_request *q) { return 0; }
static int a_set(struct clk_hw *h, unsigned long r, unsigned long p) { any_rate = r; return 0; }
static const struct clk_ops aops = { .recalc_rate = a_rate, .determine_rate = a_det, .set_rate = a_set };
static struct clk_init_data ai = { .name = "any", .ops = &aops };
static struct clk_hw ahw = { .init = &ai };
static struct clk_hw_onecell_data *cd;

static struct v4l2_device vdev;
static struct v4l2_async_notifier nf;
static struct v4l2_subdev *found[8];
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

static void test_mode(struct v4l2_subdev *sd, int s, u32 w, u32 h, u32 rate_khz, u32 mfps)
{
	struct v4l2_subdev_format f;
	bool hi = !s;
	u8 *m = hi ? e.hi : s == 2 ? e.om : e.ov;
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
	CHECK(setfmt(sd, hi ? 1280 : s == 2 ? 6144 - w : 100, hi ? 720 : s == 2 ? 4224 - h : 720, &f) == ((hi && w != 1920) || s == 2 ? -EBUSY : 0), "mode change while streaming refused");
	ret = setctl(sd, V4L2_CID_VBLANK, ctl(sd, V4L2_CID_VBLANK) + 100);
	CHECK(!ret && (hi ? R16(m, 0x020e) : R16(m, 0x380e)) == vts + 100, "longer frame applied live");
	ret = setctl(sd, V4L2_CID_EXPOSURE, 1234);
	CHECK(!ret && (hi ? R16(m, 0x020a) : R16(m, 0x3501)) == 1234, "exposure applied live");
	if (s == 2)
		CHECK(!setctl(sd, V4L2_CID_TEST_PATTERN, 1) && R16(m, 0x50c1) == 0x01ff && R16(m, 0x53c1) == 0x01ff &&
		      !setctl(sd, V4L2_CID_TEST_PATTERN, 0) && !R16(m, 0x50c1), "test pattern on and off");
	ret = setctl(sd, V4L2_CID_ANALOGUE_GAIN, hi ? 48 : 1024);
	CHECK(!ret && (hi ? m[0x0213] : R16(m, 0x3508)) == (hi ? 48 : 1024), "gain applied live");
	ret = v4l2_subdev_call(sd, video, s_stream, 0);
	on = hi ? R16(m, 0x0b00) : m[0x0100];
	CHECK(!ret && !on, "stream off");
	e.trace = true;
	msleep(1500);
	e.trace = false;
	CHECK(!alive(s) && !e.mclk[s] && e.reset[s] && (e.ldo[14] & (hi ? 0x05 : s == 2 ? 0x40 : 0x02)) == 0, "powered down, LDO enable %02x", e.ldo[14]);
}

/*
 * A: the desktop's media service, keeps the lens open all the time. B: a program
 * that focuses. Power only while a position is set.
 */
static void test_lens(struct v4l2_subdev *l, bool ak)
{
	static struct video_device vd;
	static struct v4l2_subdev_fh a, b;
	const char *n = ak ? "main lens" : "ultrawide lens";
	u8 rail = ak ? 0x60 : 0x48;
	int pos = ak ? 2000 : 500, ret;
#define POS (ak ? R16(e.ak, 0) >> 4 : R16(e.lens, 3))
#define OPEN(f) do { (f).vfh.vdev = &vd; list_add(&(f).vfh.list, &vd.fh_list); \
		if (l->internal_ops->open) l->internal_ops->open(l, &(f)); } while (0)
#define CLOSE(f) do { l->internal_ops->close(l, &(f)); list_del_init(&(f).vfh.list); } while (0)

	INIT_LIST_HEAD(&vd.fh_list);
	spin_lock_init(&vd.fh_lock);
	OPEN(a);
	msleep(300);
	CHECK(!e.ldo[14], "%s: open alone does not power it (%02x)", n, e.ldo[14]);
	OPEN(b);
	ret = setctl(l, V4L2_CID_FOCUS_ABSOLUTE, pos);
	if (lens_nack) {
		CLOSE(b);
		CLOSE(a);
		msleep(1500);
		CHECK((ak ? ret : 1) && !e.ldo[14], "silent %s: ret %d, supplies off (%02x)", n, ret, e.ldo[14]);
		return;
	}
	CHECK(!ret && POS == pos && (e.ldo[14] & rail) == rail, "%s moved to %u, powered (%02x)", n, POS, e.ldo[14]);
	msleep(1500);
	CHECK(POS == pos && (e.ldo[14] & rail) == rail, "%s stays there", n);
	CLOSE(b);
	msleep(1500);
	CHECK(POS == pos && (e.ldo[14] & rail) == rail, "%s: one of two closed, still there", n);
	ret = setctl(l, V4L2_CID_FOCUS_ABSOLUTE, 0);
	msleep(1500);
	CHECK(!ret && !POS && !e.ldo[14], "%s: position 0 parks and powers off (%02x)", n, e.ldo[14]);
	ret = setctl(l, V4L2_CID_FOCUS_ABSOLUTE, pos);
	CHECK(!ret && POS == pos, "%s: moved again", n);
	CLOSE(a);
	msleep(1500);
	CHECK(!POS && !e.ldo[14] && !ctl(l, V4L2_CID_FOCUS_ABSOLUTE), "%s: last close parks and powers off (%02x)", n, e.ldo[14]);
	if (ak)
		CHECK(e.ak[2] == 0x20, "%s asleep", n);
}

static int run(void *d)
{
	int nlens = !!of_find_compatible_node(NULL, NULL, "dongwoon,dw9800k") +
		    !!of_find_compatible_node(NULL, NULL, "asahi-kasei,ak7377");
	struct v4l2_subdev_format f;
	struct v4l2_subdev *l;
	int i;

	msleep(1500);
	CHECK(nfound >= 1, "%d sensors bound", nfound);
	CHECK(e.dead == 0, "no access to an unpowered sensor during probe");
	/* Sensor and lens suspend one second after their last use */
	for (i = 0; e.ldo[14] && i < 50; i++)
		msleep(100);
	CHECK(e.ldo[14] == 0, "all LDOs off %d ms after probe (%02x)", 1500 + i * 100, e.ldo[14]);
	CHECK(!e.ois, "stabiliser never addressed (%u)", e.ois);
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
			test_mode(sd, 0, 2104, 1560, 357000, 30010);
			test_mode(sd, 0, 1920, 1080, 357000, 30010);
			CHECK(!setfmt(sd, 1920, 1080, &f) && !setctl(sd, V4L2_CID_VBLANK, 585), "1080p at 60 fps accepted");
			test_mode(sd, 0, 4208, 3120, 714000, 30010);
			/* flips change the Bayer order */
			setctl(sd, V4L2_CID_HFLIP, 1);
			setfmt(sd, 2104, 1560, &f);
			CHECK(f.format.code == MEDIA_BUS_FMT_SBGGR10_1X10, "mirrored code %04x", f.format.code);
			setctl(sd, V4L2_CID_HFLIP, 0);
			setctl(sd, V4L2_CID_VFLIP, 1);
			setfmt(sd, 2104, 1560, &f);
			CHECK(f.format.code == MEDIA_BUS_FMT_SRGGB10_1X10, "flipped code %04x", f.format.code);
		} else if (!strncmp(sd->name, "ov50a", 5)) {
			test_mode(sd, 2, 2048, 1152, 959595, 30006);
			test_mode(sd, 2, 4096, 3072, 959595, 30020);
			CHECK(!setfmt(sd, 2048, 1152, &f) && !setctl(sd, V4L2_CID_VBLANK, 928), "2048x1152 at 60 fps accepted");
			CHECK(f.format.code == MEDIA_BUS_FMT_SBGGR10_1X10, "code %04x", f.format.code);
			/* libcamera changes the mode as soon as it starts */
			CHECK(!v4l2_subdev_call(sd, video, s_stream, 1) && !v4l2_subdev_call(sd, video, s_stream, 0) && alive(2) &&
			      !setfmt(sd, 4096, 3072, &f) && !setfmt(sd, 2048, 1152, &f), "mode changes while still powered after a stream");
			msleep(1500);
		} else {
			test_mode(sd, 1, 3264, 2448, 400000, 30004);
			CHECK(e.sys_writes == 2, "system address written (%u)", e.sys_writes);
		}
	}
	/* Lenses belong to their sensor's notifier, so they are not in found[] */
	i = 0;
	list_for_each_entry(l, &vdev.subdevs, list)
		if (l->entity.function == MEDIA_ENT_F_LENS) {
			test_lens(l, !strncmp(l->name, "ak7375", 6));
			i++;
		}
	CHECK(i == nlens, "%d lenses tested, %d in the device tree", i, nlens);
	pr_info("T: lens writes %u, Hi1336 writes %u, OV32C4C writes %u, OV50A writes %u\n", e.lens_writes, e.hi_writes, e.ov_writes, e.om_writes);
	CHECK(!e.ois, "stabiliser never addressed (%u)", e.ois);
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
static int camss_run(void *d);

static int probe(struct platform_device *p)
{
	struct device *dev = &p->dev;
	struct fwnode_handle *ep;
	int i, ret;

	gset(NULL, 0, 0);
	gset(NULL, 1, 0);
	gset(NULL, 2, 0);
	gc.parent = dev;
	ret = devm_gpiochip_add_data(dev, &gc, NULL);
	if (ret)
		return ret;
	cd = devm_kzalloc(dev, struct_size(cd, hws, 4), GFP_KERNEL);
	cd->num = 4;
	for (i = 0; i < 3; i++) {
		ret = devm_clk_hw_register(dev, &chw[i]);
		if (ret)
			return ret;
		cd->hws[i] = &chw[i];
	}
	ret = devm_clk_hw_register(dev, &ahw);
	if (ret)
		return ret;
	cd->hws[3] = &ahw;
	ret = devm_of_clk_add_hw_provider(dev, of_clk_hw_onecell_get, cd);
	if (ret)
		return ret;
	strscpy(mdev.model, "emul");
	mdev.dev = dev;
	media_device_init(&mdev);
	if (of_find_compatible_node(NULL, NULL, "qcom,sm8450-camss")) {
		kthread_run(camss_run, NULL, "emul-camss");
		goto buses;
	}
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
buses:
	adapb.dev.parent = dev;
	adapb.dev.of_node = of_get_child_by_name(dev->of_node, "i2c-bus-b");
	if (adapb.dev.of_node) {
		bus_b = adapb.nr;
		ret = i2c_add_numbered_adapter(&adapb);
		if (ret)
			return ret;
	}
	adap.dev.parent = dev;
	adap.dev.of_node = of_get_child_by_name(dev->of_node, "i2c-bus");
	return i2c_add_adapter(&adap);
}

/*
 * With the real CAMSS driver on plain memory instead of registers: which
 * sensors reach the graph, and what the start of the main camera's link writes.
 */
static const struct { u16 reg, val; } cphy_1924[] = {	/* Motorola cam_csiphy_2_1_3_hwreg.h, 4560 step */
	{ 0x0270, 0x00 }, { 0x0274, 0x03 }, { 0x0278, 0x2E }, { 0x0288, 0x20 }, { 0x028C, 0x30 },
	{ 0x026C, 0x3D }, { 0x0290, 0x02 }, { 0x0214, 0x00 }, { 0x108C, 0x00 }, { 0x0670, 0x00 },
	{ 0x0674, 0x03 }, { 0x0678, 0x2E }, { 0x0688, 0x20 }, { 0x068C, 0x30 }, { 0x066C, 0x3D },
	{ 0x0690, 0x02 }, { 0x0614, 0x00 }, { 0x108C, 0x00 }, { 0x0A70, 0x00 }, { 0x0A74, 0x03 },
	{ 0x0A78, 0x2E }, { 0x0A88, 0x20 }, { 0x0A8C, 0x30 }, { 0x0A6C, 0x3D }, { 0x0A90, 0x02 },
	{ 0x0A14, 0x00 }, { 0x108C, 0x00 },
};
static char *expect = "";
core_param(emul_expect, expect, charp, 0444);

static struct v4l2_subdev *linked(struct camss *c, int phy)
{
	struct media_pad *p = media_pad_remote_pad_first(&c->csiphy[phy].pads[MSM_CSIPHY_PAD_SINK]);

	return p ? media_entity_to_v4l2_subdev(p->entity) : NULL;
}

static int camss_run(void *d)
{
	struct device_node *np = of_find_compatible_node(NULL, NULL, "qcom,sm8450-camss");
	struct platform_device *p = of_find_device_by_node(np);
	struct camss *c;
	char got[64] = "";
	int i, bad = 0;

	ssleep(6);
	c = p ? platform_get_drvdata(p) : NULL;
	if (!c || !c->res) {
		pr_info("T: FAIL CAMSS did not probe\n");
		e.fails++;
		goto out;
	}
	for (i = 0; i < c->res->csiphy_num; i++) {
		struct v4l2_subdev *sd = linked(c, i);

		if (sd)
			snprintf(got + strlen(got), sizeof(got) - strlen(got), "%s%d:%.*s", *got ? "," : "", i,
				 (int)strcspn(sd->name, " "), sd->name);
	}
	/* The cameras count only if user space can see them */
	if (!c->csiphy[0].subdev.devnode)
		strscpy(got, "none");
	CHECK(!strcmp(got, expect), "sensors in the graph: %s (expected %s)", got, expect);
	if (strstr(got, "1:ov50a")) {
		struct csiphy_device *phy = &c->csiphy[1];
		int ret = v4l2_subdev_call(&phy->subdev, core, s_power, 1);

		CHECK(!ret && phy->cfg.csi2->cphy && phy->cfg.csi2->lane_cfg.num_data == 3, "main camera link: C-PHY, %d trios, timer %u",
		      phy->cfg.csi2->lane_cfg.num_data, phy->timer_clk_rate);
		ret = v4l2_subdev_call(&phy->subdev, video, s_stream, 1);
		for (i = 0; i < ARRAY_SIZE(cphy_1924); i++)
			if (readl(phy->base + cphy_1924[i].reg) != cphy_1924[i].val) {
				pr_info("T:   %04x is %02x, published %02x\n", cphy_1924[i].reg,
					readl(phy->base + cphy_1924[i].reg), cphy_1924[i].val);
				bad++;
			}
		CHECK(!ret && !bad, "link registers as published for its rate (%zu)", ARRAY_SIZE(cphy_1924));
		v4l2_subdev_call(&phy->subdev, video, s_stream, 0);
		v4l2_subdev_call(&phy->subdev, core, s_power, 0);
	}
	CHECK(!e.ois, "stabiliser never addressed (%u)", e.ois);
out:
	pr_info("T: RESULT %s (%d failures)\n", e.fails ? "FAILED" : "PASSED", e.fails);
	kernel_power_off();
	return 0;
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
