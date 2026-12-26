// SPDX-License-Identifier: GPL-2.0-only
/*
 * QEMU only. Stands in for the ADSP, the audio registers, the pins of the phone (TLMM), the SoundWire master
 * v1.7, the two amplifiers and the display's DisplayPort side. From ../../speaker/simulation. For the sound it
 * reports what the amplifiers make of it. "early" lets it return some buffers before the port's graph is started.
 */
#include <linux/device.h>
#include <linux/interrupt.h>
#include <linux/iommu.h>
#include <linux/irq.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/mm.h>
#include <linux/vmalloc.h>
#include <linux/of_irq.h>
#include <linux/slab.h>
#include <linux/soc/qcom/apr.h>
#include <linux/soc/qcom/pdr.h>
#include <linux/workqueue.h>
#include <sound/hdmi-codec.h>
#include "rpmsg_internal.h"
#include "guard.h"
#undef devm_regmap_init_mmio

static uint refuse, refuse_clock, gpio1 = 1, hot, deaf;	/* command or clock answered with an error; state of GPIO1 at the start; temperature code */
module_param(refuse, uint, 0600); module_param(refuse_clock, uint, 0600); module_param(gpio1, uint, 0600); module_param(hot, uint, 0600);
module_param(deaf, uint, 0600);	/* 1 the top amplifier does not answer, 2 the bottom one */
static uint early; module_param(early, uint, 0600);	/* so many are taken before the port runs */
static uint late_ms; module_param(late_ms, uint, 0600);	/* the port needs this long to begin */
static bool plugged = true;	/* monitor there */
static uint forget; module_param(forget, uint, 0600);	/* when the bus wakes from clock stop the amplifiers are lost: 1 still shown as there, 2 shown as gone. Both were seen on the phone. They ignore everything */

/* clocks, as asked for by q6prm */
static int core[4], clock_30c, clock_318;
static u32 va[0x400], lpi[0x8000], slew[0x4000], wsa[0x400];
static int clock_314, clock_315;
static u32 tlmm[0x300000 / 4], swr[0x2000 / 4];
static u8 amp[3][0x8000];		/* registers of the amplifiers, by address */
static int num[3], numbers;		/* their number on the bus, 0 if they are not there */
static u32 answer_word; static int bank; static bool stopped, lost, clash;
static int irq;
static DEFINE_RAW_SPINLOCK(bus);

static void irq_raise(u32 bit)
{
	swr[0x200 / 4] |= bit;
	if (swr[0x210 / 4] & swr[0x200 / 4]) irq_set_irqchip_state(irq, IRQCHIP_STATE_PENDING, true);
}
static bool pin_high(int n) { return (tlmm[n * 0x400] & BIT(9)) && (tlmm[n * 0x400 + 1] & BIT(1)); }
/* an amplifier comes when its pin goes high and the bus runs, and goes when the pin goes low */
static void late_fn(struct work_struct *w);
static DECLARE_DELAYED_WORK(late, late_fn);
static void amps_now(bool come)
{
	int a; bool on;

	for (a = 1; a <= 2; a++) {
		on = pin_high(a == 1 ? 1 : 88) && !(deaf & a);
		if (on && !num[a] && (swr[0x04 / 4] & 1) && !come) { schedule_delayed_work(&late, msecs_to_jiffies(8)); continue; }	/* to be found takes a moment */
		if (on && !num[a] && (swr[0x04 / 4] & 1)) {
			num[a] = ++numbers; memset(amp[a], 0, sizeof(amp[a]));
			amp[a][0x3400 + 0x6d] = 0x3e;		/* as after power on: lowest gain */
			amp[a][0x3403] = amp[a][0x3404] = 2; amp[a][0x3580] = 5;	/* chip ID, WSA8835 second version */
			amp[a][0x3500 + 0x81] = 0x40; amp[a][0x3500 + 0x83] = 0xc0;	/* the two calibration points */
			swr[(0x530 + 8 * num[a]) / 4] = 0x02170210 | a; swr[(0x534 + 8 * num[a]) / 4] = 0x0002;
			swr[0x1090 / 4] |= 1 << (2 * num[a]); pr_info("T amplifier %d answers as number %d\n", a, num[a]); irq_raise(BIT(1));
		} else if (!on && num[a]) {
			swr[0x1090 / 4] &= ~(3 << (2 * num[a])); num[a] = 0; pr_info("T amplifier %d is off\n", a); irq_raise(BIT(2));
		}
	}
}
static void amps(void) { amps_now(false); }
static void late_fn(struct work_struct *w) { guard(raw_spinlock_irqsave)(&bus); amps_now(true); }
static u32 swr_read(u32 r)
{
	u32 v = swr[r / 4];

	switch (r) {
	case 0x00: return 0x01070000;
	case 0x14: return swr[0x04 / 4] & 1;
	case 0x100: return 6 | 2 << 5 | 8 << 10 | 8 << 15;
	case 0x104: return 0;
	case 0x30c: return answer_word ? 1 << 16 : 0;
	case 0x318: answer_word = 0; return v;
	case 0x104c: return bank;
	}
	return v;
}
static void swr_write(u32 v, u32 r)
{
	u32 reg = v & 0x7fff, dev = v >> 20 & 0xf, id = v >> 16 & 0xf, a;

	switch (r) {
	case 0x208: swr[0x200 / 4] &= ~v; return;
	case 0x08:	/* the controller starts anew and finds the amplifiers again, as after power on */
		if (v & 1) { lost = stopped = false; num[1] = num[2] = numbers = 0; swr[0x1090 / 4] = 0; memset(&swr[0x530 / 4], 0, 0x60); bank = 0; swr[4 / 4] = 0; pr_info("T bus starts anew\n"); }
		return;
	case 0x1044:
		if (stopped && forget && !lost) { lost = true; pr_info("T amplifiers are lost on waking the bus\n"); clash = true; }
		stopped = false; break;
	case 0x300:
		if (dev == 15 && reg == 0x44 && (v >> 24 & 2)) { stopped = true; pr_info("T bus goes to clock stop\n"); }
		if (lost && clash) { clash = false; irq_raise(BIT(3)); if (forget == 2) { swr[0x1090 / 4] = 0; irq_raise(BIT(2)); } }	/* the first command after it collides */
		if (lost && dev != 15) return;
		if (!lost) for (a = 1; a <= 2; a++) if (num[a] && (dev == 15 || dev == num[a])) { amp[a][reg] = v >> 24; if (reg == 0x3410 && (v >> 24 & 1)) amp[a][0x7fff] = 1; }
		if (dev == 15) { if (reg == 0x60 || reg == 0x70) bank = reg == 0x70; irq_raise(BIT(10)); }
		return;
	case 0x304:	/* ignored: the controller gives the byte it still has, and says nothing */
		if (lost) { swr[0x318 / 4] = 0x22 | id << 8; answer_word = 1; return; }
		for (a = 1; a <= 2; a++) if (num[a] && dev == num[a]) {
			if (reg == 0x3400 + 0x22) amp[a][reg] = amp[a][0x7fff] ? (hot ?: 0x60) : 0;	/* a temperature only after the first tone */
			swr[0x318 / 4] = amp[a][reg] | id << 8; answer_word = 1; return;
		}
		pr_info("T read from number %d, which is not there\n", dev); return;
	}
	swr[r / 4] = v; amps();
	if (r == 0x210 && (swr[0x200 / 4] & v)) irq_raise(0);	/* what came before it was enabled is still there */
}

static u32 *reg_of(const volatile void __iomem *a, const char **who)
{
	phys_addr_t p = (phys_addr_t)vmalloc_to_pfn((const void *)a) << PAGE_SHIFT | offset_in_page(a);

	if (p >= 0x33f0000 && p < 0x33f1000) { *who = "macro"; return &va[(p - 0x33f0000) / 4]; }
	if (p >= 0x3240000 && p < 0x3241000) { *who = "wsa macro"; return &wsa[(p - 0x3240000) / 4]; }
	if (p >= 0x3440000 && p < 0x3460000) { *who = "pins"; return &lpi[(p - 0x3440000) / 4]; }
	if (p >= 0x34d0000 && p < 0x34e0000) { *who = "slew"; return &slew[(p - 0x34d0000) / 4]; }
	if (p >= 0xf100000 && p < 0xf400000) { *who = "tlmm"; return &tlmm[(p - 0xf100000) / 4]; }
	if (p >= 0x3250000 && p < 0x3252000) { *who = "bus"; return &swr[(p - 0x3250000) / 4]; }
	return NULL;
}
static u32 *check(const volatile void __iomem *a)
{
	const char *who = "?"; u32 *r = reg_of(a, &who);

	if (!r) { pr_info("T WRONG register\n"); return &slew[0]; }
	if (*who == 't') return r;
	if (*who == 'b' && !((wsa[0x8 / 4] & 1) && (wsa[0] & 1))) pr_info("T WRONG: SoundWire register %x used without its clock, the phone would RESET\n", (u32)(r - swr) * 4);
	if (!core[1] || !core[2] || (*who == 'm' && !(clock_30c && clock_318)) || ((*who == 'w' || *who == 'b') && !(clock_314 && clock_315)))
		pr_info("T WRONG: %s register used without its clocks (macro %d dcodec %d mclk %d npl %d), the phone would RESET\n", who, core[1], core[2], clock_30c, clock_318);
	return r;
}
static bool is_bus(u32 *r) { return r >= swr && r < swr + ARRAY_SIZE(swr); }
u32 guard_read(const volatile void __iomem *a)
{
	u32 *r = check(a); guard(raw_spinlock_irqsave)(&bus);

	if (r >= tlmm && r < tlmm + ARRAY_SIZE(tlmm) && (r - tlmm) % 0x400 == 1) return *r | (*r >> 1 & 1);
	return is_bus(r) ? swr_read((r - swr) * 4) : *r;
}
EXPORT_SYMBOL(guard_read);
void guard_write(u32 v, volatile void __iomem *a)
{
	u32 *r = check(a); bool was; guard(raw_spinlock_irqsave)(&bus);

	if (is_bus(r)) { swr_write(v, (r - swr) * 4); return; }
	was = pin_high(1); *r = v;
	if (r >= tlmm && r < tlmm + ARRAY_SIZE(tlmm)) {
		if (was != pin_high(1)) pr_info("T GPIO1 goes %s\n", pin_high(1) ? "high" : "low");
		amps();
	}
}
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

struct pdr_handle { void (*status)(int state, char *path, void *priv); void *priv; };
static struct pdr_handle pdr;
static char path[] = "msm/adsp/audio_pd";
static struct rpmsg_device rpdev;
static struct rpmsg_endpoint ept;
static struct workqueue_struct *wq;
static ktime_t next[2];
static bool runs[32];	/* subgraphs 0x4001.. that are started: 1 and 5 loudspeakers, 2 and 16 DisplayPort, 3 and 8 record */
static u32 join[64][2]; static int joins;
static LIST_HEAD(held);
static void up_fn(struct work_struct *w) { pdr.status(SERVREG_SERVICE_STATE_UP, path, pdr.priv); }
static DECLARE_DELAYED_WORK(up_work, up_fn);
struct pdr_handle *pdr_handle_alloc(void (*status)(int state, char *service_path, void *priv), void *priv) { pdr.status = status; pdr.priv = priv; return &pdr; }
EXPORT_SYMBOL(pdr_handle_alloc);
struct pdr_service *pdr_add_lookup(struct pdr_handle *p, const char *name, const char *service_path) { mod_delayed_work(system_wq, &up_work, HZ / 5); return NULL; }
EXPORT_SYMBOL(pdr_add_lookup);
void pdr_handle_release(struct pdr_handle *p) { cancel_delayed_work_sync(&up_work); }
EXPORT_SYMBOL(pdr_handle_release);

struct msg { bool kept; ktime_t due; struct list_head l; struct work_struct w; struct gpr_hdr h; u32 p[]; };
static void answer(const struct gpr_hdr *q, u32 opcode, const u32 *w, int n)
{
	struct { struct gpr_hdr h; u32 w[16]; } __packed r = { .h = { .hdr_size = GPR_PKT_HEADER_WORD_SIZE, .pkt_size = 24 + 4 * n,
		.dest_domain = q->src_domain, .src_domain = q->dest_domain, .src_port = q->dest_port, .dest_port = q->src_port, .token = q->token, .opcode = opcode } };

	memcpy(r.w, w, 4 * n); ept.cb(&rpdev, &r, r.h.pkt_size, ept.priv, 0);
}
static void sound(u64 iova, u32 size, int dp)
{
	static int told, dptold; struct platform_device *pd = of_find_device_by_node(of_find_compatible_node(NULL, NULL, "qcom,q6apm-dais"));
	struct iommu_domain *d = pd ? iommu_get_domain_for_dev(&pd->dev) : NULL; int top[2] = {}, ups = 0; s16 last = 0, now; u32 i, p, ports = 0, own = 0;

	for (i = 0; d && i < size; i += 4) {
		phys_addr_t a = iommu_iova_to_phys(d, iova + i); s16 *s;

		if (!a) { pr_info("T WRONG: address %llx is not mapped\n", iova + i); return; }
		s = phys_to_virt(a); top[0] = max(top[0], abs(s[0])); top[1] = max(top[1], abs(s[1])); now = s[0] + s[1]; ups += last < 0 && now >= 0; last = now;
	}
	if (dp) { if ((top[0] || top[1]) && dptold++ % 4 == 2) pr_info("T DisplayPort tone left %d right %d, %d Hz\n", top[0], top[1], ups * 48000 * 4 / (int)size); return; }
	for (p = 1; p <= 8; p++) if (swr[(0x1124 + 0x100 * (p - 1) + 0x40 * bank) / 4] >> 24) ports |= BIT(p);
	for (p = 1; p <= 4; p++) if (amp[2][0x100 * p + (bank ? 0x30 : 0x20)]) own |= BIT(p);
	if ((top[0] || top[1]) && told++ % 4 == 2)
		pr_info("T tone left %d right %d, %d Hz, source %x/%x, volume %d/%d, right path %s, left path %s, master ports %x, amplifier ports %x, gain step %d%s, amplifier %s\n", top[0], top[1], ups * 48000 * 4 / (int)size,
			wsa[0x100 / 4], wsa[0x108 / 4], (s8)wsa[0x414 / 4], (s8)wsa[0x494 / 4], wsa[0x480 / 4] & 0x20 ? "on" : "off", wsa[0x400 / 4] & 0x20 ? "on" : "off", ports, own, amp[2][0x3400 + 0x6d] >> 1 & 31, amp[2][0x3400 + 0x6d] & 1 ? "" : " (dynamic)", lost ? "DOES NOT LISTEN" : amp[2][0x3400 + 0x10] & 1 ? "on" : "off");
}
/* parameters after the command header: instance, parameter, size, error, contents. From the list of joints it follows the way */
static void graph(struct msg *m, u32 op)
{
	u32 *p = m->p + 4, *end = m->p + (m->h.pkt_size - 24) / 4, i, k, n;

	for (; p + 4 <= end; p += 4 + ALIGN(p[2], 8) / 4) {
		if (op == 0x01001000 && p[1] == 0x08001004) {
			for (n = p[4], i = 0; i < n && joins < 64; i++, joins++) { join[joins][0] = p[5 + 4 * i]; join[joins][1] = p[7 + 4 * i]; }
			for (k = 0x6001, i = 0; i < 64 && k != 0x6052; i++) { for (n = joins; n-- > 0 && join[n][0] != k;) ; if ((int)n < 0) break; k = join[n][1]; }
			pr_info("T way of the sound: %s\n", k == 0x6052 ? "whole, from the memory to the loudspeaker part" : "not whole yet");
		}
		if (p[1] == 0x08001005) for (n = p[4], i = 0; i < n; i++) if ((p[5 + i] & ~0x1f) == 0x4000) { runs[p[5 + i] & 0x1f] = op == 0x01001002; pr_info("T graph %x %s\n", p[5 + i], op == 0x01001002 ? "runs" : "off"); }
	}
}
static int which(struct msg *m) { return (m->h.dest_port & 0xfff0) == 0x6010; }	/* 0 loudspeakers, 1 DisplayPort */
static bool takes(struct msg *m)	/* played at the speed of the clock */
{
	int d = which(m); ktime_t t = ktime_get();

	if (!runs[1 + d]) return false;
	if (!runs[d ? 16 : 5]) return (m->h.token & 0xffff) < early;	/* early: at once */
	if (!m->due) { if (ktime_before(next[d], t)) next[d] = ktime_add_ms(t, late_ms); m->due = next[d] = ktime_add_us(next[d], (u64)m->p[3] * 1000000 / 192000); }
	return !ktime_before(t, m->due);
}
static bool comes(struct msg *m)	/* a recorded buffer, at the speed of the clock */
{
	static ktime_t due; ktime_t t = ktime_get();

	if (!runs[3] || !runs[8]) { due = 0; return false; }
	if (!due) due = ktime_add_us(t, (u64)m->p[3] * 1000000 / 192000);
	if (ktime_before(t, due)) return false;
	due = ktime_add_us(due, (u64)m->p[3] * 1000000 / 192000); return true;
}
static bool waiting(u32 op, u32 port)	/* one that came earlier is still waiting: keep the order */
{
	struct msg *k;

	if (op == 0x0400100A || op == 0x0400100B) list_for_each_entry(k, &held, l) if (k->h.opcode == op && k->h.dest_port == port) return true;
	return false;
}
static void again(void) { struct msg *k, *n; list_for_each_entry_safe(k, n, &held, l) { list_del(&k->l); queue_work(wq, &k->w); } }
static void nudge_fn(struct work_struct *w);
static DECLARE_DELAYED_WORK(nudge, nudge_fn);
static void nudge_fn(struct work_struct *w) { again(); queue_delayed_work(wq, &nudge, 1); }
static void msg_fn(struct work_struct *w)
{
	struct msg *m = container_of(w, struct msg, w); u32 op = m->h.opcode, r[16] = {}; int on;

	if ((op == 0x0400100A && !takes(m)) || (op == 0x0400100B && !comes(m)) || (!m->kept && waiting(op, m->h.dest_port))) { m->kept = true; list_add_tail(&m->l, &held); return; }
	if (op == 0x01001000 || op == 0x01001002 || op == 0x01001003 || op == 0x01001004) graph(m, op);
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
	case 0x0400100A:
		if (m->p[2] != 0x1234) pr_info("T WRONG handle %x\n", m->p[2]);
		sound(m->p[0], m->p[3], which(m));
		r[0] = m->p[0]; r[1] = m->p[1]; r[2] = m->p[2]; answer(&m->h, 0x05001004, r, 8); break;
	case 0x0400100B: { static int rec; if (rec++ % 20 == 3) pr_info("T recording: inputs %x %x, volume %d %d\n", va[0x100 / 4], va[0x108 / 4], (s8)va[0x40c / 4], (s8)va[0x48c / 4]); }
		r[0] = 0; r[1] = m->p[0]; r[2] = m->p[1]; r[3] = m->p[2]; r[4] = m->p[3]; answer(&m->h, 0x05001005, r, 15); break;
	case 0x01001003: case 0x01001004: { struct msg *k, *n; /* what waits goes with its graph */
		list_for_each_entry_safe(k, n, &held, l) if (k->h.opcode == 0x0400100A ? !runs[1 + which(k)] : !runs[3]) { list_del(&k->l); kfree(k); } }
		answer(&m->h, GPR_BASIC_RSP_RESULT, r, 2); break;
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

/* the DisplayPort side, with what msm's driver passes to the codec driver */
static int dp_params(struct device *d, void *data, struct hdmi_codec_daifmt *f, struct hdmi_codec_params *p)
{ pr_info("T DisplayPort: %d Hz, %d channels, %d bit\n", p->sample_rate, p->channels, p->sample_width); return 0; }
static void dp_stop(struct device *d, void *data) { pr_info("T DisplayPort: stop\n"); }
static int dp_eld(struct device *d, void *data, uint8_t *buf, size_t len)
{
	static const u8 eld[] = { 0x10, 0, 6, 0, 0, 0x10, 0, 1, [20] = 0x09, 0x07, 0x07 };	/* one entry: PCM, 2 channels, 32 to 48 kHz, 16 to 24 bit */

	memset(buf, 0, len); memcpy(buf, eld, min(len, sizeof(eld))); return 0;
}
static hdmi_codec_plugged_cb plug_fn; static struct device *plug_dev;
static int dp_plugged(struct device *d, void *data, hdmi_codec_plugged_cb fn, struct device *codec) { plug_fn = fn; plug_dev = codec; if (fn) fn(codec, plugged); return 0; }	/* NULL when the codec goes */
static const struct hdmi_codec_ops dp_ops = { .prepare = dp_params, .audio_shutdown = dp_stop, .get_eld = dp_eld, .hook_plugged_cb = dp_plugged };
static struct hdmi_codec_pdata dp_data = { .ops = &dp_ops, .max_i2s_channels = 8, .i2s = 1, .no_i2s_capture = 1 };

static int set_plug(const char *v, const struct kernel_param *k) { int r = param_set_bool(v, k); if (!r && plug_fn) plug_fn(plug_dev, plugged); return r; }
static const struct kernel_param_ops plug_ops = { .set = set_plug, .get = param_get_bool };
module_param_cb(plugged, &plug_ops, &plugged, 0600);
/* the ADSP's audio part goes and comes back, as after a fault */
static int set_pd(const char *v, const struct kernel_param *k)
{ if (*v == '0') { memset(runs, 0, sizeof(runs)); memset(core, 0, sizeof(core)); clock_30c = clock_318 = clock_314 = clock_315 = 0; } if (pdr.status) pdr.status(*v == '0' ? SERVREG_SERVICE_STATE_DOWN : SERVREG_SERVICE_STATE_UP, path, pdr.priv); return 0; }
static const struct kernel_param_ops pd_ops = { .set = set_pd };
module_param_cb(audio, &pd_ops, NULL, 0200);

static int __init fake_init(void)
{
	struct platform_device *dp = of_find_device_by_node(of_find_compatible_node(NULL, NULL, "fake,dp"));

	if (!dp || IS_ERR(platform_device_register_data(&dp->dev, HDMI_CODEC_DRV_NAME, PLATFORM_DEVID_AUTO, &dp_data, sizeof(dp_data)))) return -ENODEV;
	wq = alloc_ordered_workqueue("fake-adsp", 0); queue_delayed_work(wq, &nudge, HZ);
	va[0xc0 / 4] = 2; va[0xc4 / 4] = 0xf; va[0xc8 / 4] = 0x50;	/* version 2.5, as Motorola's files say */
	irq = irq_of_parse_and_map(of_find_node_by_path("/soc@0/soundwire@3250000"), 0); if (!irq) return -EINVAL;
	if (gpio1) { tlmm[0x400] = BIT(9); tlmm[0x401] = BIT(1); }	/* as a start program could leave it */
	rpdev.ops = &dev_ops; strscpy(rpdev.id.name, "adsp_apps");
	rpdev.dev.of_node = of_find_compatible_node(NULL, NULL, "qcom,gpr"); rpdev.dev.release = no_release;
	rpdev.dev.parent = root_device_register("fake-adsp"); if (IS_ERR(rpdev.dev.parent)) return PTR_ERR(rpdev.dev.parent);
	return rpdev.dev.of_node ? rpmsg_register_device(&rpdev) : -ENODEV;
}
module_init(fake_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("simulated ADSP, audio registers, pins, SoundWire and amplifiers");
