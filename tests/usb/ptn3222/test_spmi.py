#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise pinned SPMI GPIO C paths with register-write mocks, not hardware."""
import argparse
from pathlib import Path
import re
import subprocess
import hashlib

def extract(src, name):
    m = re.search(r'^static int ' + name + r'\(', src, re.M)
    assert m, name
    start = src.index('{', m.start())
    depth = 1
    end = start + 1
    while depth:
        depth += (src[end] == '{') - (src[end] == '}')
        end += 1
    return src[m.start():end] + '\n'

SHIM = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint16_t u16;
typedef uint8_t u8;
#define BIT(n) (1U << (n))
#define pr_err(...) ((void)0)
#define dev_err(...) ((void)0)
struct device;
struct regmap { unsigned regs[256]; };
struct gpio_chip { void *data; };
struct pin { void *drv_data; };
struct desc { struct pin *pins; };
struct pinctrl_dev { struct desc *desc; void *data; };
static void *pinctrl_dev_get_drvdata(struct pinctrl_dev *p) { return p->data; }
static void *gpiochip_get_data(struct gpio_chip *c) { return c->data; }
enum {
 PIN_CONFIG_DRIVE_PUSH_PULL, PIN_CONFIG_DRIVE_OPEN_DRAIN, PIN_CONFIG_DRIVE_OPEN_SOURCE,
 PIN_CONFIG_BIAS_DISABLE, PIN_CONFIG_BIAS_PULL_UP, PIN_CONFIG_BIAS_PULL_DOWN,
 PIN_CONFIG_BIAS_HIGH_IMPEDANCE, PIN_CONFIG_POWER_SOURCE, PIN_CONFIG_INPUT_ENABLE,
 PIN_CONFIG_OUTPUT_ENABLE, PIN_CONFIG_LEVEL, PIN_CONFIG_END = 127
};
static unsigned long pinconf_to_config_packed(unsigned p, unsigned a) { return p | ((unsigned long)a << 16); }
static unsigned pinconf_to_config_param(unsigned long c) { return c & 0xffff; }
static unsigned pinconf_to_config_argument(unsigned long c) { return c >> 16; }
static int count, fail_at, addresses[32];
static int regmap_write(struct regmap *m, unsigned addr, unsigned val) {
    assert(addr < 256 && count < 32);
    addresses[count++] = addr;
    if (count == fail_at) return -EIO;
    m->regs[addr] = val;
    return 0;
}
'''
CASES = r'''
static struct pmic_gpio_pad pad;
static struct pin pins[7];
static struct desc desc = { pins };
static struct regmap map;
static struct pinctrl_dev ctrl = { &desc, NULL };
static struct pmic_gpio_state state = { .map = &map, .ctrl = &ctrl };
static int scenarios;
static void fresh(int lv, int val) {
    memset(&map, 0, sizeof(map));
    pad = (struct pmic_gpio_pad){ .num_sources = 2, .lv_mv_type = lv,
        .out_value = val, .output_enabled = true, .input_enabled = false,
        .is_enabled = true, .have_buffer = true, .atest = 1, .function = 1 };
    pins[6].drv_data = &pad;
    ctrl.data = &state;
    state.chip.data = &state;
    count = fail_at = 0;
    scenarios++;
}
static void check_value(int lv, int val) {
    unsigned got = lv ? ((map.regs[PMIC_GPIO_REG_LV_MV_DIG_OUT_SOURCE_CTL] >> 7) & 1)
                      : (map.regs[PMIC_GPIO_REG_MODE_CTL] & 1);
    assert(got == (unsigned)val && pad.out_value == val);
}
int main(void) {
    unsigned long cfg[] = {
        pinconf_to_config_packed(PIN_CONFIG_POWER_SOURCE, 1),
        pinconf_to_config_packed(PMIC_GPIO_CONF_STRENGTH, PMIC_GPIO_STRENGTH_MED),
        pinconf_to_config_packed(PIN_CONFIG_BIAS_DISABLE, 0),
        pinconf_to_config_packed(PIN_CONFIG_INPUT_ENABLE, 1),
        pinconf_to_config_packed(PIN_CONFIG_OUTPUT_ENABLE, 1)
    };
    for (int lv = 0; lv <= 1; lv++) {
        for (int val = 0; val <= 1; val++) {
            fresh(lv, val);
            assert(pmic_gpio_set_mux(&ctrl, PMIC_GPIO_FUNC_INDEX_NORMAL, 6) == 0);
            assert(count == (lv ? 4 : 2)); check_value(lv, val);
            count = 0;
            assert(pmic_gpio_config_set(&ctrl, 6, cfg, 5) == 0);
            assert(count == (lv ? 8 : 6)); check_value(lv, val);
            assert(addresses[0] == PMIC_GPIO_REG_DIG_VIN_CTL && addresses[4] == PMIC_GPIO_REG_MODE_CTL);
            assert(map.regs[PMIC_GPIO_REG_DIG_VIN_CTL] == 1);
            assert(map.regs[PMIC_GPIO_REG_DIG_PULL_CTL] == PMIC_GPIO_PULL_DISABLE);
            assert(map.regs[PMIC_GPIO_REG_DIG_OUT_CTL] == 2);
            assert(pad.input_enabled && pad.output_enabled);
            count = 0;
            /* Active-low translation is mocked at the descriptor boundary. */
            assert(pmic_gpio_direction_output(&state.chip, 6, !1) == 0);
            check_value(lv, 0);
            count = 0;
            assert(pmic_gpio_set(&state.chip, 6, !0) == 0); check_value(lv, 1);
            count = 0;
            assert(pmic_gpio_set(&state.chip, 6, !1) == 0); check_value(lv, 0);

            fresh(lv, val); pad.num_sources = 1;
            assert(pmic_gpio_config_set(&ctrl, 6, cfg, 5) == -EINVAL && count == 0);
            for (int fail = 1; fail <= (lv ? 4 : 2); fail++) {
                fresh(lv, val); fail_at = fail;
                assert(pmic_gpio_set_mux(&ctrl, PMIC_GPIO_FUNC_INDEX_NORMAL, 6) == -EIO);
                assert(count == fail);
            }
            for (int fail = 1; fail <= (lv ? 8 : 6); fail++) {
                fresh(lv, val); fail_at = fail;
                assert(pmic_gpio_config_set(&ctrl, 6, cfg, 5) == -EIO && count == fail);
                fresh(lv, val); fail_at = fail;
                assert(pmic_gpio_direction_output(&state.chip, 6, !1) == -EIO && count == fail);
                fresh(lv, val); fail_at = fail;
                assert(pmic_gpio_set(&state.chip, 6, !0) == -EIO && count == fail);
                fresh(lv, val); fail_at = fail;
                assert(pmic_gpio_set(&state.chip, 6, !1) == -EIO && count == fail);
            }
        }
    }
    printf("SPMI_HOST_PASS %d scenarios (mocked register writes)\n", scenarios);
    return 0;
}
'''
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('kernel', type=Path)
    ap.add_argument('output', type=Path)
    a = ap.parse_args()
    path = a.kernel / 'drivers/pinctrl/qcom/pinctrl-spmi-gpio.c'
    raw = path.read_text()
    # Original macros, types and exact function bodies. Omit unrelated registration.
    definitions = raw[raw.index('#define PMIC_GPIO_ADDRESS_RANGE'):raw.index('static const struct pinconf_generic_params')]
    header = (a.kernel / 'include/dt-bindings/pinctrl/qcom,pmic-gpio.h').read_text()
    strength = '\n'.join(x for x in header.splitlines() if x.startswith('#define PMIC_GPIO_STRENGTH_') or re.match(r'#define\s+PMIC_GPIO_PULL_UP_', x))
    assert 'PMIC_GPIO_STRENGTH_MED' in strength
    funcs = ''.join(extract(raw, n) for n in ('pmic_gpio_write', 'pmic_gpio_set_mux', 'pmic_gpio_config_set', 'pmic_gpio_direction_output', 'pmic_gpio_set'))
    a.output.mkdir(parents=True, exist_ok=True)
    c = a.output / 'spmi-harness.c'
    c.write_text(SHIM + strength + '\n' + definitions + funcs + CASES)
    exe = a.output / 'spmi-harness'
    subprocess.run(['gcc', '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-sign-compare',
                    '-Wno-unused-parameter', '-fsanitize=address,undefined', '-g',
                    '-o', str(exe), str(c)], check=True)
    print('SPMI source SHA256', hashlib.sha256(path.read_bytes()).hexdigest(), flush=True)
    subprocess.run([str(exe)], check=True)
if __name__ == '__main__':
    main()
