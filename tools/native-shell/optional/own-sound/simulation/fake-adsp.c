// SPDX-License-Identifier: GPL-2.0-only
/*
 * QEMU only. Stands in for the ADSP, the audio registers, the supply L6C and the microphones. An input gives
 * sound only if the whole way is right: supply on at 1.8 V, clock of its pair on, input chosen, its pins set.
 */
#include <linux/device.h>
#include <linux/iommu.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/mm.h>
#include <linux/vmalloc.h>
#include <linux/regulator/driver.h>
#include <linux/regulator/of_regulator.h>
#include <linux/slab.h>
#include <linux/soc/qcom/apr.h>
#include <linux/soc/qcom/pdr.h>
#include <linux/workqueue.h>
#include "rpmsg_internal.h"
#include "guard.h"
#undef devm_regmap_init_mmio

static uint refuse, refuse_clock, fitted = 0x07;	/* command or clock answered with an error; inputs that have a microphone */
module_param(refuse, uint, 0600); module_param(refuse_clock, uint, 0600); module_param(fitted, uint, 0600);
static bool copy;			/* a missing microphone repeats its neighbour */
module_param(copy, bool, 0600);

/* clocks, as asked for by q6prm */
static int core[4], clock_30c, clock_318;
static u32 va[0x400], lpi[0x8000], slew[0x4000], wsa[0x400];
static int clock_314, clock_315;
static int supply_uv, supply_on;

static u32 *reg_of(const volatile void __iomem *a, const char **who)
{
	phys_addr_t p = (phys_addr_t)vmalloc_to_pfn((const void *)a) << PAGE_SHIFT | offset_in_page(a);

	if (p >= 0x33f0000 && p < 0x33f1000) { *who = "macro"; return &va[(p - 0x33f0000) / 4]; }
	if (p >= 0x3240000 && p < 0x3241000) { *who = "wsa macro"; return &wsa[(p - 0x3240000) / 4]; }
	if (p >= 0x3440000 && p < 0x3460000) { *who = "pins"; return &lpi[(p - 0x3440000) / 4]; }
	if (p >= 0x34d0000 && p < 0x34e0000) { *who = "slew"; return &slew[(p - 0x34d0000) / 4]; }
	return NULL;
}
static u32 *check(const volatile void __iomem *a)
{
	const char *who = "?"; u32 *r = reg_of(a, &who);

	if (!r) { pr_info("T WRONG register\n"); return &slew[0]; }
	if (!core[1] || !core[2] || (*who == 'm' && !(clock_30c && clock_318)) || (*who == 'w' && !(clock_314 && clock_315)))
		pr_info("T WRONG: %s register used without its clocks (macro %d dcodec %d mclk %d npl %d), the phone would RESET\n", who, core[1], core[2], clock_30c, clock_318);
	return r;
}
u32 guard_read(const volatile void __iomem *a) { return *check(a); }
EXPORT_SYMBOL(guard_read);
void guard_write(u32 v, volatile void __iomem *a) { *check(a) = v; }
EXPORT_SYMBOL(guard_write);
static int rr(void *c, unsigned int reg, unsigned int *v) { *v = guard_read((void __iomem *)c + reg); return 0; }
static int rw(void *c, unsigned int reg, unsigned int v) { guard_write(v, (void __iomem *)c + reg); return 0; }
struct regmap *guard_regmap(struct device *dev, void __iomem *base, const struct regmap_config *c)
{
	struct regmap_config n = *c;

	n.reg_read = rr; n.reg_write = rw;
	return devm_regmap_init(dev, NULL, (void __force *)base, &n);
}
EXPORT_SYMBOL(guard_regmap);

/* L6C */
static int l6_set(struct regulator_dev *r, int lo, int hi, unsigned int *sel)
{ supply_uv = lo; pr_info("T supply L6C set to %d uV%s\n", lo, lo == 1800000 && hi == 1800000 ? "" : "  WRONG"); return 0; }
static int l6_get(struct regulator_dev *r) { return supply_uv ?: 2960000; }	/* what stock's regulator starts with */
static int l6_on(struct regulator_dev *r) { supply_on = 1; pr_info("T supply L6C on at %d uV%s\n", l6_get(r), l6_get(r) == 1800000 ? "" : "  WRONG"); return 0; }
static int l6_off(struct regulator_dev *r) { supply_on = 0; pr_info("T supply L6C off\n"); return 0; }
static int l6_is(struct regulator_dev *r) { return supply_on; }
static int l6_mode(struct regulator_dev *r, unsigned int m) { return 0; }
static unsigned int l6_map(unsigned int m) { return REGULATOR_MODE_NORMAL; }
static const struct regulator_ops l6_ops = { .set_voltage = l6_set, .get_voltage = l6_get, .enable = l6_on, .disable = l6_off, .is_enabled = l6_is, .set_mode = l6_mode };
static const struct regulator_desc l6_desc = { .name = "ldo6", .of_match = "ldo6", .ops = &l6_ops, .type = REGULATOR_VOLTAGE, .owner = THIS_MODULE, .continuous_voltage_range = true, .of_map_mode = l6_map };
static int l6_probe(struct platform_device *p)
{
	struct regulator_config c = { .dev = &p->dev }; const char *id = "?";

	of_property_read_string(p->dev.of_node, "qcom,pmic-id", &id);
	if (strcmp(id, "c")) pr_info("T WRONG PMIC %s\n", id);
	return PTR_ERR_OR_ZERO(devm_regulator_register(&p->dev, &l6_desc, &c));
}
static const struct of_device_id l6_ids[] = { { .compatible = "qcom,pm8350c-rpmh-regulators" }, {} };
static struct platform_driver l6_driver = { .probe = l6_probe, .driver = { .name = "fake-l6c", .of_match_table = l6_ids } };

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
struct pdr_handle *pdr_handle_alloc(void (*status)(int state, char *service_path, void *priv), void *priv) { pdr.status = status; pdr.priv = priv; return &pdr; }
EXPORT_SYMBOL(pdr_handle_alloc);
struct pdr_service *pdr_add_lookup(struct pdr_handle *p, const char *name, const char *service_path) { mod_delayed_work(system_wq, &up_work, HZ / 5); return NULL; }
EXPORT_SYMBOL(pdr_add_lookup);
void pdr_handle_release(struct pdr_handle *p) { cancel_delayed_work_sync(&up_work); }
EXPORT_SYMBOL(pdr_handle_release);

struct msg { struct list_head l; struct work_struct w; struct gpr_hdr h; u32 p[]; };
static void answer(const struct gpr_hdr *q, u32 opcode, const u32 *w, int n)
{
	struct { struct gpr_hdr h; u32 w[16]; } __packed r = { .h = { .hdr_size = GPR_PKT_HEADER_WORD_SIZE, .pkt_size = 24 + 4 * n,
		.dest_domain = q->src_domain, .src_domain = q->dest_domain, .src_port = q->dest_port, .dest_port = q->src_port, .token = q->token, .opcode = opcode } };

	memcpy(r.w, w, 4 * n); ept.cb(&rpdev, &r, r.h.pkt_size, ept.priv, 0);
}
static int input_of(int dec)	/* which input reaches this channel, or why none does */
{
	static const u8 pin[] = { 6, 8, 12, 17 }; int in = (va[(0x100 + 8 * dec) / 4] >> 4) - 1, pair = in / 2, i, f;

	if (in < 0 || in > 7) return -1;
	if (!supply_on || supply_uv != 1800000) return -2;
	if (!(va[(0x84 + 4 * pair) / 4] & 1)) return -3;
	for (i = 0; i < 2; i++) { f = lpi[(pin[pair] + i) * 0x1000 / 4] >> 2 & 0xf; if (f != 1) return -4; }
	return in;
}
static void sound(u64 iova, u32 size)
{
	static u32 t; static int last[2] = { -9, -9 };
	struct platform_device *pd = of_find_device_by_node(of_find_compatible_node(NULL, NULL, "qcom,q6apm-dais"));
	struct iommu_domain *d = pd ? iommu_get_domain_for_dev(&pd->dev) : NULL; int in[2] = { input_of(0), input_of(1) }, c; u32 i;

	if (in[0] != last[0] || in[1] != last[1]) pr_info("T channels take inputs %d %d, clock %d\n", last[0] = in[0], last[1] = in[1], va[0x84 / 4] >> 1 & 7);
	for (i = 0; d && i < size; i += 4, t++) {
		phys_addr_t a = iommu_iova_to_phys(d, iova + i); s16 *s;

		if (!a) { pr_info("T WRONG: address %llx is not mapped\n", iova + i); return; }
		s = phys_to_virt(a);
		for (c = 0; c < 2; c++) {
			int k = in[c]; u32 per;

			if (k >= 0 && !(fitted & BIT(k)) && copy) k ^= 1;
			per = 100 + 37 * (k + 1);
			s[c] = k >= 0 && (fitted & BIT(k)) ? (int)(t % per) * 2000 / (int)per - 1000 : k >= 0 ? 3 : 0;
		}
	}
}
static void msg_fn(struct work_struct *w)
{
	struct msg *m = container_of(w, struct msg, w); u32 op = m->h.opcode, r[16] = {}; int on;

	if (op == 0x0400100B && started < 2) { list_add_tail(&m->l, &held); return; }	/* nothing comes in yet */
	r[0] = op;
	if (op == refuse || (op == 0x0100100F && refuse_clock && (m->p[5] == 0x0800102C ? m->p[9] : m->p[8]) == refuse_clock)) { r[1] = 1; answer(&m->h, op == 0x0100100F ? 0x02001002 : GPR_BASIC_RSP_RESULT, r, 2); goto out; }
	switch (op) {
	case 0x01001021: r[0] = 1; answer(&m->h, 0x02001007, r, 1); break;
	case 0x0100100C: r[0] = 0x1234; answer(&m->h, 0x02001001, r, 1); break;
	case 0x0100100F: case 0x01001010: /* after the command header: instance, parameter, size, error, then the resource */
		on = op == 0x0100100F ? 1 : -1;
		if (m->p[5] == 0x08001032 && m->p[8] < 4) core[m->p[8]] += on;
		else if (m->p[5] == 0x0800102C) { if (m->p[9] == 0x30c) clock_30c = on > 0; if (m->p[9] == 0x318) clock_318 = on > 0; if (m->p[9] == 0x314) clock_314 = on > 0; if (m->p[9] == 0x315) clock_315 = on > 0; }
		pr_info("T clocks: macro %d dcodec %d mclk %d npl %d (%x %x)\n", core[1], core[2], clock_30c, clock_318, m->p[5], m->p[9]);
		answer(&m->h, on > 0 ? 0x02001002 : 0x02001003, r, 2); break;
	case 0x0400100B:
		if (m->p[2] != 0x1234) pr_info("T WRONG handle %x\n", m->p[2]);
		sound(m->p[0], m->p[3]);
		if (ktime_before(next, ktime_get())) next = ktime_get();
		next = ktime_add_us(next, (u64)m->p[3] * 1000000 / 192000);
		{ s64 us = ktime_us_delta(next, ktime_get()); if (us > 0) usleep_range(us, us + 200); }
		r[0] = 0; r[1] = m->p[0]; r[2] = m->p[1]; r[3] = m->p[2]; r[4] = m->p[3]; answer(&m->h, 0x05001005, r, 15); break;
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
	struct msg *m = kzalloc(sizeof(*m) + len + 32, GFP_ATOMIC);

	if (!m) return -ENOMEM;
	memcpy(&m->h, data, len); INIT_WORK(&m->w, msg_fn); queue_work(wq, &m->w); return 0;
}
static void fake_destroy(struct rpmsg_endpoint *e) { }
static const struct rpmsg_endpoint_ops ept_ops = { .destroy_ept = fake_destroy, .send = fake_send, .trysend = fake_send };
static struct rpmsg_endpoint *fake_create(struct rpmsg_device *r, rpmsg_rx_cb_t cb, void *priv, struct rpmsg_channel_info c)
{ kref_init(&ept.refcount); ept.rpdev = r; ept.cb = cb; ept.priv = priv; ept.ops = &ept_ops; return &ept; }
static const struct rpmsg_device_ops dev_ops = { .create_ept = fake_create };
static void no_release(struct device *d) { }

static int __init fake_init(void)
{
	wq = alloc_ordered_workqueue("fake-adsp", 0);
	va[0xc0 / 4] = 2; va[0xc4 / 4] = 0xf; va[0xc8 / 4] = 0;	/* version 2.0, has the microphone macro */
	if (platform_driver_register(&l6_driver)) return -ENODEV;
	rpdev.ops = &dev_ops; strscpy(rpdev.id.name, "adsp_apps");
	rpdev.dev.of_node = of_find_compatible_node(NULL, NULL, "qcom,gpr"); rpdev.dev.release = no_release;
	rpdev.dev.parent = root_device_register("fake-adsp"); if (IS_ERR(rpdev.dev.parent)) return PTR_ERR(rpdev.dev.parent);
	return rpdev.dev.of_node ? rpmsg_register_device(&rpdev) : -ENODEV;
}
module_init(fake_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("simulated ADSP, audio registers, supply and microphones");
