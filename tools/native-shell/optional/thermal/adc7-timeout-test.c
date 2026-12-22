// SPDX-License-Identifier: GPL-2.0-only
/*
 * KUnit check of patches/0002 on the real driver code with a register model.
 * Not part of the kernel build. run-adc7-test.sh copies it into a scratch tree.
 * EXPECT_STALE describes the unpatched driver: success with the old channel's
 * result.
 */
#include <kunit/device.h>
#include <kunit/test.h>
#include "qcom-spmi-adc5.c"

struct model {
	struct adc5_chip *adc;
	bool answer;
	u8 reg[0x100];
};

static int model_read(void *ctx, unsigned int reg, unsigned int *val)
{
	struct model *m = ctx;

	*val = m->reg[reg & 0xff];
	return 0;
}

static int model_write(void *ctx, unsigned int reg, unsigned int val)
{
	struct model *m = ctx;

	m->reg[reg & 0xff] = val;
	if ((reg & 0xff) == ADC5_USR_CONV_REQ && (val & ADC5_USR_CONV_REQ_REQ) && m->answer) {
		/* result = SID and channel, so a mix-up is visible */
		m->reg[ADC5_USR_DATA0] = m->reg[ADC5_USR_DIG_PARAM + 2];
		m->reg[ADC5_USR_DATA1] = m->reg[ADC_APP_SID] & ADC_APP_SID_MASK;
		m->reg[ADC5_USR_STATUS1] = ADC5_USR_STATUS1_EOC;
		complete(&m->adc->complete);
	}
	return 0;
}

static const struct regmap_config model_cfg = {
	.reg_bits = 16, .val_bits = 8, .max_register = 0x31ff,
	.reg_read = model_read, .reg_write = model_write,
};

static void adc7_timeout(struct kunit *test)
{
	struct device *dev = kunit_device_register(test, "adc7-model");
	struct model *m = kunit_kzalloc(test, sizeof(*m), GFP_KERNEL);
	struct adc5_chip *adc = kunit_kzalloc(test, sizeof(*adc), GFP_KERNEL);
	struct adc5_channel_prop msm = { .channel = 0x44, .sid = 1, .channel_name = "msm_therm" };
	struct adc5_channel_prop quiet = { .channel = 0x4b, .sid = 3, .channel_name = "quiet_therm" };
	u16 v = 0, c = 0;
	int ret;

	KUNIT_ASSERT_NOT_ERR_OR_NULL(test, dev);
	KUNIT_ASSERT_NOT_NULL(test, m);
	KUNIT_ASSERT_NOT_NULL(test, adc);
	m->adc = adc;
	m->answer = true;
	adc->dev = dev;
	adc->base = 0x3100;
	adc->data = &adc7_data_pmic;
	adc->regmap = devm_regmap_init(dev, NULL, m, &model_cfg);
	KUNIT_ASSERT_NOT_ERR_OR_NULL(test, adc->regmap);
	mutex_init(&adc->lock);
	init_completion(&adc->complete);

	KUNIT_EXPECT_EQ(test, adc7_do_conversion(adc, &msm, NULL, &v, &c), 0);
	KUNIT_EXPECT_EQ(test, v, 0x144);
	KUNIT_EXPECT_EQ(test, adc7_do_conversion(adc, &quiet, NULL, &v, &c), 0);
	KUNIT_EXPECT_EQ(test, v, 0x34b);

	m->answer = false;
	v = 0;
	ret = adc7_do_conversion(adc, &msm, NULL, &v, &c);
	kunit_info(test, "no interrupt: ret %d, value %#x (0x34b is the other sensor)\n", ret, v);
#ifdef EXPECT_STALE
	KUNIT_EXPECT_EQ(test, ret, 0);
	KUNIT_EXPECT_EQ(test, v, 0x34b);
#else
	KUNIT_EXPECT_EQ(test, ret, -ETIMEDOUT);
	KUNIT_EXPECT_EQ(test, v, 0);
#endif

	m->answer = true;
	KUNIT_EXPECT_EQ(test, adc7_do_conversion(adc, &msm, NULL, &v, &c), 0);
	KUNIT_EXPECT_EQ(test, v, 0x144);
}

static struct kunit_case cases[] = { KUNIT_CASE(adc7_timeout), {} };
static struct kunit_suite suite = { .name = "oneli-adc7", .test_cases = cases };
kunit_test_suite(suite);
