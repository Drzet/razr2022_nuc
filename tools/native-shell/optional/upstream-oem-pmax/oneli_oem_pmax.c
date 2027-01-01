// SPDX-License-Identifier: GPL-2.0-only
/*
 * Oneli OEM charger policy readback, #217.
 * Written by upstream with OpenAI assistance.
 *
 * Wire layout/property names from Motorola Mobility LLC qti_glink_charger
 * (Copyright (C) 2021 Motorola Mobility LLC, GPL-2.0), e9dd9c32c69e.
 * See README.md. Only the public GET protocol is implemented.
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

#define DIAG_NAME "oneli-oem-pmax-read"
#define OEM_OWNER 32782U
#define OEM_GET 0x10000U
#define OEM_WORDS 16
#define CHG_INFO 1U
#define CHG_INFO_WORDS 6
#define CHG_INFO_SIZE (CHG_INFO_WORDS * sizeof(__le32))
#define REPLY_TIMEOUT_MS 5000

/* CHG_INFO first, then these three fixed IDs; no user-supplied command. */
static const struct {
	u32 id;
	const char *name;
} pmax[] = {
	{ 8, "BC" }, { 9, "QC" }, { 10, "PD" },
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

static_assert(CHG_INFO_SIZE == 24);
static_assert(sizeof(struct oem_get_req) == 20);
static_assert(sizeof(struct oem_get_reply) == 84);

struct pmax_reply {
	u32 type, opcode, property, data_size;
	u32 words[CHG_INFO_WORDS];
	unsigned int callbacks, rejected;
	bool received, sent;
};

struct pmax_state {
	struct pmic_glink_client *client;
	struct completion reply;
	spinlock_t lock;
	bool online;
	bool disconnected;
	bool waiting;
	struct pmax_reply result;
	int status;
};

static struct platform_device *diag_device;

static void pmax_finish(struct pmax_state *s, int status)
{
	/* Caller holds s->lock. Callback may run under the GLINK spinlock. */
	s->waiting = false;
	s->status = status;
	complete(&s->reply);
}

static void pmax_rx(const void *data, size_t len, void *priv)
{
	const struct oem_get_reply *r = data;
	struct pmax_state *s = priv;
	unsigned long flags;
	unsigned int i;

	spin_lock_irqsave(&s->lock, flags);
	if (!s->waiting || !s->online || s->disconnected)
		goto out;

	s->result.callbacks++;
	/* Match the stock owner/opcode, not an undocumented type/property echo. */
	if (len < sizeof(struct pmic_glink_hdr) ||
	    le32_to_cpu(r->hdr.owner) != OEM_OWNER ||
	    le32_to_cpu(r->hdr.opcode) != OEM_GET) {
		s->result.rejected++;
		goto out;
	}

	/* No data_size or word access until the entire fixed frame is present. */
	if (len != sizeof(*r)) {
		s->result.rejected++;
		pmax_finish(s, -EBADMSG);
		goto out;
	}

	s->result.type = le32_to_cpu(r->hdr.type);
	s->result.opcode = le32_to_cpu(r->hdr.opcode);
	s->result.property = le32_to_cpu(r->property);
	s->result.data_size = le32_to_cpu(r->data_size);
	for (i = 0; i < CHG_INFO_WORDS; i++)
		s->result.words[i] = le32_to_cpu(r->words[i]);
	s->result.received = true;
	pmax_finish(s, 0);
out:
	spin_unlock_irqrestore(&s->lock, flags);
}

static void pmax_pdr(void *priv, int state)
{
	struct pmax_state *s = priv;
	unsigned long flags;
	bool up = state == SERVREG_SERVICE_STATE_UP;

	spin_lock_irqsave(&s->lock, flags);
	/* Never continue a measurement across a service restart. */
	if (s->online && !up)
		s->disconnected = true;
	s->online = up;
	if (!up && s->waiting)
		pmax_finish(s, -ENOTCONN);
	spin_unlock_irqrestore(&s->lock, flags);
}

static int pmax_get(struct pmax_state *s, u32 property, struct pmax_reply *reply)
{
	u32 size = property == CHG_INFO ? CHG_INFO_SIZE : sizeof(__le32);
	struct oem_get_req req = {
		.hdr = {
			.owner = cpu_to_le32(OEM_OWNER),
			.type = cpu_to_le32(PMIC_GLINK_REQ_RESP),
			.opcode = cpu_to_le32(OEM_GET),
		},
		.property = cpu_to_le32(property),
		.data_size = cpu_to_le32(size),
	};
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
	s->waiting = true;
	s->status = -ETIMEDOUT;
	spin_unlock_irqrestore(&s->lock, flags);

	/* Send outside s->lock: GLINK may synchronously enter a callback. */
	ret = pmic_glink_send(s->client, &req, sizeof(req));
	if (!ret)
		wait_for_completion_timeout(&s->reply,
					     msecs_to_jiffies(REPLY_TIMEOUT_MS));

	spin_lock_irqsave(&s->lock, flags);
	s->waiting = false;
	s->result.sent = !ret;
	*reply = s->result;
	if (s->disconnected || !s->online)
		ret = -ENOTCONN;
	else if (!ret)
		ret = s->status;
	spin_unlock_irqrestore(&s->lock, flags);

	return ret;
}

/* Replies are correlated by order only; an echo is recorded, never trusted. */
static void pmax_report(const char *name, u32 property, u32 size,
			const struct pmax_reply *reply, int ret)
{
	if (reply->received) {
		pr_info(DIAG_NAME ": %s request_property=%u request_size=%u "
			"raw type=%u opcode=0x%x property=%u data_size=%u "
			"words=%08x %08x %08x %08x %08x %08x "
			"callbacks=%u rejected=%u (by request order only)\n",
			name, property, size, reply->type, reply->opcode,
			reply->property, reply->data_size,
			reply->words[0], reply->words[1], reply->words[2],
			reply->words[3], reply->words[4], reply->words[5],
			reply->callbacks, reply->rejected);
		if (reply->data_size != size)
			pr_info(DIAG_NAME ": %s data_size %u differs from %u; raw only\n",
				name, reply->data_size, size);
	}
	if (!ret)
		return;

	if (!reply->sent)
		pr_info(DIAG_NAME ": %s GET not sent successfully: %d; callbacks=%u rejected=%u\n",
			name, ret, reply->callbacks, reply->rejected);
	else if (!reply->callbacks)
		pr_info(DIAG_NAME ": %s unavailable: %d; no message for owner 32782\n",
			name, ret);
	else
		pr_info(DIAG_NAME ": %s unavailable: %d; callback called %u, rejected %u, full reply %u\n",
			name, ret, reply->callbacks, reply->rejected,
			(unsigned int)reply->received);
}

static int pmax_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct pmax_state *s;
	unsigned int i;
	struct pmax_reply reply;
	int ret, first_error = 0;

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
	 * devres order matters: release the GLINK client before freeing s.
	 * Registration does not own or replace the existing RPMSG endpoint.
	 */
	s->client = devm_pmic_glink_client_alloc(dev, OEM_OWNER, pmax_rx,
						pmax_pdr, s);
	if (IS_ERR(s->client))
		return PTR_ERR(s->client);
	pmic_glink_client_register(s->client);

	/* Stock reads five signed int fields and one bool with three padding bytes. */
	ret = pmax_get(s, CHG_INFO, &reply);
	pmax_report("CHG_INFO", CHG_INFO, CHG_INFO_SIZE, &reply, ret);
	if (!ret && reply.data_size == CHG_INFO_SIZE) {
		pr_info(DIAG_NAME ": CHG_INFO candidate chrg_uv=%d chrg_ua=%d chrg_type=%d "
			"chrg_pmax_mw=%d chrg_present=%d chrg_otg_enabled=%u\n",
			(s32)reply.words[0], (s32)reply.words[1], (s32)reply.words[2],
			(s32)reply.words[3], (s32)reply.words[4], reply.words[5] & 0xff);
	}
	if (ret) {
		/* Without a property echo, a late answer could be the next reply. */
		pr_info(DIAG_NAME ": CHG_INFO did not complete; no further GETs\n");
		return ret;
	}

	for (i = 0; i < ARRAY_SIZE(pmax); i++) {
		ret = pmax_get(s, pmax[i].id, &reply);
		pmax_report(pmax[i].name, pmax[i].id, sizeof(__le32), &reply, ret);
		if (!ret) {
			if (reply.data_size == sizeof(__le32))
				pr_info(DIAG_NAME ": %s_PMAX candidate=%u mW\n",
					pmax[i].name, reply.words[0]);
			continue;
		}

		first_error = ret;
		/* One outstanding GET even across timeouts, not just normal replies. */
		pr_info(DIAG_NAME ": %s GET did not complete; no further GETs\n",
			pmax[i].name);
		break;
	}
	if (first_error)
		pr_info(DIAG_NAME ": CHG_INFO answered; individual PMAX readings incomplete\n");

	/* A full CHG_INFO frame is useful even if the optional reads fail. */
	/* Probe failure or driver unregister releases the client synchronously. */
	return 0;
}

static struct platform_driver pmax_driver = {
	.driver = {
		.name = DIAG_NAME,
	},
};

static int __init pmax_init(void)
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
	ret = platform_driver_probe(&pmax_driver, pmax_probe);
	if (!ret)
		platform_driver_unregister(&pmax_driver);
out_device:
	platform_device_unregister(diag_device);
	diag_device = NULL;
	if (ret)
		pr_err(DIAG_NAME ": diagnostic stopped (%d); no client retained\n", ret);
	else
		pr_info(DIAG_NAME ": complete; client removed; no values changed\n");
	return ret;
}

static void __exit pmax_exit(void)
{
	/* All resources, including the callback, were released during init. */
}

module_init(pmax_init);
module_exit(pmax_exit);
MODULE_DESCRIPTION("Oneli Margay6 one-shot read-only OEM charger info and power maxima");
MODULE_LICENSE("GPL");
