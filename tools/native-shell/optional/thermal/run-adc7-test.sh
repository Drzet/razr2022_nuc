#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# run-adc7-test.sh KERNEL OUT [stale]   KERNEL is a scratch tree, it gets one extra file.
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); K=${1:?kernel tree}; O=${2:?output directory}
{ [ "${3:-}" = stale ] && echo '#define EXPECT_STALE'; cat "$H/adc7-timeout-test.c"; } > "$K/drivers/iio/adc/oneli-adc7-test.c"
grep -q oneli-adc7-test "$K/drivers/iio/adc/Makefile" || echo 'obj-$(CONFIG_QCOM_VADC_COMMON) += oneli-adc7-test.o' >> "$K/drivers/iio/adc/Makefile"
# Selects QCOM_VADC_COMMON without building the driver twice.
grep -q ONELI_ADC7_TEST "$K/drivers/iio/adc/Kconfig" || printf '\nconfig ONELI_ADC7_TEST\n\tbool "oneli adc7 test"\n\tdepends on KUNIT=y\n\tselect QCOM_VADC_COMMON\n\tselect REGMAP\n' > "$K/drivers/iio/adc/Kconfig.oneli"
grep -q Kconfig.oneli "$K/drivers/iio/Kconfig" || echo 'source "drivers/iio/adc/Kconfig.oneli"' >> "$K/drivers/iio/Kconfig"
mkdir -p "$O"; printf 'CONFIG_KUNIT=y\nCONFIG_IIO=y\nCONFIG_ONELI_ADC7_TEST=y\n' > "$O.kc"
cd "$K"; env -u ARCH -u LLVM python3 tools/testing/kunit/kunit.py run --kunitconfig "$O.kc" --build_dir "$O" --raw_output=kunit 'oneli-adc7'
