// SPDX-License-Identifier: GPL-2.0-only
/*
 * Simulated TMA525B on a simulated I2C bus, after Motorola's driver: reports are
 * queued, a 2 byte read shows the length of the oldest one, a full read removes
 * it, an empty queue reads as 0xFFFF, the interrupt is one edge per report.
 */
#include <linux/crc-itu-t.h>
#include <linux/i2c.h>
#include <linux/interrupt.h>
#include <linux/irq.h>
#include <linux/irq_sim.h>
#include <linux/irqdomain.h>
#include <linux/module.h>
#include <linux/property.h>
#include <linux/unaligned.h>
#include <linux/workqueue.h>

static int autostart = 1; module_param(autostart, int, 0444);	/* starts the application itself */
static int legacy; module_param(legacy, int, 0444);		/* empty buffer 0x0002 */
static int stale; module_param(stale, int, 0444);		/* a report waits before the driver comes */
static int flip; module_param(flip, int, 0444);			/* both axes turned */
static int quiet; module_param(quiet, int, 0444);		/* no reset report, application running */
static int buttons; module_param(buttons, int, 0444);

struct rep { int n; u8 d[80]; };
static struct rep q[16];
static int head, tail, app, irq, bad;
static DEFINE_SPINLOCK(lock);
static struct i2c_client *client;

static void push(const u8 *d, int n)
{
	unsigned long f;

	spin_lock_irqsave(&lock, f);
	memcpy(q[head & 15].d, d, n); q[head & 15].n = n; head++;
	spin_unlock_irqrestore(&lock, f);
	irq_set_irqchip_state(irq, IRQCHIP_STATE_PENDING, true);
}

static void start_app(struct work_struct *w) { if (!app) { app = 1; push((u8[]){ 0, 0 }, 2); } }
static DECLARE_DELAYED_WORK(start_work, start_app);

static void command(const u8 *b, int n)
{
	u8 r[80] = {};

	if (n == 2 && b[0] == 1 && !b[1]) {			/* HID descriptor */
		r[0] = 32; r[2] = app ? 0xF7 : 0xFF; put_unaligned_le16(0x100, r + 4);
		push(r, 32);
	} else if (n > 6 && b[0] == 4 && b[4] == 0x2F && b[6] == 2 && app) {	/* system information */
		r[0] = 51; r[2] = 0x1F; r[4] = 0x82; r[5] = 1; r[6] = 11; r[9] = 4; r[10] = 2;
		put_unaligned_le16(0x1234, r + 15);
		put_unaligned_le16(5500, r + 35); put_unaligned_le16(3940, r + 37);
		put_unaligned_le16(800, r + 39); put_unaligned_le16(573, r + 41); put_unaligned_le16(255, r + 43);
		r[48] = buttons; r[50] = 10;
		push(r, 51);
	} else if (n > 7 && b[0] == 4 && b[4] == 0x40 && b[7] == 0x3B && !app &&
		   get_unaligned_le16(b + 10) == crc_itu_t(0xFFFF, b + 6, 4)) {
		app = 1; push(r, 2);
	} else {
		bad++; pr_info("fake: command ignored (%d bytes, app %d)\n", n, app);
	}
}

static int xfer(struct i2c_adapter *a, struct i2c_msg *m, int num)
{
	unsigned long f;

	for (int i = 0; i < num; i++) {
		if (m[i].addr != 0x24)
			return -ENXIO;
		if (!(m[i].flags & I2C_M_RD)) {
			if (m[i].len > 1)
				command(m[i].buf, m[i].len);
			continue;
		}
		memset(m[i].buf, 0xFF, m[i].len);
		spin_lock_irqsave(&lock, f);
		if (head == tail) {
			if (legacy) { m[i].buf[0] = 2; m[i].buf[1] = 0; }
		} else {
			struct rep *r = &q[tail & 15];

			memcpy(m[i].buf, r->d, min_t(int, m[i].len, r->n));
			if (m[i].len >= r->n)
				tail++;
		}
		spin_unlock_irqrestore(&lock, f);
	}
	return num;
}

static u32 func(struct i2c_adapter *a) { return I2C_FUNC_I2C | I2C_FUNC_SMBUS_EMUL; }
static const struct i2c_algorithm algo = { .xfer = xfer, .functionality = func };
static struct i2c_adapter adap = { .owner = THIS_MODULE, .name = "fake", .algo = &algo };

/* "id,x,y,event,type" separated by spaces, or "none" */
static int set_touch(const char *v, const struct kernel_param *p)
{
	u8 r[80] = { 0, 0, 1 };
	int id, x, y, e, t, used, n = 0;

	while (sscanf(v, " %d,%d,%d,%d,%d%n", &id, &x, &y, &e, &t, &used) == 5) {
		u8 *c = r + 7 + 10 * n++;

		c[0] = t; c[1] = id | e << 5; put_unaligned_le16(x, c + 2); put_unaligned_le16(y, c + 4);
		c[6] = 60; c[7] = 5; c[8] = 4; v += used;
	}
	r[5] = n; put_unaligned_le16(7 + 10 * n, r);
	push(r, 7 + 10 * n);
	return 0;
}
module_param_call(touch, set_touch, NULL, NULL, 0200);

static const struct property_entry props[] = { PROPERTY_ENTRY_BOOL("touchscreen-inverted-x"),
	PROPERTY_ENTRY_BOOL("touchscreen-inverted-y"), { } };
static const struct software_node node = { .properties = props };

static int __init fake_init(void)
{
	struct irq_domain *d = irq_domain_create_sim(NULL, 1);
	struct i2c_board_info bi = { I2C_BOARD_INFO("cyttsp5", 0x24) };

	irq = irq_create_mapping(d, 0);
	irq_set_irq_type(irq, IRQ_TYPE_EDGE_FALLING);
	if (quiet)
		app = 1;
	else
		push((u8[]){ 0, 0 }, 2);
	if (stale)
		push((u8[]){ 5, 0, 0xF0, 0, 0 }, 5);
	if (autostart && !quiet)
		schedule_delayed_work(&start_work, msecs_to_jiffies(autostart > 1 ? autostart : 60));
	i2c_add_adapter(&adap);
	bi.irq = irq;
	if (flip)
		bi.swnode = &node;
	client = i2c_new_client_device(&adap, &bi);
	return PTR_ERR_OR_ZERO(client);
}
module_init(fake_init);
MODULE_DESCRIPTION("Simulated TMA525B, test only");
MODULE_LICENSE("GPL");
