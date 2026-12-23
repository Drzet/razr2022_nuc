// SPDX-License-Identifier: GPL-2.0-only
/* Test only: tell the running cover panel which of its lines to write to. */
#include <linux/backlight.h>
#include <linux/module.h>
#include <drm/drm_mipi_dsi.h>

static ushort first, last;
module_param(first, ushort, 0444);
module_param(last, ushort, 0444);

static int __init cover_window_init(void)
{
	/* The panel driver's backlight carries its DSI device. */
	struct backlight_device *bl = backlight_device_get_by_name("oneli-cover");
	const u8 cmd[] = { 0x2b, first >> 8, first & 0xff, last >> 8, last & 0xff };
	ssize_t ret;

	if (!bl)
		return -ENODEV;
	ret = mipi_dsi_dcs_write_buffer(bl_get_data(bl), cmd, sizeof(cmd));
	put_device(&bl->dev);
	pr_info("cover-window: lines %u to %u: %zd\n", first, last, ret);
	return ret < 0 ? ret : 0;
}

static void __exit cover_window_exit(void) { }
module_init(cover_window_init);
module_exit(cover_window_exit);
MODULE_DESCRIPTION("Cover panel window test");
MODULE_LICENSE("GPL");
