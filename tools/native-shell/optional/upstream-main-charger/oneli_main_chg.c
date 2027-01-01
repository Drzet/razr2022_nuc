// SPDX-License-Identifier: GPL-2.0-only
/*
 * Main-pack Oneli charging policy (#217), source for coordinator review.
 * upstream with OpenAI assistance. Derived from reviewed GLINK diagnostic
 * and Motorola Mobility LLC qti_glink_charger/mmi_charger public GPL-2.0
 * source (2021/2020 copyright, e9dd9c32c69e). See README.
 */
#include <linux/build_bug.h>
#include <linux/completion.h>
#include <linux/device.h>
#include <linux/errno.h>
#include <linux/err.h>
#include <linux/jiffies.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/slab.h>
#include <linux/spinlock.h>
#include <linux/string.h>
#include <linux/utsname.h>
#include <linux/workqueue.h>
#include <linux/power_supply.h>
#include <linux/sysfs.h>
#include <linux/soc/qcom/pdr.h>
#include <linux/soc/qcom/pmic_glink.h>

#define DIAG_NAME "oneli-main-chg"
#define OEM_OWNER 32782U
#define OEM_GET 0x10000U
#define OEM_WRITE 0x10001U
#define OEM_WORDS 16
#define BATT_INFO 0U
#define BATT_WORDS 10
#define BATT_SIZE (BATT_WORDS * sizeof(__le32))
#define HEARTBEAT_MS 10000
#define HEARTBEAT_IDLE_MS 100000
#define PROFILE_INFO 2U
#define PROFILE_WORDS 9
#define FCC_MAX_MA 4000U
#define FCC_INPUT_MAX_MA 4787U
#define REPLY_TIMEOUT_MS 5000

struct oem_write_req {
	struct pmic_glink_hdr hdr;
	__le32 property;
	__le32 words[OEM_WORDS];
	__le32 data_size;
};

struct oem_write_ack {
	struct pmic_glink_hdr hdr;
	__le32 ret_code;
};

struct oem_get_req {
	struct pmic_glink_hdr hdr;
	__le32 property;
	__le32 data_size;
};

struct oem_get_reply {
	struct pmic_glink_hdr hdr;
	__le32 property;
	__le32 words[OEM_WORDS];
	__le32 data_size;
};

/* Qualcomm's battery channel, where stock's thermal limit goes
 * (qti_battery_charger.c, __battery_psy_set_charge_current).
 */
#define BC_OWNER PMIC_GLINK_OWNER_BATTMGR
#define BC_BATT_GET 0x30U
#define BC_BATT_SET 0x31U
#define BC_CHG_CTRL_LIM 10U
#define BC_CHG_CTRL_LIM_MAX 11U /* stock's thermal level 0, no limit */

/* A computer port, usb_psy_set_icl of the same file. */
#define BC_USB_GET 0x32U
#define BC_USB_SET 0x33U
#define BC_USB_INPUT_LIM 5U
#define BC_USB_ADAP_TYPE 7U
#define USB_LIMIT_MAX_MA 900U

struct bc_req {
	struct pmic_glink_hdr hdr;
	__le32 battery;
	__le32 property;
	__le32 value;
};

struct bc_reply {
	struct pmic_glink_hdr hdr;
	__le32 property;
	__le32 value;
	__le32 result;
};

static_assert(sizeof(struct bc_req) == 24);
static_assert(sizeof(struct bc_reply) == 24);
static_assert(sizeof(struct oem_write_req) == 84);
static_assert(sizeof(struct oem_write_ack) == 16);
static_assert(sizeof(struct oem_get_req) == 20);
static_assert(sizeof(struct oem_get_reply) == 84);
static_assert(BATT_SIZE == 40);
static_assert(PROFILE_WORDS * sizeof(__le32) == 36);

/* Property IDs from the public qti_glink_charger.h enum. */
enum prop {
	FV = 4, FCC = 5, ITERM = 6, FG_ITERM = 7,
	BC = 8, QC = 9, PD = 10, WLS = 11, DISABLE = 13,
	PROP_COUNT = 14,
};

/* Normal main path has no temperature-zone table. */
enum temp_zone { NORMAL, COLD, HOT };
struct charger {
	struct pmic_glink_client *client;
	struct delayed_work heartbeat;
	struct work_struct presence_work;
	struct notifier_block supply_nb;
	struct completion reply;
	spinlock_t lock; /* callback/transport state, not policy */
	bool online, stopping, waiting, blocked;
	u32 epoch, expected_opcode, kick_seq;
	bool usb_known, usb_online, wls_known, wls_online;
	int response;
	u32 result[BATT_WORDS];
	u32 ack;
	u32 data_size;

	/* Policy fields: worker only, then remove after cancel_work_sync. */
	u32 cache_epoch, cache[PROP_COUNT];
	bool valid[PROP_COUNT], have_batt, disabled_by_us, introduced, profile_sent;
	bool have_log;
	s32 last_log[4];
	s32 batt[BATT_WORDS];
	enum temp_zone zone;
	struct pmic_glink_client *bc;
	struct completion bc_reply;
	u32 bc_opcode, bc_property; /* the answer we wait for */
	u32 bc_result, bc_value;
	u32 bc_max_ua; /* worker only, 0: not read yet */
	u32 bc_sent_ua; /* worker only, 0: nothing sent in this epoch */
	bool bc_lowered;
	/* Under lock. The request ends with the cable, each write is a new one. */
	u32 usb_limit_ma, usb_seq; /* 0: no computer port */
	u32 usb_sent_seq; /* worker only, 0: nothing sent */
	u32 fcc_limit_ma; /* 0: no limit; single atomic read/write from heat-service sysfs */
};

static struct platform_device *diag_device;

/* What the bootloader says about this phone, stock reads it from there too.
 * /proc/bootconfig is not open to a module, charge-heat hands it over.
 */
static char *radio = "";
module_param(radio, charp, 0444);
MODULE_PARM_DESC(radio, "androidboot.radio");
static char *hwrev = "";
module_param(hwrev, charp, 0444);
MODULE_PARM_DESC(hwrev, "androidboot.hwrev");

static void finish_locked(struct charger *c, int result)
{
	c->waiting = false;
	c->response = result;
	complete(&c->reply);
}

static void charger_rx(const void *data, size_t len, void *priv)
{
	const struct pmic_glink_hdr *hdr = data;
	const struct oem_write_ack *ack = data;
	const struct oem_get_reply *r = data;
	struct charger *c = priv;
	unsigned long flags;
	unsigned int i;

	spin_lock_irqsave(&c->lock, flags);
	if (!c->waiting || !c->online ||
	    len < sizeof(*hdr) ||
	    le32_to_cpu(hdr->owner) != OEM_OWNER ||
	    le32_to_cpu(hdr->opcode) != c->expected_opcode)
		goto out;

	/* WRITE ACK is 16 bytes, no property echo. GET is 84 bytes. */
	if (c->expected_opcode == OEM_WRITE) {
		if (len != sizeof(*ack)) {
			finish_locked(c, -EBADMSG);
			goto out;
		}
		c->ack = le32_to_cpu(ack->ret_code);
		finish_locked(c, c->ack ? -EREMOTEIO : 0);
		goto out;
	}
	if (c->expected_opcode != OEM_GET || len != sizeof(*r)) {
		finish_locked(c, -EBADMSG);
		goto out;
	}
	c->data_size = le32_to_cpu(r->data_size);
	if (c->data_size != BATT_SIZE) {
		/* A complete response, but no valid battery_info. */
		finish_locked(c, -ENODATA);
		goto out;
	}
	for (i = 0; i < BATT_WORDS; i++)
		c->result[i] = le32_to_cpu(r->words[i]);
	finish_locked(c, 0);
out:
	spin_unlock_irqrestore(&c->lock, flags);
}

static void charger_pdr(void *priv, int state)
{
	struct charger *c = priv;
	unsigned long flags;
	bool up = state == SERVREG_SERVICE_STATE_UP;

	spin_lock_irqsave(&c->lock, flags);
	if (c->online != up) {
		c->epoch++;
		c->online = up;
		c->blocked = false;
		if (c->waiting)
			finish_locked(c, -ENOTCONN);
		if (up && !c->stopping) {
			c->kick_seq++;
			schedule_work(&c->presence_work);
			mod_delayed_work(system_wq, &c->heartbeat, 0);
		}
	}
	spin_unlock_irqrestore(&c->lock, flags);
}

static void bc_rx(const void *data, size_t len, void *priv)
{
	const struct bc_reply *r = data;
	struct charger *c = priv;

	/* The native battery driver is a second client here and sees it too. */
	if (len != sizeof(*r) ||
	    le32_to_cpu(r->hdr.opcode) != READ_ONCE(c->bc_opcode) ||
	    le32_to_cpu(r->property) != READ_ONCE(c->bc_property))
		return;
	WRITE_ONCE(c->bc_value, le32_to_cpu(r->value));
	WRITE_ONCE(c->bc_result, le32_to_cpu(r->result));
	complete(&c->bc_reply);
}

static void bc_pdr(void *priv, int state)
{
	/* charger_pdr sees the same service. */
}

static int bc_exchange(struct charger *c, u32 opcode, u32 property, u32 value)
{
	struct bc_req req = {
		.hdr = {
			.owner = cpu_to_le32(BC_OWNER),
			.type = cpu_to_le32(PMIC_GLINK_REQ_RESP),
			.opcode = cpu_to_le32(opcode),
		},
		.property = cpu_to_le32(property),
		.value = cpu_to_le32(value),
	};
	int ret;

	WRITE_ONCE(c->bc_opcode, opcode);
	WRITE_ONCE(c->bc_property, property);
	reinit_completion(&c->bc_reply);
	ret = pmic_glink_send(c->bc, &req, sizeof(req));
	if (!ret && !wait_for_completion_timeout(&c->bc_reply,
						 msecs_to_jiffies(REPLY_TIMEOUT_MS)))
		ret = -ETIMEDOUT;
	return ret;
}

/* ua 0: no limit, the maximum the firmware gives, as stock's level 0. */
static void set_thermal_limit(struct charger *c, u32 ua)
{
	int ret;

	if (!c->bc_max_ua) {
		ret = bc_exchange(c, BC_BATT_GET, BC_CHG_CTRL_LIM_MAX, 0);
		if (!ret && !READ_ONCE(c->bc_result))
			c->bc_max_ua = READ_ONCE(c->bc_value);
		pr_info(DIAG_NAME ": without a thermal limit %u uA: %d\n", c->bc_max_ua, ret);
	}
	if (!ua)
		ua = c->bc_max_ua;
	/* Stock sends nothing until a limit is set for the first time. */
	if (!ua || ua == c->bc_sent_ua || (ua == c->bc_max_ua && !c->bc_lowered))
		return;
	c->bc_sent_ua = 0;
	c->bc_lowered = true;
	ret = bc_exchange(c, BC_BATT_SET, BC_CHG_CTRL_LIM, ua);
	if (ret) {
		pr_err(DIAG_NAME ": thermal limit %u uA: no answer %d\n", ua, ret);
		return;
	}
	pr_info(DIAG_NAME ": thermal limit %u uA: result %u\n", ua, READ_ONCE(c->bc_result));
	if (!READ_ONCE(c->bc_result)) {
		c->bc_sent_ua = ua;
		c->bc_lowered = ua != c->bc_max_ua;
	}
}

/*
 * One outstanding request. No property or nonce in the write ACK, and
 * actual GET replies have property=0. Only a complete reply lets us
 * proceed. An unresolved exchange ends the round; the next heartbeat sends
 * again what is not in the cache, as stock does.
 */
static int exchange(struct charger *c, void *request, size_t len, u32 opcode,
		    u32 epoch, bool unloading, u32 *reply)
{
	unsigned long flags;
	int ret;

	spin_lock_irqsave(&c->lock, flags);
	if (!c->online || c->epoch != epoch || c->blocked ||
	    (c->stopping && !unloading)) {
		spin_unlock_irqrestore(&c->lock, flags);
		return -ENOTCONN;
	}
	reinit_completion(&c->reply);
	c->waiting = true;
	c->expected_opcode = opcode;
	c->response = -ETIMEDOUT;
	c->ack = 0;
	c->data_size = 0;
	spin_unlock_irqrestore(&c->lock, flags);

	ret = pmic_glink_send(c->client, request, len);
	if (!ret)
		wait_for_completion_timeout(&c->reply, msecs_to_jiffies(REPLY_TIMEOUT_MS));

	spin_lock_irqsave(&c->lock, flags);
	c->waiting = false;
	if (c->epoch != epoch || !c->online) {
		ret = -ENOTCONN;
	} else {
		/* A transport error may still have reached the remote service. */
		if (ret) {
			c->blocked = true;
		} else {
			ret = c->response;
			if (ret == -ETIMEDOUT || ret == -EBADMSG)
				c->blocked = true;
		}
		if (!ret && opcode == OEM_GET)
			memcpy(reply, c->result, BATT_SIZE);
	}
	spin_unlock_irqrestore(&c->lock, flags);
	return ret;
}

static int read_battery(struct charger *c, u32 epoch)
{
	struct oem_get_req req = {
		.hdr = {
			.owner = cpu_to_le32(OEM_OWNER),
			.type = cpu_to_le32(PMIC_GLINK_REQ_RESP),
			.opcode = cpu_to_le32(OEM_GET),
		},
		.property = cpu_to_le32(BATT_INFO),
		.data_size = cpu_to_le32(BATT_SIZE),
	};
	u32 result[BATT_WORDS];
	unsigned int i;
	int ret;

	ret = exchange(c, &req, sizeof(req), OEM_GET, epoch, false, result);
	if (ret) {
		pr_warn(DIAG_NAME ": BATT_INFO unavailable %d; last valid reading retained\n", ret);
		return ret;
	}

	for (i = 0; i < BATT_WORDS; i++)
		c->batt[i] = (s32)result[i];
	c->have_batt = true;
	/* Only the requested changes, whole degrees as in stock's conversion. */
	if (!c->have_log || c->last_log[0] != c->batt[3] / 100 ||
	    c->last_log[1] != c->batt[8] || c->last_log[2] != c->batt[9] ||
	    c->last_log[3] != c->batt[4]) {
		pr_info(DIAG_NAME ": BATT_INFO temp_c=%d fv_uv=%d fcc_ua=%d status=%d\n",
			c->batt[3] / 100, c->batt[8], c->batt[9], c->batt[4]);
		c->last_log[0] = c->batt[3] / 100;
		c->last_log[1] = c->batt[8];
		c->last_log[2] = c->batt[9];
		c->last_log[3] = c->batt[4];
		c->have_log = true;
	}
	return 0;
}

static int write_value(struct charger *c, enum prop id, u32 value,
		       u32 epoch, bool unloading)
{
	struct oem_write_req req = {};
	int ret;

	req.hdr.owner = cpu_to_le32(OEM_OWNER);
	req.hdr.type = cpu_to_le32(PMIC_GLINK_REQ_RESP);
	req.hdr.opcode = cpu_to_le32(OEM_WRITE);
	req.property = cpu_to_le32(id);
	req.words[0] = cpu_to_le32(value);
	req.data_size = cpu_to_le32(sizeof(__le32));

	ret = exchange(c, &req, sizeof(req), OEM_WRITE, epoch, unloading, NULL);
	if (ret) {
		pr_err(DIAG_NAME ": property %u value %u failed %d; acknowledgement unresolved or rejected\n",
		       id, value, ret);
		return ret;
	}
	pr_info(DIAG_NAME ": property %u value %u acknowledged (in order)\n", id, value);
	if (id == DISABLE)
		c->disabled_by_us = !!value;
	return 0;
}

static void unblock(struct charger *c)
{
	unsigned long flags;

	spin_lock_irqsave(&c->lock, flags);
	c->blocked = false;
	spin_unlock_irqrestore(&c->lock, flags);
}

/* The two values of the bootloader, both readable. */
static bool boot_values(void)
{
	u16 rev;

	return *radio && !kstrtou16(hwrev, 16, &rev);
}

/* mmi_get_sku_type and its table, the order of the comparisons counts */
static u32 sku_type(void)
{
	static const struct { const char *name; size_t len; u32 type; } sku[] = {
		{ "PRC", 3, 1 }, { "ROW", 3, 2 }, { "NA", 2, 3 }, { "VZW", 3, 4 },
		{ "JPN", 3, 5 }, { "ITA", 3, 6 }, { "NAE", 3, 7 }, { "SUPERSET", 8, 8 },
	};
	unsigned int i;

	for (i = 0; i < ARRAY_SIZE(sku); i++)
		if (!strncmp(sku[i].name, radio, sku[i].len))
			return sku[i].type;
	return 0;
}

/* qti_charger_init before the profile: once, and in this order. */
static int write_introduction(struct charger *c, u32 epoch)
{
	u16 rev = 0;
	const struct { u32 property, value, size; bool must; } hello[] = {
		{ 15, 0, 4, true },		/* OEM_PROP_FACTORY_MODE */
		{ 16, 0, 4, true },		/* OEM_PROP_FACTORY_VERSION */
		{ 41, sku_type(), 1, false },	/* OEM_PROP_SKU_TYPE, u8 */
		{ 42, kstrtou16(hwrev, 16, &rev) ? 0 : rev, 2, false },	/* OEM_PROP_HW_REVISION, u16 */
	};
	unsigned int i;
	int ret;

	if (c->introduced)
		return 0;
	for (i = 0; i < ARRAY_SIZE(hello); i++) {
		struct oem_write_req req = {
			.hdr = {
				.owner = cpu_to_le32(OEM_OWNER),
				.type = cpu_to_le32(PMIC_GLINK_REQ_RESP),
				.opcode = cpu_to_le32(OEM_WRITE),
			},
			.property = cpu_to_le32(hello[i].property),
			.words[0] = cpu_to_le32(hello[i].value),
			.data_size = cpu_to_le32(hello[i].size),
		};

		ret = exchange(c, &req, sizeof(req), OEM_WRITE, epoch, false, NULL);
		pr_info(DIAG_NAME ": introduction property %u value %#x: %d\n",
			hello[i].property, hello[i].value, ret);
		if (ret && (hello[i].must || ret == -ENOTCONN))
			return ret;
		/* Stock only logs it when one of the last two fails, and goes on. */
		if (ret)
			unblock(c);
	}
	c->introduced = true;
	return 0;
}

/* qti_charger_write_profile sends this even when no profile-data exists. */
static int write_profile(struct charger *c, u32 epoch)
{
	struct oem_write_req req = {};
	static const u32 words[PROFILE_WORDS] = {
		350000, 300000, 4400000, 4000000, 0, 4000000, 16, 0, 107000,
	};
	unsigned int i;
	int ret;

	if (c->profile_sent)
		return 0;
	req.hdr.owner = cpu_to_le32(OEM_OWNER);
	req.hdr.type = cpu_to_le32(PMIC_GLINK_REQ_RESP);
	req.hdr.opcode = cpu_to_le32(OEM_WRITE);
	req.property = cpu_to_le32(PROFILE_INFO);
	req.data_size = cpu_to_le32(sizeof(words));
	for (i = 0; i < PROFILE_WORDS; i++)
		req.words[i] = cpu_to_le32(words[i]);

	ret = exchange(c, &req, sizeof(req), OEM_WRITE, epoch, false, NULL);
	if (!ret) {
		c->profile_sent = true;
		pr_info(DIAG_NAME ": main charger profile 107000 acknowledged\n");
	} else {
		pr_err(DIAG_NAME ": main charger profile failed %d\n", ret);
	}
	return ret;
}

static int changed(struct charger *c, enum prop id, u32 value, u32 epoch)
{
	int ret;

	if (c->valid[id] && c->cache[id] == value)
		return 0;
	ret = write_value(c, id, value, epoch, false);
	/* Without an answer the firmware may hold either value: send it again. */
	c->valid[id] = !ret;
	if (!ret)
		c->cache[id] = value;
	/* A complete refusal is resolved; stock continues its other writes. */
	return ret == -EREMOTEIO ? 0 : ret;
}

static void reset_cache(struct charger *c, u32 epoch)
{
	memset(c->valid, 0, sizeof(c->valid));
	/* Stock starts with charging_disable false and sends only on change.
	 * Do not clear a pre-existing remote disable on the first heartbeat.
	 * A disable we previously acknowledged is explicitly replayed/cleared.
	 */
	c->valid[DISABLE] = !c->disabled_by_us;
	c->cache[DISABLE] = 0;
	c->cache_epoch = epoch;
	c->bc_sent_ua = 0;
	c->usb_sent_seq = 0;
}

static enum temp_zone oneli_next_zone(enum temp_zone prev, s32 temp)
{
	temp /= 100; /* whole degrees, as stock */
	if (temp >= 60)
		return HOT;
	if (temp < -20)
		return COLD;
	if (prev == HOT && temp > 58)
		return HOT;
	if (prev == COLD && temp < -18)
		return COLD;
	return NORMAL;
}

/* Stock stops only while a charger is in (STEP_NONE). Unknown counts as in. */
static bool charger_in(struct charger *c)
{
	unsigned long flags;
	bool in;

	spin_lock_irqsave(&c->lock, flags);
	in = !c->usb_known || c->usb_online || (c->wls_known && c->wls_online);
	spin_unlock_irqrestore(&c->lock, flags);
	return in;
}

/* The request for the cable that is in, 0: none. */
static u32 usb_request(struct charger *c, u32 *seq)
{
	unsigned long flags;
	u32 ma;

	spin_lock_irqsave(&c->lock, flags);
	ma = c->usb_known && c->usb_online ? c->usb_limit_ma : 0;
	*seq = c->usb_seq;
	spin_unlock_irqrestore(&c->lock, flags);
	return ma;
}

/* What a computer allows after it has accepted the phone. Stock asks for the
 * type first and sends it only for SDP, CDP and PD. Not for PD here: a power bank
 * has that type too, and the request comes from outside the USB driver.
 */
static void set_usb_limit(struct charger *c)
{
	u32 ma, seq, now, type;
	int ret;

	ma = usb_request(c, &seq);
	if (!ma || seq == c->usb_sent_seq)
		return;
	ret = bc_exchange(c, BC_USB_GET, BC_USB_ADAP_TYPE, 0);
	type = READ_ONCE(c->bc_value);
	if (ret || READ_ONCE(c->bc_result))
		return;
	if (type != POWER_SUPPLY_USB_TYPE_SDP && type != POWER_SUPPLY_USB_TYPE_CDP)
		return;
	/* Another cable or request while the chip was asked. */
	if (!usb_request(c, &now) || now != seq)
		return;
	ret = bc_exchange(c, BC_USB_SET, BC_USB_INPUT_LIM, ma * 1000U);
	pr_info(DIAG_NAME ": computer port type %u limit %u mA: %d, result %u\n",
		type, ma, ret, ret ? 0 : READ_ONCE(c->bc_result));
	if (!ret && !READ_ONCE(c->bc_result))
		c->usb_sent_seq = seq;
}

static int update_policy(struct charger *c, u32 epoch)
{
	u32 fcc, limit;
	bool stop;
	int ret;

	if (c->cache_epoch != epoch)
		reset_cache(c, epoch);
	/* Another driver in stock: it does not wait for anything below. */
	limit = READ_ONCE(c->fcc_limit_ma);
	set_thermal_limit(c, limit * 1000U);
	set_usb_limit(c);
	/* Without these stock's qti_charger_init ends and nothing else is sent. */
	if (!boot_values())
		return 0;
	ret = write_introduction(c, epoch);
	if (ret)
		return ret;
	/* Stock profile setup precedes initial charger telemetry/constraints. */
	ret = write_profile(c, epoch);
	if (ret)
		return ret;
	ret = read_battery(c, epoch);
	if (!ret)
		c->zone = oneli_next_zone(c->zone, c->batt[3]);
	else if (!c->have_batt || ret != -ENODATA)
		return ret;
	/* Stock retains the previous battery info on a read failure. A full
	 * response with invalid data_size can use that prior valid temperature.
	 * Never apply initial runtime constraints before valid BATT_INFO.
	 */
	stop = c->zone != NORMAL && charger_in(c);
	/* Stock STEP_STOP uses target_fcc=-EINVAL, converted to microamps. */
	fcc = stop ? (u32)(-EINVAL * 1000) :
		FCC_MAX_MA * 1000U;

	/* A stop comes first, an unanswered message before it must not hold it up. */
	if (stop) {
		ret = changed(c, DISABLE, 1, epoch);
		if (ret)
			return ret;
	}
	/* Stock constraint order, then qti_charger_config_charge order. */
	ret = changed(c, BC, 10000, epoch);
	if (ret)
		return ret;
	ret = changed(c, QC, 20000, epoch);
	if (ret)
		return ret;
	ret = changed(c, PD, 30000, epoch);
	if (ret)
		return ret;
	ret = changed(c, WLS, 10000, epoch);
	if (ret)
		return ret;
	ret = changed(c, FV, 4400000, epoch);
	if (ret)
		return ret;
	ret = changed(c, FCC, fcc, epoch);
	if (ret)
		return ret;
	ret = changed(c, DISABLE, stop, epoch);
	if (ret)
		return ret;
	ret = changed(c, ITERM, 300, epoch);
	if (ret)
		return ret;
	return changed(c, FG_ITERM, 350, epoch);
}

/* As stock: every change of the battery, USB or wireless supply is a heartbeat. */
static int oneli_supply_online(const char *name)
{
	struct power_supply *psy = power_supply_get_by_name(name);
	union power_supply_propval val;
	int ret;

	if (!psy)
		return -ENODEV;
	ret = power_supply_get_property(psy, POWER_SUPPLY_PROP_ONLINE, &val);
	power_supply_put(psy);
	return ret ? ret : !!val.intval;
}

static void oneli_presence_work(struct work_struct *work)
{
	struct charger *c = container_of(work, struct charger, presence_work);
	unsigned long flags;
	int usb, wls;
	u32 epoch;

	spin_lock_irqsave(&c->lock, flags);
	epoch = c->epoch;
	if (c->stopping) {
		spin_unlock_irqrestore(&c->lock, flags);
		return;
	}
	spin_unlock_irqrestore(&c->lock, flags);
	usb = oneli_supply_online("qcom-battmgr-usb");
	wls = oneli_supply_online("qcom-battmgr-wls");
	spin_lock_irqsave(&c->lock, flags);
	if (!c->stopping && c->epoch == epoch) {
		if (usb >= 0 && (!c->usb_known || c->usb_online != !!usb)) {
			c->usb_known = true;
			c->usb_online = !!usb;
			if (!usb)
				c->usb_limit_ma = 0;
		}
		if (wls >= 0 && (!c->wls_known || c->wls_online != !!wls)) {
			c->wls_known = true;
			c->wls_online = !!wls;
		}
		c->kick_seq++;
		if (c->online)
			mod_delayed_work(system_wq, &c->heartbeat, 0);
	}
	spin_unlock_irqrestore(&c->lock, flags);
}

static int oneli_supply_notifier(struct notifier_block *nb, unsigned long event, void *data)
{
	struct charger *c = container_of(nb, struct charger, supply_nb);
	struct power_supply *psy = data;
	unsigned long flags;

	if (event != PSY_EVENT_PROP_CHANGED || !psy || !psy->desc ||
	    (strcmp(psy->desc->name, "qcom-battmgr-bat") &&
	     strcmp(psy->desc->name, "qcom-battmgr-usb") &&
	     strcmp(psy->desc->name, "qcom-battmgr-wls")))
		return NOTIFY_DONE;
	spin_lock_irqsave(&c->lock, flags);
	if (!c->stopping)
		schedule_work(&c->presence_work);
	spin_unlock_irqrestore(&c->lock, flags);
	return NOTIFY_OK;
}

static void heartbeat(struct work_struct *work)
{
	struct charger *c = container_of(to_delayed_work(work), struct charger, heartbeat);
	unsigned long flags;
	u32 epoch, kick, delay;
	bool run;

	spin_lock_irqsave(&c->lock, flags);
	epoch = c->epoch;
	kick = c->kick_seq;
	/* As stock: an unresolved exchange ends only this round, never the next. */
	c->blocked = false;
	run = c->online && !c->stopping;
	spin_unlock_irqrestore(&c->lock, flags);

	if (run)
		update_policy(c, epoch);

	spin_lock_irqsave(&c->lock, flags);
	delay = ((c->usb_known && c->usb_online) ||
		 (c->wls_known && c->wls_online)) &&
		(!c->have_batt || c->batt[4] != POWER_SUPPLY_STATUS_FULL) ?
		HEARTBEAT_MS : HEARTBEAT_IDLE_MS;
	if (!c->stopping && c->online)
		mod_delayed_work(system_wq, &c->heartbeat,
				 c->epoch == epoch && c->kick_seq == kick ?
				 msecs_to_jiffies(delay) : 0);
	spin_unlock_irqrestore(&c->lock, flags);
}

static ssize_t fcc_limit_ma_show(struct device *dev, struct device_attribute *attr,
				 char *buf)
{
	struct charger *c = dev_get_drvdata(dev);

	return sysfs_emit(buf, "%u\n", READ_ONCE(c->fcc_limit_ma));
}

static ssize_t limit_store(struct device *dev, u32 *limit, u32 *seq, u32 max,
			   const char *buf, size_t count)
{
	struct charger *c = dev_get_drvdata(dev);
	unsigned long flags;
	u32 ma;
	int ret = kstrtou32(buf, 10, &ma);

	if (ret)
		return ret;
	if (ma > max)
		return -ERANGE;
	/* At once, as stock's thermal limit, not at the next heartbeat. */
	spin_lock_irqsave(&c->lock, flags);
	WRITE_ONCE(*limit, ma);
	if (seq && !++*seq)
		*seq = 1;
	if (!c->stopping && c->online) {
		c->kick_seq++;
		mod_delayed_work(system_wq, &c->heartbeat, 0);
	}
	spin_unlock_irqrestore(&c->lock, flags);
	return count;
}

static ssize_t fcc_limit_ma_store(struct device *dev, struct device_attribute *attr,
				  const char *buf, size_t count)
{
	struct charger *c = dev_get_drvdata(dev);

	return limit_store(dev, &c->fcc_limit_ma, NULL, FCC_INPUT_MAX_MA, buf, count);
}
static DEVICE_ATTR_RW(fcc_limit_ma);

static ssize_t usb_limit_ma_show(struct device *dev, struct device_attribute *attr,
				 char *buf)
{
	struct charger *c = dev_get_drvdata(dev);

	return sysfs_emit(buf, "%u\n", READ_ONCE(c->usb_limit_ma));
}

static ssize_t usb_limit_ma_store(struct device *dev, struct device_attribute *attr,
				  const char *buf, size_t count)
{
	struct charger *c = dev_get_drvdata(dev);

	return limit_store(dev, &c->usb_limit_ma, &c->usb_seq, USB_LIMIT_MAX_MA, buf, count);
}
static DEVICE_ATTR_RW(usb_limit_ma);

static int charger_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct charger *c;
	int ret;

	if (pdev != diag_device || !dev->parent || !dev->parent->driver ||
	    strcmp(dev->parent->driver->name, "qcom_pmic_glink") ||
	    !dev_get_drvdata(dev->parent))
		return -ENODEV;

	c = devm_kzalloc(dev, sizeof(*c), GFP_KERNEL);
	if (!c)
		return -ENOMEM;
	spin_lock_init(&c->lock);
	init_completion(&c->reply);
	init_completion(&c->bc_reply);
	INIT_DELAYED_WORK(&c->heartbeat, heartbeat);
	INIT_WORK(&c->presence_work, oneli_presence_work);
	c->supply_nb.notifier_call = oneli_supply_notifier;
	c->cache_epoch = U32_MAX;
	platform_set_drvdata(pdev, c);

	c->client = devm_pmic_glink_client_alloc(dev, OEM_OWNER, charger_rx,
						charger_pdr, c);
	if (IS_ERR(c->client))
		return PTR_ERR(c->client);
	c->bc = devm_pmic_glink_client_alloc(dev, BC_OWNER, bc_rx, bc_pdr, c);
	if (IS_ERR(c->bc))
		return PTR_ERR(c->bc);
	ret = device_create_file(dev, &dev_attr_fcc_limit_ma);
	if (ret)
		return ret;
	ret = device_create_file(dev, &dev_attr_usb_limit_ma);
	if (ret) {
		device_remove_file(dev, &dev_attr_fcc_limit_ma);
		return ret;
	}
	ret = power_supply_reg_notifier(&c->supply_nb);
	if (ret) {
		device_remove_file(dev, &dev_attr_usb_limit_ma);
		device_remove_file(dev, &dev_attr_fcc_limit_ma);
		return ret;
	}
	/* Nothing fallible after registration: initial UP schedules work. */
	pmic_glink_client_register(c->bc);
	pmic_glink_client_register(c->client);
	return 0;
}

static void charger_remove(struct platform_device *pdev)
{
	struct charger *c = platform_get_drvdata(pdev);
	unsigned long flags;
	u32 epoch;
	int ret;

	device_remove_file(&pdev->dev, &dev_attr_usb_limit_ma);
	device_remove_file(&pdev->dev, &dev_attr_fcc_limit_ma);
	spin_lock_irqsave(&c->lock, flags);
	c->stopping = true;
	spin_unlock_irqrestore(&c->lock, flags);
	power_supply_unreg_notifier(&c->supply_nb);
	cancel_work_sync(&c->presence_work);
	cancel_delayed_work_sync(&c->heartbeat);

	spin_lock_irqsave(&c->lock, flags);
	epoch = c->epoch;
	c->blocked = false;
	spin_unlock_irqrestore(&c->lock, flags);

	/* Owner requested defaults, not a proven readback of prior firmware. */
	ret = write_value(c, BC, 5000, epoch, true);
	if (!ret)
		ret = write_value(c, QC, 7500, epoch, true);
	if (!ret)
		ret = write_value(c, PD, 15000, epoch, true);
	if (!ret && c->zone == NORMAL)
		set_thermal_limit(c, 0);
	/* A pack that is too hot or too cold stays off. */
	if (!ret && c->disabled_by_us && c->zone == NORMAL)
		ret = write_value(c, DISABLE, 0, epoch, true);
	if (ret)
		pr_err(DIAG_NAME ": unload defaults incomplete (%d); values may persist\n", ret);
	else
		pr_info(DIAG_NAME ": requested unload defaults acknowledged; FV/FCC/termination unchanged\n");
	/* Devres removes the client under core client_lock before freeing c. */
}

static struct platform_driver charger_driver = {
	.remove = charger_remove,
	.driver = {
		.name = DIAG_NAME,
	},
};

static int __init charger_init(void)
{
	struct platform_device *supplier;
	struct device_node *np;
	int ret;

	if (strcmp(init_utsname()->release, "7.3.0-rc6-margay6") ||
	    !of_machine_is_compatible("motorola,oneli")) {
		pr_err(DIAG_NAME ": requires Oneli margay6 (7.3.0-rc6-margay6)\n");
		return -ENODEV;
	}

	if (!boot_values())
		pr_err(DIAG_NAME ": no radio or hwrev from the bootloader, only the heat limit works\n");

	np = of_find_compatible_node(NULL, NULL, "qcom,sm8450-pmic-glink");
	if (!np)
		return -ENODEV;
	supplier = of_find_device_by_node(np);
	of_node_put(np);
	if (!supplier)
		return -ENODEV;

	/* Independent client, never a second GLINK driver. */
	diag_device = platform_device_register_data(&supplier->dev, DIAG_NAME,
						     PLATFORM_DEVID_NONE, NULL, 0);
	put_device(&supplier->dev);
	if (IS_ERR(diag_device))
		return PTR_ERR(diag_device);

	/*
	 * Managed link (not STATELESS): prevents supplier driver unbinding
	 * while this consumer probes; the driver core orders consumer teardown
	 * before supplier teardown. Added before requesting a driver probe.
	 */
	if (!device_link_add(&diag_device->dev, diag_device->dev.parent, 0)) {
		ret = -ENODEV;
		goto out_device;
	}

	/* Synchronous single probe, no later binding; keep driver until exit. */
	ret = platform_driver_probe(&charger_driver, charger_probe);
	if (!ret)
		return 0;
out_device:
	platform_device_unregister(diag_device);
	diag_device = NULL;
	return ret;
}

static void __exit charger_exit(void)
{
	platform_driver_unregister(&charger_driver);
	platform_device_unregister(diag_device);
}

module_init(charger_init);
module_exit(charger_exit);
MODULE_DESCRIPTION("Oneli Margay6 main charger policy (review only)");
MODULE_LICENSE("GPL");
