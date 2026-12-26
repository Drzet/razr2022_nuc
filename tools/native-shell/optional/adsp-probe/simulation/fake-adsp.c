// SPDX-License-Identifier: GPL-2.0-only
/* QEMU only. Stands in for the ADSP: the glink channel "adsp_apps", the service lookup, the answers. */
#include <linux/device.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/slab.h>
#include <linux/soc/qcom/apr.h>
#include <linux/soc/qcom/pdr.h>
#include <linux/workqueue.h>
#include "rpmsg_internal.h"

static char *answer = "ready";	/* ready, notready, none, error, empty */
module_param(answer, charp, 0600);

struct pdr_handle { void (*status)(int state, char *path, void *priv); void *priv; };
static struct pdr_handle pdr;
static char path[] = "msm/adsp/audio_pd";
static struct rpmsg_device rpdev;
static struct rpmsg_endpoint ept;
static void up_fn(struct work_struct *w) { pdr.status(SERVREG_SERVICE_STATE_UP, path, pdr.priv); }
static void down_fn(struct work_struct *w) { pdr.status(SERVREG_SERVICE_STATE_DOWN, path, pdr.priv); }
static DECLARE_DELAYED_WORK(up_work, up_fn);
static DECLARE_WORK(down_work, down_fn);

struct pdr_handle *pdr_handle_alloc(void (*status)(int state, char *service_path, void *priv), void *priv)
{ pdr.status = status; pdr.priv = priv; return &pdr; }
EXPORT_SYMBOL(pdr_handle_alloc);
struct pdr_service *pdr_add_lookup(struct pdr_handle *p, const char *name, const char *service_path)
{
	if (strcmp(name, "avs/audio") || strcmp(service_path, path)) pr_err("T WRONG lookup %s %s\n", name, service_path);
	mod_delayed_work(system_wq, &up_work, HZ / 5);
	return NULL;
}
EXPORT_SYMBOL(pdr_add_lookup);
void pdr_handle_release(struct pdr_handle *p) { cancel_delayed_work_sync(&up_work); }
EXPORT_SYMBOL(pdr_handle_release);

static void reply_fn(struct work_struct *w)
{
	struct { struct gpr_hdr h; u32 w[2]; } __packed r = { .h = { .hdr_size = GPR_PKT_HEADER_WORD_SIZE, .pkt_size = sizeof(r),
		.dest_domain = GPR_DOMAIN_ID_APPS, .src_domain = GPR_DOMAIN_ID_ADSP, .src_port = 1, .dest_port = 1, .opcode = 0x02001007 } };

	if (!strcmp(answer, "none")) return;
	r.w[0] = !strcmp(answer, "ready"); r.h.pkt_size = 28;
	if (!strcmp(answer, "error")) { r.h.opcode = GPR_BASIC_RSP_RESULT; r.w[0] = 0x01001021; r.w[1] = 2; r.h.pkt_size = 32; }
	if (!strcmp(answer, "empty")) r.h.pkt_size = 24;
	ept.cb(&rpdev, &r, r.h.pkt_size, ept.priv, 0);
}
static DECLARE_WORK(reply_work, reply_fn);

static int fake_send(struct rpmsg_endpoint *e, const void *data, int len)
{
	/* what snd_q6apm of 6ae44419 sends: header, then the empty command header */
	static const u32 want[10] = { 0 | 6 << 4 | 40 << 8, GPR_DOMAIN_ID_ADSP | GPR_DOMAIN_ID_APPS << 8, 1, 1, 0, 0x01001021 };

	pr_info("T message %d bytes %s\n", len, len == 40 && !memcmp(data, want, 40) ? "as snd_q6apm sends it" : "WRONG");
	print_hex_dump(KERN_INFO, "T   ", DUMP_PREFIX_OFFSET, 16, 4, data, len, false);
	schedule_work(&reply_work);
	return 0;
}
static void fake_destroy(struct rpmsg_endpoint *e) { }
static const struct rpmsg_endpoint_ops ept_ops = { .destroy_ept = fake_destroy, .send = fake_send, .trysend = fake_send };
static struct rpmsg_endpoint *fake_create(struct rpmsg_device *r, rpmsg_rx_cb_t cb, void *priv, struct rpmsg_channel_info c)
{ kref_init(&ept.refcount); ept.rpdev = r; ept.cb = cb; ept.priv = priv; ept.ops = &ept_ops; return &ept; }
static const struct rpmsg_device_ops dev_ops = { .create_ept = fake_create };

static int down_set(const char *v, const struct kernel_param *kp) { schedule_work(&down_work); flush_work(&down_work); return 0; }
static const struct kernel_param_ops down_ops = { .set = down_set };
module_param_cb(down, &down_ops, NULL, 0200);
static void no_release(struct device *d) { }

static int __init fake_init(void)
{
	rpdev.ops = &dev_ops; strscpy(rpdev.id.name, "adsp_apps");
	rpdev.dev.of_node = of_find_compatible_node(NULL, NULL, "qcom,gpr"); rpdev.dev.release = no_release;
	rpdev.dev.parent = root_device_register("fake-adsp"); if (IS_ERR(rpdev.dev.parent)) return PTR_ERR(rpdev.dev.parent);
	return rpdev.dev.of_node ? rpmsg_register_device(&rpdev) : -ENODEV;
}
module_init(fake_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("simulated ADSP");
