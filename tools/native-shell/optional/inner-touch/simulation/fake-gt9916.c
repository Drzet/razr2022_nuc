// SPDX-License-Identifier: GPL-2.0-only
/*
 * Simulated GT9916 on a simulated I2C bus, after Motorola's goodix_berlin_mmi:
 * 32 bit big endian addresses, version at 0x10014, chip information at 0x10070
 * with the address of the touch data, one interrupt edge per report, and no new
 * report until the driver has written 0 to the status byte.
 */
#include <linux/i2c.h>
#include <linux/interrupt.h>
#include <linux/irq.h>
#include <linux/irq_sim.h>
#include <linux/irqdomain.h>
#include <linux/module.h>
#include <linux/property.h>
#include <linux/regulator/machine.h>
#include <linux/unaligned.h>

#define BASE	0x10000
#define VERSION	0x14
#define INFO	0x70
#define TOUCH	0x308

static int refuse; module_param(refuse, int, 0444);	/* transfers refused after power-on */
static int damaged; module_param(damaged, int, 0444);	/* wrong checksum in the chip information */
static int mm = 1; module_param(mm, int, 0444);		/* panel size given */
static int lost; module_param(lost, int, 0444);		/* reports that found the last one unread */

static u8 mem[0x1000];
static DEFINE_SPINLOCK(lock);
static struct i2c_client *client;
static int irq;

static void sum(u8 *b, int n)
{
	u16 s = 0;

	for (int i = 0; i < n; i++)
		s += b[i];
	put_unaligned_le16(s, b + n);
}

static void __init fill(void)
{
	u8 *v = mem + VERSION, *c = mem + INFO, *p;

	memcpy(v, "9916R\0", 6);
	memcpy(v + 10, "9916R\0\0", 8);
	v[18] = 1; v[19] = 2; v[20] = 3; v[21] = 4; v[23] = 5;
	sum(v, 26);

	put_unaligned_le32(0x12345678, c + 6); c[10] = 7;	/* configuration */
	p = c + 2 + 16 + 10;
	*p++ = 17; *p++ = 38; *p++ = 0; *p++ = 0;
	for (int i = 0; i < 5; i++) {				/* five lists of different length */
		*p++ = i;
		p += 2 * i;
	}
	put_unaligned_le32(BASE + TOUCH, p + 44);
	p += 114;
	put_unaligned_le16(p + 2 - c, c);
	sum(c, p - c);
	if (damaged)
		*p ^= 1;
}

static int xfer(struct i2c_adapter *a, struct i2c_msg *m, int num)
{
	static u32 at;
	unsigned long f;

	if (m[0].addr != 0x5d)
		return -ENXIO;
	if (refuse > 0) {
		refuse--;
		return -ENXIO;
	}
	spin_lock_irqsave(&lock, f);
	for (int i = 0; i < num; i++) {
		int n = m[i].len;
		u8 *b = m[i].buf;

		if (!(m[i].flags & I2C_M_RD)) {
			at = get_unaligned_be32(b) - BASE;
			b += 4; n -= 4;
			if (n > 0 && at + n <= sizeof(mem))
				memcpy(mem + at, b, n);
		} else if (at + n <= sizeof(mem)) {
			memcpy(b, mem + at, n);
		} else {
			memset(b, 0xff, n);
		}
	}
	spin_unlock_irqrestore(&lock, f);
	return num;
}

static u32 func(struct i2c_adapter *a) { return I2C_FUNC_I2C | I2C_FUNC_SMBUS_EMUL; }
static const struct i2c_algorithm algo = { .xfer = xfer, .functionality = func };
static struct i2c_adapter adap = { .owner = THIS_MODULE, .name = "fake", .algo = &algo };

/* "id,x,y" separated by spaces, or "none" */
static int set_touch(const char *v, const struct kernel_param *p)
{
	u8 r[8 + 80 + 2] = { 0x80 };
	int id, x, y, used, n = 0;
	unsigned long f;

	while (n < 10 && sscanf(v, " %d,%d,%d%n", &id, &x, &y, &used) == 3) {
		u8 *c = r + 8 + 8 * n++;

		c[0] = id << 4; put_unaligned_le16(x, c + 2); put_unaligned_le16(y, c + 4);
		put_unaligned_le16(20, c + 6); v += used;
	}
	r[2] = n;
	sum(r, 6);
	sum(r + 8, 8 * n);
	spin_lock_irqsave(&lock, f);
	if (mem[TOUCH])
		lost++;
	memcpy(mem + TOUCH, r, sizeof(r));
	spin_unlock_irqrestore(&lock, f);
	irq_set_irqchip_state(irq, IRQCHIP_STATE_PENDING, true);
	return 0;
}
module_param_call(touch, set_touch, NULL, NULL, 0200);

static const struct property_entry props[] = {
	PROPERTY_ENTRY_U32("touchscreen-size-x", 8640), PROPERTY_ENTRY_U32("touchscreen-size-y", 19200),
	PROPERTY_ENTRY_U32("touchscreen-x-mm", 69), PROPERTY_ENTRY_U32("touchscreen-y-mm", 154), { } };
static const struct software_node node = { .properties = props };
static const struct software_node node_no_mm = { .properties = (const struct property_entry[]) {
	PROPERTY_ENTRY_U32("touchscreen-size-x", 8640), PROPERTY_ENTRY_U32("touchscreen-size-y", 19200), { } } };

static int __init fake_init(void)
{
	struct irq_domain *d = irq_domain_create_sim(NULL, 1);
	struct i2c_board_info bi = { I2C_BOARD_INFO("gt9916", 0x5d) };

	regulator_has_full_constraints();	/* no supplies here: use dummies */
	fill();
	irq = irq_create_mapping(d, 0);
	irq_set_irq_type(irq, IRQ_TYPE_EDGE_FALLING);
	i2c_add_adapter(&adap);
	bi.irq = irq;
	bi.swnode = mm ? &node : &node_no_mm;
	client = i2c_new_client_device(&adap, &bi);
	return PTR_ERR_OR_ZERO(client);
}
module_init(fake_init);
MODULE_DESCRIPTION("Simulated GT9916, test only");
MODULE_LICENSE("GPL");
