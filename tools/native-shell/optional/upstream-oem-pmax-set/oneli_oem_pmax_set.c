// SPDX-License-Identifier: GPL-2.0-only
/*
 * Oneli OEM charger policy ceiling proposal, #217. SOURCE FOR REVIEW ONLY.
 * Written by upstream with OpenAI assistance; temporary GLINK client and
 * lifetime adapted from the reviewed read-only module (280f18597792).
 *
 * Wire layout/property names from Motorola Mobility LLC qti_glink_charger
 * (Copyright (C) 2021 Motorola Mobility LLC, GPL-2.0), e9dd9c32c69e.
 *
 * WARNING: Native Linux lacks stock host main-pack charge protections.
 * This module is not a charging-safety implementation. See README.md.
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
#include <linux/soc/qcom/pdr.h>
#include <linux/soc/qcom/pmic_glink.h>

#define DIAG_NAME "oneli-oem-pmax-set"
#define OEM_OWNER 32782U
#define OEM_GET 0x10000U
#define OEM_WRITE 0x10001U
#define OEM_WORDS 16
#define CHG_INFO 1U
#define CHG_INFO_WORDS 6
#define CHG_INFO_SIZE (CHG_INFO_WORDS * sizeof(__le32))
#define REPLY_TIMEOUT_MS 5000

/* The three stock Oneli policy ceilings in qti_charger_set_constraint order. */
static const struct {
	u32 property;
	u32 value;
	const char *name;
} pmax[] = {
	{ 8, 10000, "BC_PMAX" },
	{ 9, 20000, "QC_PMAX" },
	{ 10, 30000, "PD_PMAX" },
};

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

static_assert(sizeof(struct oem_write_req) == 84);
static_assert(sizeof(struct oem_write_ack) == 16);
static_assert(sizeof(struct oem_get_req) == 20);
static_assert(sizeof(struct oem_get_reply) == 84);
static_assert(CHG_INFO_SIZE == 24);

struct apply_reply {
	u32 owner, type, opcode, ret_code, property, data_size;
	u32 words[CHG_INFO_WORDS];
	unsigned int callbacks, rejected;
	bool received, attempted, sent;
};

struct apply_state {
	struct pmic_glink_client *client;
	struct completion reply;
	spinlock_t lock;
	bool online, disconnected, waiting;
	u32 expected_opcode;
	struct apply_reply result;
	int status;
};

static struct platform_device *diag_device;

static void apply_finish(struct apply_state *s, int status)
{
	/* Caller holds s->lock. Callback may run under the GLINK spinlock. */
	s->waiting = false;
	s->status = status;
	complete(&s->reply);
}

static void apply_rx(const void *data, size_t len, void *priv)
{
	const struct pmic_glink_hdr *hdr = data;
	const struct oem_write_ack *ack = data;
	const struct oem_get_reply *r = data;
	struct apply_state *s = priv;
	unsigned long flags;
	unsigned int i;

	spin_lock_irqsave(&s->lock, flags);
	if (!s->waiting || !s->online || s->disconnected)
		goto out;

	s->result.callbacks++;
	if (len < sizeof(*hdr) ||
	    le32_to_cpu(hdr->owner) != OEM_OWNER ||
	    le32_to_cpu(hdr->opcode) != s->expected_opcode) {
		s->result.rejected++;
		goto out;
	}

	/*
	 * The WRITE ACK is only the 12-byte header and a 4-byte result.
	 * It has no property, length word or data buffer. The public stock
	 * driver matches opcode and exact acknowledgement size, then status.
	 */
	if (s->expected_opcode == OEM_WRITE) {
		if (len != sizeof(*ack)) {
			s->result.rejected++;
			apply_finish(s, -EBADMSG);
			goto out;
		}
		s->result.owner = le32_to_cpu(hdr->owner);
		s->result.type = le32_to_cpu(hdr->type);
		s->result.opcode = le32_to_cpu(hdr->opcode);
		s->result.ret_code = le32_to_cpu(ack->ret_code);
		s->result.received = true;
		apply_finish(s, s->result.ret_code ? -EREMOTEIO : 0);
		goto out;
	}

	/* Only the fixed CHG_INFO GET follows the three successful ACKs. */
	if (s->expected_opcode != OEM_GET || len != sizeof(*r)) {
		s->result.rejected++;
		apply_finish(s, -EBADMSG);
		goto out;
	}

	s->result.owner = le32_to_cpu(hdr->owner);
	s->result.type = le32_to_cpu(hdr->type);
	s->result.opcode = le32_to_cpu(hdr->opcode);
	s->result.property = le32_to_cpu(r->property);
	s->result.data_size = le32_to_cpu(r->data_size);
	for (i = 0; i < CHG_INFO_WORDS; i++)
		s->result.words[i] = le32_to_cpu(r->words[i]);
	s->result.received = true;
	apply_finish(s, 0);
out:
	spin_unlock_irqrestore(&s->lock, flags);
}

static void apply_pdr(void *priv, int state)
{
	struct apply_state *s = priv;
	unsigned long flags;
	bool up = state == SERVREG_SERVICE_STATE_UP;

	spin_lock_irqsave(&s->lock, flags);
	/* Never continue a sequence across a service restart. */
	if (s->online && !up)
		s->disconnected = true;
	s->online = up;
	if (!up && s->waiting)
		apply_finish(s, -ENOTCONN);
	spin_unlock_irqrestore(&s->lock, flags);
}

/* Private transport helper, used only by the two fixed request builders. */
static int apply_exchange(struct apply_state *s, void *req, size_t len,
			  u32 opcode, struct apply_reply *reply)
{
	unsigned long flags;
	int ret;

	memset(reply, 0, sizeof(*reply));
	spin_lock_irqsave(&s->lock, flags);
	if (!s->online || s->disconnected) {
		spin_unlock_irqrestore(&s->lock, flags);
		return -ENOTCONN;
	}
	reinit_completion(&s->reply);
	memset(&s->result, 0, sizeof(s->result));
	s->expected_opcode = opcode;
	s->waiting = true;
	s->status = -ETIMEDOUT;
	spin_unlock_irqrestore(&s->lock, flags);

	/* Send outside s->lock: GLINK may synchronously enter a callback. */
	ret = pmic_glink_send(s->client, req, len);
	if (!ret)
		wait_for_completion_timeout(&s->reply,
					     msecs_to_jiffies(REPLY_TIMEOUT_MS));

	spin_lock_irqsave(&s->lock, flags);
	s->waiting = false;
	s->result.attempted = true;
	s->result.sent = !ret;
	*reply = s->result;
	if (s->disconnected || !s->online)
		ret = -ENOTCONN;
	else if (!ret)
		ret = s->status;
	spin_unlock_irqrestore(&s->lock, flags);

	return ret;
}

static int apply_write(struct apply_state *s, unsigned int i,
		       struct apply_reply *reply)
{
	struct oem_write_req req;
	int ret;

	/* No caller-supplied property, value or wire payload. */
	if (i >= ARRAY_SIZE(pmax)) {
		memset(reply, 0, sizeof(*reply));
		return -EINVAL;
	}

	memset(&req, 0, sizeof(req));
	req.hdr.owner = cpu_to_le32(OEM_OWNER);
	req.hdr.type = cpu_to_le32(PMIC_GLINK_REQ_RESP);
	req.hdr.opcode = cpu_to_le32(OEM_WRITE);
	req.property = cpu_to_le32(pmax[i].property);
	req.words[0] = cpu_to_le32(pmax[i].value);
	req.data_size = cpu_to_le32(sizeof(__le32));

	pr_info(DIAG_NAME ": %s request %u mW (property=%u)\n",
		pmax[i].name, pmax[i].value, pmax[i].property);
	ret = apply_exchange(s, &req, sizeof(req), OEM_WRITE, reply);

	if (reply->received)
		pr_info(DIAG_NAME ": %s raw ACK owner=%u type=%u opcode=0x%x ret_code=0x%08x "
			"callbacks=%u rejected=%u (by request order only)\n",
			pmax[i].name, reply->owner, reply->type, reply->opcode,
			reply->ret_code, reply->callbacks, reply->rejected);
	return ret;
}

static int apply_chg_info(struct apply_state *s, struct apply_reply *reply)
{
	struct oem_get_req req = {
		.hdr = {
			.owner = cpu_to_le32(OEM_OWNER),
			.type = cpu_to_le32(PMIC_GLINK_REQ_RESP),
			.opcode = cpu_to_le32(OEM_GET),
		},
		.property = cpu_to_le32(CHG_INFO),
		.data_size = cpu_to_le32(CHG_INFO_SIZE),
	};
	int ret;

	ret = apply_exchange(s, &req, sizeof(req), OEM_GET, reply);
	if (reply->received) {
		pr_info(DIAG_NAME ": CHG_INFO raw owner=%u type=%u opcode=0x%x property=%u data_size=%u "
			"words=%08x %08x %08x %08x %08x %08x "
			"callbacks=%u rejected=%u (by request order only)\n",
			reply->owner, reply->type, reply->opcode, reply->property,
			reply->data_size, reply->words[0], reply->words[1],
			reply->words[2], reply->words[3], reply->words[4],
			reply->words[5], reply->callbacks, reply->rejected);
		if (reply->data_size != CHG_INFO_SIZE)
			pr_info(DIAG_NAME ": CHG_INFO size %u differs from 24; raw only\n",
				reply->data_size);
		else if (!ret)
			pr_info(DIAG_NAME ": CHG_INFO candidate chrg_uv=%d chrg_ua=%d chrg_type=%d "
				"chrg_pmax_mw=%d chrg_present=%d chrg_otg_enabled=%u\n",
				(s32)reply->words[0], (s32)reply->words[1],
				(s32)reply->words[2], (s32)reply->words[3],
				(s32)reply->words[4], reply->words[5] & 0xff);
	}
	return ret;
}

static void apply_failure(const char *name, const struct apply_reply *r, int ret)
{
	if (!r->attempted)
		pr_err(DIAG_NAME ": %s not attempted: %d\n", name, ret);
	else if (!r->sent)
		pr_err(DIAG_NAME ": %s transport error %d; delivery unknown; callbacks=%u rejected=%u\n",
		       name, ret, r->callbacks, r->rejected);
	else if (!r->callbacks)
		pr_err(DIAG_NAME ": %s unresolved: %d; no message for owner 32782\n",
		       name, ret);
	else
		pr_err(DIAG_NAME ": %s failed: %d; callbacks=%u rejected=%u full_reply=%u\n",
		       name, ret, r->callbacks, r->rejected, (unsigned int)r->received);
}

static int apply_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct apply_state *s;
	struct apply_reply reply;
	unsigned int i;
	int ret;

	/* The managed supplier link is installed before this driver is probed. */
	if (pdev != diag_device || !dev->parent || !dev->parent->driver ||
	    strcmp(dev->parent->driver->name, "qcom_pmic_glink") ||
	    !dev_get_drvdata(dev->parent))
		return -ENODEV;

	s = devm_kzalloc(dev, sizeof(*s), GFP_KERNEL);
	if (!s)
		return -ENOMEM;
	spin_lock_init(&s->lock);
	init_completion(&s->reply);

	/*
	 * Devres order matters: release the GLINK client before freeing s.
	 * Registration does not own or replace the existing RPMSG endpoint.
	 */
	s->client = devm_pmic_glink_client_alloc(dev, OEM_OWNER, apply_rx,
						apply_pdr, s);
	if (IS_ERR(s->client))
		return PTR_ERR(s->client);
	pmic_glink_client_register(s->client);

	pr_warn(DIAG_NAME ": stock main-pack host FV/FCC and thermal policy absent; see review\n");
	for (i = 0; i < ARRAY_SIZE(pmax); i++) {
		ret = apply_write(s, i, &reply);
		if (ret) {
			apply_failure(pmax[i].name, &reply, ret);
			pr_err(DIAG_NAME ": stopped after %u zero ACKs; any attempted request may have applied; "
			       "earlier changes may remain; no rollback or retries\n", i);
			return ret;
		}
	}

	pr_info(DIAG_NAME ": three ordered zero ACKs; actual limits not independently verified\n");
	ret = apply_chg_info(s, &reply);
	if (ret) {
		apply_failure("CHG_INFO", &reply, ret);
		pr_err(DIAG_NAME ": all writes acknowledged, CHG_INFO unavailable; no retry\n");
	}
	/* A successful load denotes ordered ACKs, not confirmed policy or safety. */
	return 0;
}

static struct platform_driver apply_driver = {
	.driver = {
		.name = DIAG_NAME,
	},
};

static int __init apply_init(void)
{
	struct platform_device *supplier;
	struct device_node *np;
	int ret;

	if (strcmp(init_utsname()->release, "7.3.0-rc6-margay6") ||
	    !of_machine_is_compatible("motorola,oneli")) {
		pr_err(DIAG_NAME ": requires Oneli margay6 (7.3.0-rc6-margay6)\n");
		return -ENODEV;
	}

	np = of_find_compatible_node(NULL, NULL, "qcom,sm8450-pmic-glink");
	if (!np)
		return -ENODEV;
	supplier = of_find_device_by_node(np);
	of_node_put(np);
	if (!supplier)
		return -ENODEV;

	/* Only a temporary independent client, never a second GLINK driver. */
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

	/*
	 * platform_driver_probe is synchronous and disables later binds.
	 * On success unregister it immediately; on failure the API already
	 * unregisters it. No listener or work is retained after init returns.
	 */
	ret = platform_driver_probe(&apply_driver, apply_probe);
	if (!ret)
		platform_driver_unregister(&apply_driver);
out_device:
	platform_device_unregister(diag_device);
	diag_device = NULL;
	if (ret)
		pr_err(DIAG_NAME ": stopped (%d); no client retained; earlier writes may remain\n", ret);
	else
		pr_info(DIAG_NAME ": complete; client removed; acknowledged writes may remain\n");
	return ret;
}

static void __exit apply_exit(void)
{
	/* All resources, including the callback, were released during init. */
}

module_init(apply_init);
module_exit(apply_exit);
MODULE_DESCRIPTION("Oneli Margay6 one-shot OEM fixed power ceilings (review only)");
MODULE_LICENSE("GPL");
