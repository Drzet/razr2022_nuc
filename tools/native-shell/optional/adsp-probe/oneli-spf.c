// SPDX-License-Identifier: GPL-2.0-only
/*
 * Lab module for the oneli: the steps snd_q6apm does while it loads, one per write, without sound.
 *
 *   echo 3 > /sys/module/oneli_spf/parameters/step   GET_SPF_STATE, wait for the answer
 *   echo 4 > ...                                     create "bedais", no memory stream
 *   echo 5 > ...                                     create "dais", this attaches stream 0x1801
 *
 * Each step runs once per load. The module cannot be unloaded: only a restart removes it.
 * No step order is enforced here, the script on the build host keeps it.
 */
#include <linux/completion.h>
#include <linux/iommu.h>
#include <linux/ktime.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/soc/qcom/apr.h>

#define GET_SPF_STATE		0x01001021
#define RSP_GET_SPF_STATE	0x02001007

/* As audioreach_alloc_apm_cmd_pkt(0, APM_CMD_GET_SPF_STATE, 0) builds it, byte for byte. */
struct spf_query {
	struct gpr_hdr hdr;
	u32 address_lsw, address_msw, mem_map_handle, payload_size;
} __packed;

/*
 * Everything the callback touches is static and valid before the driver is registered: with
 * patch 0034 an answer may arrive before probe() has finished.
 */
static DEFINE_MUTEX(lock);		/* gdev, child, done */
static DECLARE_COMPLETION(answered);
static gpr_device_t *gdev;
static struct platform_device *child[2];
static unsigned long done;
static u32 ans_opcode, ans_word[2];
static int ans_size;

static int spf_callback(const struct gpr_resp_pkt *data, void *priv, int op)
{
	const u32 *word = data->payload;

	/* data->payload is not set for an answer without content */
	if (data->hdr.opcode != RSP_GET_SPF_STATE && data->hdr.opcode != GPR_BASIC_RSP_RESULT) {
		pr_info("oneli-spf: other message 0x%08x, %d bytes\n", data->hdr.opcode, data->payload_size);
		return 0;
	}
	ans_size = data->payload_size;
	ans_word[0] = ans_size >= 4 ? word[0] : 0;
	ans_word[1] = ans_size >= 8 ? word[1] : 0;
	ans_opcode = data->hdr.opcode;
	complete(&answered);
	return 0;
}

static int spf_query(void)
{
	struct spf_query q = {
		.hdr = {
			.version = GPR_PKT_VER, .hdr_size = GPR_PKT_HEADER_WORD_SIZE, .pkt_size = sizeof(q),
			.dest_domain = GPR_DOMAIN_ID_ADSP, .src_domain = GPR_DOMAIN_ID_APPS,
			.src_port = GPR_APM_MODULE_IID, .dest_port = GPR_APM_MODULE_IID, .opcode = GET_SPF_STATE,
		},
	};
	ktime_t start = ktime_get();
	int ret;

	reinit_completion(&answered);
	ret = gpr_send_pkt(gdev, (const struct gpr_pkt *)&q);
	if (ret < 0) {
		pr_err("oneli-spf: query not sent: %d\n", ret);
		return ret;
	}
	if (!wait_for_completion_timeout(&answered, 5 * HZ)) {
		pr_err("oneli-spf: no answer within 5 s\n");
		return -ETIMEDOUT;
	}
	pr_info("oneli-spf: answer 0x%08x, %d bytes, 0x%x 0x%x, after %lld us\n", ans_opcode, ans_size,
		ans_word[0], ans_word[1], ktime_us_delta(ktime_get(), start));
	if (ans_opcode != RSP_GET_SPF_STATE)
		return -EPROTO;
	pr_info("oneli-spf: audio service %s\n", ans_word[0] ? "ready" : "NOT ready");
	return 0;
}

static int spf_create(int i, const char *name, bool stream)
{
	struct device_node *np __free(device_node) = of_get_child_by_name(gdev->dev.of_node, name);
	bool mapped;

	if (!np)
		return -ENOENT;
	child[i] = of_platform_device_create(np, NULL, &gdev->dev);
	if (!child[i])
		return -EIO;
	mapped = device_iommu_mapped(&child[i]->dev);
	pr_info("oneli-spf: %s created, memory stream %s\n", dev_name(&child[i]->dev), mapped ? "attached" : "none");
	return mapped == stream ? 0 : -ENXIO;
}

static int step_set(const char *val, const struct kernel_param *kp)
{
	int n, ret = kstrtoint(val, 0, &n);

	if (ret)
		return ret;
	if (n < 3 || n > 5)
		return -EINVAL;
	mutex_lock(&lock);
	if (!gdev) {
		ret = -ENODEV;
	} else if (test_and_set_bit(n, &done)) {
		ret = -EALREADY;
	} else {
		pr_info("oneli-spf: step %d starts\n", n);
		ret = n == 3 ? spf_query() : n == 4 ? spf_create(0, "bedais", false) : spf_create(1, "dais", true);
		pr_info("oneli-spf: step %d returned %d\n", n, ret);
	}
	mutex_unlock(&lock);
	return ret;
}

static int step_get(char *buf, const struct kernel_param *kp)
{
	return sysfs_emit(buf, "%s 0x%lx\n", gdev ? "bound" : "unbound", done);
}

static const struct kernel_param_ops step_ops = { .set = step_set, .get = step_get };
module_param_cb(step, &step_ops, NULL, 0600);
MODULE_PARM_DESC(step, "3 query, 4 bedais, 5 dais with its memory stream");

static int spf_probe(gpr_device_t *adev)
{
	int ret = 0;

	mutex_lock(&lock);
	if (gdev || done)
		ret = -EBUSY;	/* the service came back: a restart is due, not another round */
	else
		gdev = adev;
	mutex_unlock(&lock);
	if (!ret)
		dev_info(&adev->dev, "oneli-spf: bound, nothing sent\n");
	return ret;
}

/* Only when the ADSP or its audio service goes away */
static void spf_remove(gpr_device_t *adev)
{
	int i;

	pr_err("oneli-spf: the audio service went away\n");
	mutex_lock(&lock);
	for (i = ARRAY_SIZE(child) - 1; i >= 0; i--)
		if (child[i])
			of_platform_device_destroy(&child[i]->dev, NULL);
	memset(child, 0, sizeof(child));
	gdev = NULL;
	mutex_unlock(&lock);
}

static const struct of_device_id spf_of_match[] = { { .compatible = "qcom,q6apm" }, {} };

static gpr_driver_t spf_driver = {
	.probe = spf_probe,
	.remove = spf_remove,
	.gpr_callback = spf_callback,
	.driver = { .name = "oneli-spf", .of_match_table = spf_of_match, .suppress_bind_attrs = true },
};

static int __init spf_init(void)
{
	return apr_driver_register(&spf_driver);
}
module_init(spf_init);
/* no module_exit: it stays until the restart */

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("oneli: ADSP audio start, step by step");
