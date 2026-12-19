// SPDX-License-Identifier: GPL-2.0-only
/*
 * onelifb: framebuffer on the bootloader's continuous-splash buffer.
 *
 * ABL leaves the DPU scanning ARGB8888 from RAM at 0xb8000000 (inner panel,
 * 1080x2400, stride 4320; read back from SSPP VIG0). The native tree keeps
 * dispcc/MDSS disabled so nothing tears that down. simplefb/simpledrm cannot
 * use it: the range is mapped kernel RAM (ioremap refused) and the boot
 * adapter rejects a native reservation there, and memremap() allows RAM only
 * as WB. Map the pages write-combined with vmap(), like dma_common_pages_remap.
 *
 * fbcon draws into a small shadow buffer which a worker upscales by `scale`
 * into the splash buffer, so console text is big. Write-only from userspace
 * (write(2) to /dev/fbN); no mmap.
 */
#include <linux/module.h>
#include <linux/fb.h>
#include <linux/io.h>
#include <linux/vmalloc.h>
#include <linux/workqueue.h>
#include <linux/platform_device.h>
#include <linux/mm.h>
#include <linux/slab.h>

static ulong addr = 0xb8000000;
static uint width = 1080, height = 2400, stride = 4320, scale = 3;
module_param(addr, ulong, 0444);
module_param(width, uint, 0444);
module_param(height, uint, 0444);
module_param(stride, uint, 0444);
module_param(scale, uint, 0444);

static struct {
	struct fb_info *info;
	struct platform_device *pdev;
	u32 *real, *shadow, *row;
	uint vw, vh;
	atomic_t dirty;
	struct delayed_work work;
	u32 palette[16];
} o;

static void onelifb_flush(struct work_struct *w)
{
	uint x, y, k;

	if (atomic_xchg(&o.dirty, 0)) {
		for (y = 0; y < o.vh; y++) {
			const u32 *src = o.shadow + y * o.vw;
			for (x = 0; x < o.vw; x++)
				for (k = 0; k < scale; k++)
					o.row[x * scale + k] = src[x];
			for (k = 0; k < scale; k++)
				memcpy((u8 *)o.real + (y * scale + k) * stride, o.row,
				       o.vw * scale * 4);
		}
	}
	schedule_delayed_work(&o.work, msecs_to_jiffies(50));
}

static void mark(void) { atomic_set(&o.dirty, 1); }

static void ofb_fillrect(struct fb_info *i, const struct fb_fillrect *r) { sys_fillrect(i, r); mark(); }
static void ofb_copyarea(struct fb_info *i, const struct fb_copyarea *a) { sys_copyarea(i, a); mark(); }
static void ofb_imageblit(struct fb_info *i, const struct fb_image *im) { sys_imageblit(i, im); mark(); }
static ssize_t ofb_write(struct fb_info *i, const char __user *b, size_t n, loff_t *p)
{
	ssize_t r = fb_sys_write(i, b, n, p);
	mark();
	return r;
}
static int ofb_mmap(struct fb_info *i, struct vm_area_struct *v) { return -ENODEV; }

static int ofb_setcolreg(unsigned regno, unsigned r, unsigned g, unsigned b,
			 unsigned t, struct fb_info *i)
{
	if (regno >= 16)
		return -EINVAL;
	o.palette[regno] = 0xff000000 | ((r >> 8) << 16) | ((g >> 8) << 8) | (b >> 8);
	return 0;
}

static const struct fb_ops ofb_ops = {
	.owner = THIS_MODULE,
	.fb_read = fb_sys_read,
	.fb_write = ofb_write,
	.fb_fillrect = ofb_fillrect,
	.fb_copyarea = ofb_copyarea,
	.fb_imageblit = ofb_imageblit,
	.fb_mmap = ofb_mmap,
	.fb_setcolreg = ofb_setcolreg,
};

static int __init onelifb_init(void)
{
	struct fb_info *info;
	size_t vsize;
	int ret;

	if (!scale || scale > 8 || width % scale || height % scale || stride < width * 4)
		return -EINVAL;
	o.vw = width / scale;
	o.vh = height / scale;
	vsize = (size_t)o.vw * o.vh * 4;

	{
		size_t n = PAGE_ALIGN((size_t)stride * height) >> PAGE_SHIFT, i;
		struct page **pages;

		if (addr & ~PAGE_MASK || !pfn_valid(PHYS_PFN(addr)))
			return -EINVAL;
		pages = kvmalloc_array(n, sizeof(*pages), GFP_KERNEL);
		if (!pages)
			return -ENOMEM;
		for (i = 0; i < n; i++)
			pages[i] = pfn_to_page(PHYS_PFN(addr) + i);
		o.real = vmap(pages, n, VM_MAP, pgprot_writecombine(PAGE_KERNEL));
		kvfree(pages);
		if (!o.real)
			return -ENOMEM;
	}
	o.shadow = vzalloc(vsize);
	o.row = kmalloc(width * 4, GFP_KERNEL);
	o.pdev = platform_device_register_simple("onelifb", -1, NULL, 0);
	if (!o.shadow || !o.row || IS_ERR(o.pdev)) {
		ret = -ENOMEM;
		goto err;
	}
	info = framebuffer_alloc(0, &o.pdev->dev);
	if (!info) {
		ret = -ENOMEM;
		goto err;
	}
	o.info = info;
	strscpy(info->fix.id, "onelifb", sizeof(info->fix.id));
	info->fix.type = FB_TYPE_PACKED_PIXELS;
	info->fix.visual = FB_VISUAL_TRUECOLOR;
	info->fix.line_length = o.vw * 4;
	info->fix.smem_len = vsize;
	info->var.xres = info->var.xres_virtual = o.vw;
	info->var.yres = info->var.yres_virtual = o.vh;
	info->var.bits_per_pixel = 32;
	info->var.red = (struct fb_bitfield){ 16, 8, 0 };
	info->var.green = (struct fb_bitfield){ 8, 8, 0 };
	info->var.blue = (struct fb_bitfield){ 0, 8, 0 };
	info->var.transp = (struct fb_bitfield){ 24, 8, 0 };
	info->var.activate = FB_ACTIVATE_NOW;
	info->var.height = info->var.width = -1;
	info->screen_buffer = (char *)o.shadow;
	info->screen_size = vsize;
	info->pseudo_palette = o.palette;
	info->fbops = &ofb_ops;
	info->flags = FBINFO_VIRTFB;

	INIT_DELAYED_WORK(&o.work, onelifb_flush);
	mark();
	schedule_delayed_work(&o.work, 0);
	ret = register_framebuffer(info);
	if (ret) {
		cancel_delayed_work_sync(&o.work);
		goto err;
	}
	fb_info(info, "%ux%u (x%u) on splash %#lx\n", o.vw, o.vh, scale, addr);
	return 0;
err:
	if (o.info)
		framebuffer_release(o.info);
	if (!IS_ERR_OR_NULL(o.pdev))
		platform_device_unregister(o.pdev);
	kfree(o.row);
	vfree(o.shadow);
	vunmap(o.real);
	return ret;
}

static void __exit onelifb_exit(void)
{
	unregister_framebuffer(o.info);
	cancel_delayed_work_sync(&o.work);
	framebuffer_release(o.info);
	platform_device_unregister(o.pdev);
	kfree(o.row);
	vfree(o.shadow);
	vunmap(o.real);
}

module_init(onelifb_init);
module_exit(onelifb_exit);
MODULE_DESCRIPTION("oneli continuous-splash framebuffer");
MODULE_LICENSE("GPL");
