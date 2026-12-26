// SPDX-License-Identifier: GPL-2.0-only
/*
 * Other compression ranges for the inner screen of the running phone, without a new kernel. The display driver
 * hands the encoder its parameters again for every picture, out of the panel driver's memory. This module
 * writes the ranges there, nothing else. It touches no register and sends nothing to the panel.
 *   /sys/module/oneli_dsc_try/parameters/table    number from the file "tables". Reads back what is there now
 * The panel driver sets its own ranges at every start of the screen. Unloading puts back what was there.
 */
#include <linux/device.h>
#include <linux/module.h>
#include <drm/display/drm_dsc.h>
#include <drm/drm_mipi_dsi.h>

struct ranges { int no; s8 r[DSC_NUM_BUF_RANGES][3]; };
static const struct ranges tables[] = {
	{ 0, {
		{ 0, 4, 2 }, { 4, 8, 0 }, { 5, 9, 0 }, { 5, 10, -2 }, { 7, 11, -4 },
		{ 7, 11, -6 }, { 7, 11, -8 }, { 7, 12, -8 }, { 7, 13, -8 }, { 7, 14, -10 },
		{ 9, 15, -10 }, { 9, 16, -12 }, { 9, 17, -12 }, { 11, 17, -12 }, { 17, 19, -12 },
	} },
	{ 1, {
		{ 0, 8, 2 }, { 4, 8, 0 }, { 5, 9, 0 }, { 5, 10, -2 }, { 7, 11, -4 },
		{ 7, 11, -6 }, { 7, 11, -8 }, { 7, 12, -8 }, { 7, 13, -8 }, { 8, 14, -10 },
		{ 9, 14, -10 }, { 9, 15, -10 }, { 9, 15, -12 }, { 12, 16, -12 }, { 16, 17, -12 },
	} },
	{ 3, {
		{ 0, 8, 2 }, { 4, 8, 0 }, { 5, 9, 0 }, { 5, 10, -2 }, { 7, 11, -4 },
		{ 7, 11, -6 }, { 7, 11, -8 }, { 7, 12, -8 }, { 7, 13, -8 }, { 7, 14, -10 },
		{ 9, 15, -10 }, { 9, 16, -12 }, { 9, 17, -12 }, { 11, 17, -12 }, { 17, 19, -12 },
	} },
	{ 4, {
		{ 0, 8, 2 }, { 4, 8, 0 }, { 5, 9, 0 }, { 5, 10, -2 }, { 7, 11, -4 },
		{ 7, 11, -6 }, { 7, 11, -8 }, { 7, 12, -8 }, { 7, 13, -8 }, { 7, 14, -10 },
		{ 9, 14, -10 }, { 9, 15, -12 }, { 9, 15, -12 }, { 13, 16, -12 }, { 16, 17, -12 },
	} },
};
static struct device *panel;
static struct drm_dsc_rc_range_parameters before[DSC_NUM_BUF_RANGES];

/* The ranges in the panel driver's memory, if this is that panel and it is bound. Called with the device locked */
static struct drm_dsc_rc_range_parameters *ranges(void)
{
	struct drm_dsc_config *c;

	if (!panel || !panel->driver || strcmp(panel->driver->name, "panel-oneli-inner"))
		return NULL;
	c = to_mipi_dsi_device(panel)->dsc;
	if (!c || c->slice_width != 1080 || c->slice_height != 12 || c->bits_per_component != 10 ||
	    c->bits_per_pixel != 8 << 4 || c->dsc_version_minor != 1)
		return NULL;
	return c->rc_range_params;
}

static bool same(const struct drm_dsc_rc_range_parameters *p, const struct ranges *t)
{
	for (int i = 0; i < DSC_NUM_BUF_RANGES; i++)
		if (p[i].range_min_qp != t->r[i][0] || p[i].range_max_qp != t->r[i][1] ||
		    p[i].range_bpg_offset != (t->r[i][2] & DSC_RANGE_BPG_OFFSET_MASK))
			return false;
	return true;
}

static int table_set(const char *val, const struct kernel_param *kp)
{
	struct drm_dsc_rc_range_parameters *p;
	const struct ranges *t = NULL;
	int no, ret = kstrtoint(val, 0, &no);

	if (ret)
		return ret;
	for (int i = 0; i < ARRAY_SIZE(tables); i++)
		if (tables[i].no == no)
			t = &tables[i];
	if (!t || !panel)
		return -EINVAL;
	device_lock(panel);
	p = ranges();
	for (int i = 0; p && i < DSC_NUM_BUF_RANGES; i++) {
		p[i].range_min_qp = t->r[i][0];
		p[i].range_max_qp = t->r[i][1];
		p[i].range_bpg_offset = t->r[i][2] & DSC_RANGE_BPG_OFFSET_MASK;
	}
	device_unlock(panel);
	return p ? 0 : -ENODEV;
}

static int table_get(char *buf, const struct kernel_param *kp)
{
	struct drm_dsc_rc_range_parameters *p;
	int no = -1;

	if (!panel)
		return -ENODEV;
	device_lock(panel);
	p = ranges();
	for (int i = 0; p && i < ARRAY_SIZE(tables); i++)
		if (same(p, &tables[i]))
			no = tables[i].no;
	device_unlock(panel);
	return sysfs_emit(buf, "%d\n", no);
}

static const struct kernel_param_ops table_ops = { .set = table_set, .get = table_get };
module_param_cb(table, &table_ops, NULL, 0600);
MODULE_PARM_DESC(table, "compression ranges of the inner screen, from the next picture on");

static int __init try_init(void)
{
	struct drm_dsc_rc_range_parameters *p;

	panel = bus_find_device_by_name(&mipi_dsi_bus_type, NULL, "ae94000.dsi.0");
	if (!panel)
		return -ENODEV;
	device_lock(panel);
	p = ranges();
	if (p)
		memcpy(before, p, sizeof(before));
	device_unlock(panel);
	if (p)
		return 0;
	put_device(panel);
	panel = NULL;
	return -ENODEV;
}

static void __exit try_exit(void)
{
	struct drm_dsc_rc_range_parameters *p;

	device_lock(panel);
	p = ranges();
	if (p)
		memcpy(p, before, sizeof(before));
	device_unlock(panel);
	put_device(panel);
}

module_init(try_init);
module_exit(try_exit);
MODULE_DESCRIPTION("Trial of compression ranges on the inner screen of the Motorola oneli");
MODULE_LICENSE("GPL");
