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
#define REPLY_TIMEOUT_MS 5000

/* The three fixed property IDs; no user-supplied property or command. */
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

static_assert(sizeof(struct oem_get_req) == 20);
static_assert(sizeof(struct oem_get_reply) == 84);

struct pmax_state {
	struct pmic_glink_client *client;
	struct completion reply;
	spinlock_t lock;
	bool online;
	bool disconnected;
	bool waiting;
	u32 property;
	u32 value;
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

	/* A short frame without a property cannot be correlated. Ignore it. */
	if (len < sizeof(struct pmic_glink_hdr) + sizeof(__le32))
		return;
	if (le32_to_cpu(r->hdr.owner) != OEM_OWNER ||
	    le32_to_cpu(r->hdr.type) != PMIC_GLINK_REQ_RESP ||
	    le32_to_cpu(r->hdr.opcode) != OEM_GET)
		return;

	spin_lock_irqsave(&s->lock, flags);
	if (!s->waiting || !s->online || s->disconnected ||
	    le32_to_cpu(r->property) != s->property)
		goto out;

	/* Even a matching property must have the complete vendor layout. */
	if (len != sizeof(*r) || le32_to_cpu(r->data_size) != sizeof(__le32)) {
		pmax_finish(s, -EBADMSG);
		goto out;
	}

	s->value = le32_to_cpu(r->words[0]);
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

static int pmax_get(struct pmax_state *s, u32 property, u32 *value)
{
	struct oem_get_req req = {
		.hdr = {
			.owner = cpu_to_le32(OEM_OWNER),
			.type = cpu_to_le32(PMIC_GLINK_REQ_RESP),
			.opcode = cpu_to_le32(OEM_GET),
		},
		.property = cpu_to_le32(property),
		.data_size = cpu_to_le32(sizeof(__le32)),
	};
	unsigned long flags;
	int ret;

	spin_lock_irqsave(&s->lock, flags);
	if (!s->online || s->disconnected) {
		spin_unlock_irqrestore(&s->lock, flags);
		return -ENOTCONN;
	}
	reinit_completion(&s->reply);
	s->property = property;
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
	if (s->disconnected || !s->online)
		ret = -ENOTCONN;
	else if (!ret)
		ret = s->status;
	if (!ret)
		*value = s->value;
	spin_unlock_irqrestore(&s->lock, flags);

	return ret;
}

static int pmax_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct pmax_state *s;
	unsigned int i;
	u32 value;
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

	for (i = 0; i < ARRAY_SIZE(pmax); i++) {
		ret = pmax_get(s, pmax[i].id, &value);
		if (!ret) {
			pr_info(DIAG_NAME ": %s_PMAX=%u mW (firmware reply)\n",
				pmax[i].name, value);
			continue;
		}

		pr_err(DIAG_NAME ": %s_PMAX unavailable: %d\n",
		       pmax[i].name, ret);
		if (!first_error)
			first_error = ret;
		if (ret == -ENOTCONN || ret == -ECONNRESET) {
			pr_err(DIAG_NAME ": disconnected; no more GETs\n");
			break;
		}
		/* Separate IDs: a late response for a prior property is ignored. */
	}
	if (first_error)
		pr_err(DIAG_NAME ": incomplete diagnostic; no values changed\n");

	/* Probe failure or driver unregister releases the client synchronously. */
	return first_error;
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
MODULE_DESCRIPTION("Oneli Margay6 one-shot read-only OEM BC/QC/PD power maxima");
MODULE_LICENSE("GPL");
