// SPDX-License-Identifier: GPL-2.0-only
/*
 * QEMU only. Stands in for the ADSP (channel, service lookup, answers to all commands of the audio
 * drivers, playback at real speed) and for the DisplayPort side (codec with a monitor's ELD). It
 * reads the sound through the IOMMU like the ADSP does and reports how loud left and right are.
 */
#include <linux/device.h>
#include <linux/io.h>
#include <linux/iommu.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/slab.h>
#include <linux/soc/qcom/apr.h>
#include <linux/soc/qcom/pdr.h>
#include <linux/workqueue.h>
#include <sound/hdmi-codec.h>
#include <sound/pcm.h>
#include "rpmsg_internal.h"

static uint refuse;		/* this command is answered with an error */
module_param(refuse, uint, 0600);
static uint ignore;		/* this command is not answered */
module_param(ignore, uint, 0600);
static uint early;		/* so many buffers come back before the DisplayPort graph has started */
module_param(early, uint, 0600);

struct pdr_handle { void (*status)(int state, char *path, void *priv); void *priv; };
static struct pdr_handle pdr;
static char path[] = "msm/adsp/audio_pd";
static struct rpmsg_device rpdev;
static struct rpmsg_endpoint ept;
static struct workqueue_struct *wq;
static ktime_t next;
static int started;
static LIST_HEAD(held);
static void up_fn(struct work_struct *w) { pdr.status(SERVREG_SERVICE_STATE_UP, path, pdr.priv); }
static DECLARE_DELAYED_WORK(up_work, up_fn);

struct pdr_handle *pdr_handle_alloc(void (*status)(int state, char *service_path, void *priv), void *priv)
{ pdr.status = status; pdr.priv = priv; return &pdr; }
EXPORT_SYMBOL(pdr_handle_alloc);
struct pdr_service *pdr_add_lookup(struct pdr_handle *p, const char *name, const char *service_path)
{ mod_delayed_work(system_wq, &up_work, HZ / 5); return NULL; }
EXPORT_SYMBOL(pdr_add_lookup);
void pdr_handle_release(struct pdr_handle *p) { cancel_delayed_work_sync(&up_work); }
EXPORT_SYMBOL(pdr_handle_release);

struct msg { struct list_head l; struct work_struct w; struct gpr_hdr h; u32 p[]; };
static void answer(const struct gpr_hdr *q, u32 opcode, const u32 *w, int n)
{
	struct { struct gpr_hdr h; u32 w[8]; } __packed r = { .h = { .hdr_size = GPR_PKT_HEADER_WORD_SIZE, .pkt_size = 24 + 4 * n,
		.dest_domain = q->src_domain, .src_domain = q->dest_domain, .src_port = q->dest_port, .dest_port = q->src_port, .token = q->token, .opcode = opcode } };

	memcpy(r.w, w, 4 * n); ept.cb(&rpdev, &r, r.h.pkt_size, ept.priv, 0);
}
static void loud(u64 iova, u32 size)
{
	struct device_node *np = of_find_compatible_node(NULL, NULL, "qcom,q6apm-dais"); struct platform_device *pd = of_find_device_by_node(np);
	struct iommu_domain *d = pd ? iommu_get_domain_for_dev(&pd->dev) : NULL; s32 top[2] = {}; u32 i;

	for (i = 0; d && i < size; i += 4) {
		phys_addr_t a = iommu_iova_to_phys(d, iova + i); s16 *s;

		if (!a) { pr_info("T WRONG: address %llx is not mapped\n", iova + i); return; }
		s = phys_to_virt(a); top[0] = max(top[0], abs(s[0])); top[1] = max(top[1], abs(s[1]));
	}
	pr_info("T sound %u bytes left %d right %d\n", size, top[0], top[1]);
}
static void msg_fn(struct work_struct *w)
{
	struct msg *m = container_of(w, struct msg, w); u32 op = m->h.opcode, r[8] = {};

	if (op != 0x0400100A) pr_info("T command %08x port %x -> %x, %d bytes\n", op, m->h.src_port, m->h.dest_port, m->h.pkt_size);
	if (op == ignore) goto out;
	if (op == 0x0400100A && started < 2 && (m->h.token & 0xffff) >= early) { list_add_tail(&m->l, &held); return; }	/* no output yet, so it waits */
	r[0] = op;
	if (op == refuse) { r[1] = 1; answer(&m->h, GPR_BASIC_RSP_RESULT, r, 2); goto out; }
	switch (op) {
	case 0x01001021: r[0] = 1; answer(&m->h, 0x02001007, r, 1); break;		/* ready */
	case 0x0100100C: r[0] = 0x1234; answer(&m->h, 0x02001001, r, 1); break;		/* memory mapped */
	case 0x0400100A:								/* a buffer of sound */
		if (m->p[2] != 0x1234) pr_info("T WRONG handle %x\n", m->p[2]);
		loud(m->p[0], m->p[3]);
		if (ktime_before(next, ktime_get())) next = ktime_get();
		next = ktime_add_us(next, (u64)m->p[3] * 1000000 / 192000);
		{ s64 us = ktime_us_delta(next, ktime_get()); if (us > 0) usleep_range(us, us + 200); }
		r[0] = m->p[0]; r[1] = m->p[1]; r[2] = m->p[2]; answer(&m->h, 0x05001004, r, 8); break;
	case 0x01001002: started++; answer(&m->h, GPR_BASIC_RSP_RESULT, r, 2);
		if (started == 2) { struct msg *k, *n; list_for_each_entry_safe(k, n, &held, l) { list_del(&k->l); queue_work(wq, &k->w); } }
		break;
	case 0x01001004: started = 0; answer(&m->h, GPR_BASIC_RSP_RESULT, r, 2); break;
	default: answer(&m->h, GPR_BASIC_RSP_RESULT, r, 2);
	}
out:	kfree(m);
}
static int fake_send(struct rpmsg_endpoint *e, const void *data, int len)
{
	struct msg *m = kmalloc(sizeof(*m) + len, GFP_ATOMIC);

	if (!m) return -ENOMEM;
	memcpy(&m->h, data, len); INIT_WORK(&m->w, msg_fn); queue_work(wq, &m->w); return 0;
}
static void fake_destroy(struct rpmsg_endpoint *e) { }
static const struct rpmsg_endpoint_ops ept_ops = { .destroy_ept = fake_destroy, .send = fake_send, .trysend = fake_send };
static struct rpmsg_endpoint *fake_create(struct rpmsg_device *r, rpmsg_rx_cb_t cb, void *priv, struct rpmsg_channel_info c)
{ kref_init(&ept.refcount); ept.rpdev = r; ept.cb = cb; ept.priv = priv; ept.ops = &ept_ops; return &ept; }
static const struct rpmsg_device_ops dev_ops = { .create_ept = fake_create };
static void no_release(struct device *d) { }

/* the DisplayPort side, with what msm's driver passes to the codec driver */
static int dp_params(struct device *d, void *data, struct hdmi_codec_daifmt *f, struct hdmi_codec_params *p)
{ pr_info("T DisplayPort: %d Hz, %d channels, %d bit\n", p->sample_rate, p->channels, p->sample_width); return 0; }
static void dp_stop(struct device *d, void *data) { pr_info("T DisplayPort: stop\n"); }
static int dp_eld(struct device *d, void *data, uint8_t *buf, size_t len)
{
	static const u8 eld[] = { 0x10, 0, 6, 0, 0, 0x10, 0, 1, [20] = 0x09, 0x07, 0x07 };	/* one entry: PCM, 2 channels, 32 to 48 kHz, 16 to 24 bit */

	memset(buf, 0, len); memcpy(buf, eld, min(len, sizeof(eld))); return 0;
}
static int dp_plugged(struct device *d, void *data, hdmi_codec_plugged_cb fn, struct device *codec) { if (fn) fn(codec, true); return 0; }	/* NULL when the codec goes */
static const struct hdmi_codec_ops dp_ops = { .prepare = dp_params, .audio_shutdown = dp_stop, .get_eld = dp_eld, .hook_plugged_cb = dp_plugged };
static struct hdmi_codec_pdata dp_data = { .ops = &dp_ops, .max_i2s_channels = 8, .i2s = 1, .no_i2s_capture = 1 };

static int __init fake_init(void)
{
	struct platform_device *dp = of_find_device_by_node(of_find_compatible_node(NULL, NULL, "fake,dp"));

	wq = alloc_ordered_workqueue("fake-adsp", 0);
	if (!dp || IS_ERR(platform_device_register_data(&dp->dev, HDMI_CODEC_DRV_NAME, PLATFORM_DEVID_AUTO, &dp_data, sizeof(dp_data)))) return -ENODEV;
	rpdev.ops = &dev_ops; strscpy(rpdev.id.name, "adsp_apps");
	rpdev.dev.of_node = of_find_compatible_node(NULL, NULL, "qcom,gpr"); rpdev.dev.release = no_release;
	rpdev.dev.parent = root_device_register("fake-adsp"); if (IS_ERR(rpdev.dev.parent)) return PTR_ERR(rpdev.dev.parent);
	return rpdev.dev.of_node ? rpmsg_register_device(&rpdev) : -ENODEV;
}
module_init(fake_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("simulated ADSP and DisplayPort");
