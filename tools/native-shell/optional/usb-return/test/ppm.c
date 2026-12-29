// SPDX-License-Identifier: GPL-2.0-only
/*
 * A pretended power firmware (PPM) and USB controller for the emulator. The kernel's own connector driver talks to it.
 * /sys/module/ppm/parameters/plug takes "connected type flags change late notify":
 *   change: bits that the firmware sets, late: type that it finds between our reading and our acknowledgment,
 *   notify 0: it sends no message at all. "role" shows what the controller was last told: 0 none, 1 host, 2 device.
 */
#include <linux/module.h>
#include <linux/platform_device.h>
#include <linux/property.h>
#include <linux/usb/role.h>
#include "ucsi.h"

static struct platform_device *pdev;
static struct ucsi *u;
static struct usb_role_switch *sw;
static DEFINE_SPINLOCK(lock);
static u32 cci, change;
static u64 st, late;
static u8 in[32];
static int role = -1, sets;
module_param(role, int, 0444);
module_param(sets, int, 0444);
/* 1: an acknowledgment clears what has changed since the reading as well. 0: such a change is reported again */
static int forgets = 1;
module_param(forgets, int, 0644);

static void tell(struct work_struct *w) { u32 c = READ_ONCE(cci); if (u) ucsi_notify_common(u, c); }
static DECLARE_DELAYED_WORK(work, tell);
static u64 status(u32 conn, u32 type, u32 flags) { return conn ? (u64)BIT(19) | 1 << 16 | (u64)flags << 21 | (u64)type << 29 : 0; }

static int control(struct ucsi *ucsi, u64 c)
{
	unsigned long f; static u32 seen; u32 len = 0; u64 v;

	spin_lock_irqsave(&lock, f); memset(in, 0, sizeof(in)); cci = UCSI_CCI_COMMAND_COMPLETE;
	switch (c & 0xff) {
	case UCSI_PPM_RESET: cci = UCSI_CCI_RESET_COMPLETE; spin_unlock_irqrestore(&lock, f); return 0;
	case UCSI_ACK_CC_CI:
		cci = UCSI_CCI_ACK_COMPLETE;
		if (c & UCSI_ACK_CONNECTOR_CHANGE) change = forgets ? 0 : change & ~seen;
		break;
	case UCSI_GET_CAPABILITY: ((struct ucsi_capability *)in)->num_connectors = 1; len = 16; break;
	case UCSI_GET_CONNECTOR_CAPABILITY: in[0] = 0x24; in[1] = 3; len = 2; break;
	case UCSI_GET_CONNECTOR_STATUS:
		v = st | change; memcpy(in, &v, 8); len = 9; seen = change;
		if (late) { st = late; late = 0; change |= UCSI_CONSTAT_PARTNER_CHANGE; }
		break;
	}
	cci |= len << 8; if (change) cci |= 1 << 1;
	spin_unlock_irqrestore(&lock, f); mod_delayed_work(system_wq, &work, msecs_to_jiffies(2)); return 0;
}
static int version(struct ucsi *ucsi, u16 *v) { *v = UCSI_VERSION_1_0; return 0; }
static int rcci(struct ucsi *ucsi, u32 *c) { *c = READ_ONCE(cci); return 0; }
static int msg(struct ucsi *ucsi, void *v, size_t n) { memcpy(v, in, min(n, sizeof(in))); return 0; }
static const struct ucsi_operations ops = { .read_version = version, .read_cci = rcci, .poll_cci = rcci, .read_message_in = msg, .sync_control = ucsi_sync_control_common, .async_control = control };

static int plug(const char *b, const struct kernel_param *kp)
{
	u32 c, t, fl, ch, l, n; unsigned long f;

	if (sscanf(b, "%u %u %x %x %u %u", &c, &t, &fl, &ch, &l, &n) != 6) return -EINVAL;
	spin_lock_irqsave(&lock, f); st = status(c, t, fl); late = l ? status(1, l, fl) : 0; change |= ch; if (ch) cci |= 1 << 1; spin_unlock_irqrestore(&lock, f);
	if (n && ch) mod_delayed_work(system_wq, &work, 0);
	return 0;
}
module_param_call(plug, plug, NULL, NULL, 0200);

static int set(struct usb_role_switch *s, enum usb_role r) { role = r; sets++; pr_info("ppm: controller told: %s\n", usb_role_string(r)); return 0; }
static const struct software_node top = { .name = "ppm-glink" }, ctl = { .name = "ppm-usb" };
static const struct property_entry prop[] = { PROPERTY_ENTRY_REF("usb-role-switch", &ctl), { } };
static const struct software_node con = { .name = "connector", .parent = &top, .properties = prop };
static const struct software_node *nodes[] = { &top, &ctl, &con, NULL };

static char *first; module_param(first, charp, 0444);	/* what is plugged in when the driver starts */
static int probe(struct platform_device *p)
{
	struct usb_role_switch_desc d = { .set = set, .name = "ppm-usb", .fwnode = software_node_fwnode(&ctl) };

	sw = usb_role_switch_register(&p->dev, &d); if (IS_ERR(sw)) return PTR_ERR(sw);
	if (first) plug(first, NULL);
	u = ucsi_create(&p->dev, &ops); if (IS_ERR(u)) return PTR_ERR(u);
	u->quirks = UCSI_DELAY_DEVICE_PDOS;
	return ucsi_register(u);
}
static struct platform_driver drv = { .probe = probe, .driver.name = "ppm" };
static int __init start(void)
{
	int r = software_node_register_node_group(nodes) ?: platform_driver_register(&drv);

	if (r) return r;
	pdev = platform_device_alloc("ppm", -1); device_add_software_node(&pdev->dev, &top); return platform_device_add(pdev);
}
module_init(start);
MODULE_DESCRIPTION("Pretended PPM for the emulator");
MODULE_LICENSE("GPL");
