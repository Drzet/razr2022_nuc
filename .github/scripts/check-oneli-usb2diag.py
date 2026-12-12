#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Gate the assigned USB2 diagnostic; reuse existing config and FDT parsers."""
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

BASE_SHA = '4a4faf9c58b0a4e79ed96d63e9ded892fe6e48ec1c2a475a013cb7ef0516d227'
PROMOTE = {f'CONFIG_{n}' for n in ('I2C_QCOM_GENI', 'QCOM_GPI_DMA', 'PHY_NXP_PTN3222', 'PHY_SNPS_EUSB2')}
BUILTIN = 'I2C I2C_QCOM_GENI QCOM_GPI_DMA DMA_ENGINE PHY_NXP_PTN3222 PHY_SNPS_EUSB2 GENERIC_PHY REGMAP_I2C QCOM_GENI_SE SM_GCC_8450 QCOM_CLK_RPMH QCOM_COMMAND_DB REGULATOR_QCOM_RPMH PINCTRL_SM8450 PINCTRL_QCOM_SPMI_PMIC SPMI SPMI_MSM_PMIC_ARB GPIOLIB ARM_SMMU INTERCONNECT_QCOM_SM8450 USB_DWC3 USB_DWC3_QCOM USB_DWC3_DUAL_ROLE USB_GADGET USB_CONFIGFS_ACM CONFIGFS_FS'
MODULAR = 'USB_CONFIGFS USB_LIBCOMPOSITE USB_U_SERIAL USB_F_ACM PCI_PWRCTRL_PWRSEQ'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def delta(old, new):
    changed = {k: (old.get(k), new.get(k)) for k in old.keys() | new.keys() if old.get(k) != new.get(k)}
    need(changed == {k: ('m', 'y') for k in PROMOTE}, f'unreviewed Kconfig delta: {changed}')
    return changed


def check_edge(refs, consumer, prop, provider, args):
    actual = [r for r in refs if r['consumer'] == consumer and r['property'] == prop]
    need(len(actual) == 1 and actual[0]['provider'] == provider and actual[0]['args'] == args and actual[0]['provider_active'], f'wrong/disabled supplier: {consumer} {prop}: {actual}')


def fixture():
    old = {k: 'm' for k in PROMOTE}
    new = {k: 'y' for k in PROMOTE}
    delta(old, new)
    for wrong in (old, {**new, 'CONFIG_NEW': 'y'}):
        try:
            delta(old, wrong)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid config accepted')
    ref = dict(consumer='phy', property='clocks', provider='gcc', args=[31], provider_active=True)
    check_edge([ref], 'phy', 'clocks', 'gcc', [31])
    for wrong in ([], [{**ref, 'args': [175]}], [{**ref, 'provider_active': False}], [ref, ref]):
        try:
            check_edge(wrong, 'phy', 'clocks', 'gcc', [31])
        except ValueError:
            pass
        else:
            raise AssertionError('invalid clock edge accepted')
    print('USB2_GATE_FIXTURES_PASS')


def main():
    if sys.argv[1:] == ['--self-test']:
        fixture()
        return
    base, config, dtb, kernel, evidence, audit = map(Path, sys.argv[1:])
    c = load('reduced_check', Path('pinned-boot/scripts/check-oneli-reduced-config.py'))
    old, new = c.config(base), c.config(config)
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / 'config.diff').write_text(''.join(difflib.unified_diff(base.read_text().splitlines(True), config.read_text().splitlines(True), fromfile='accepted-december-reduced', tofile='usb2diag')))
    need(hashlib.sha256(base.read_bytes()).hexdigest() == BASE_SHA, 'wrong December baseline')
    (evidence / 'config-delta.json').write_text(json.dumps(delta(old, new), indent=2, sort_keys=True) + '\n')
    required = {**c.REQUIRED, **{f'CONFIG_{n}': 'y' for n in BUILTIN.split()}, **{f'CONFIG_{n}': 'm' for n in MODULAR.split()}}
    c.demand(new, required, 'USB2, radio and QEMU contract')
    f = load('fdt_audit', audit)
    nodes = f.parse_fdt(dtb.read_bytes())
    refs, errors = f.phandle_report(nodes)
    regions, overlaps = f.memory_report(nodes)
    gpu = f.gpu_report(nodes)
    (evidence / 'fdt-graph.json').write_text(json.dumps(dict(refs=refs, errors=errors, reservations=regions, overlaps=overlaps, gpu=gpu), indent=2) + '\n')
    need(not errors and not overlaps, 'FDT phandle or reservation errors')
    known = {x['start']: x['size'] for x in regions}
    need(known.get(0x85700000) == 0x2800000 and known.get(0x9fd00000) == 0x700000, 'oneli reservation changed')
    soc = '/soc@0'
    gcc = soc + '/clock-controller@100000'
    rsc = soc + '/rsc@17a00000'
    rpmh = rsc + '/clock-controller'
    qup = soc + '/geniqup@9c0000'
    i2c = qup + '/i2c@994000'
    repeater = i2c + '/phy@4f'
    hs, dwc = soc + '/phy@88e3000', soc + '/usb@a600000'
    tlmm = soc + '/pinctrl@f100000'
    pmic_gpio = soc + '/spmi@c400000/pmic@2/gpio@8800'
    rails = {n: rsc + p for n, p in dict(l2b='/regulators-0/ldo2', l5b='/regulators-0/ldo5', l10c='/regulators-1/ldo10', s10b='/regulators-0/smps10', s11b='/regulators-0/smps11', s12b='/regulators-0/smps12', bob='/regulators-1/bob').items()}
    def cells(path, prop): return f.u32(nodes[path].props[prop])
    def strs(path, prop): return f.strlist(nodes[path].props[prop])
    def edge(path, prop, provider, args=()): check_edge(refs, path, prop, provider, list(args))
    def ph(path): return f.onecell(nodes[path], 'phandle')
    for path in [gcc, rpmh, qup, i2c, repeater, hs, dwc, pmic_gpio, soc + '/dma-controller@900000', *rails.values()]:
        need(nodes[path].effective, 'disabled supplier or transport: ' + path)
    for path in ['/pmic-glink', soc + '/phy@88e8000', soc + '/ufshc@1d84000', soc + '/phy@1d80000', soc + '/clock-controller@af00000', rsc + '/regulators-0/ldo7', rsc + '/regulators-0/ldo9']:
        need(not nodes[path].effective, 'inactive subsystem enabled: ' + path)
    need(strs(dwc, 'dr_mode') == ['peripheral'] and strs(dwc, 'maximum-speed') == ['high-speed'] and strs(dwc, 'phy-names') == ['usb2-phy'], 'DWC3 fixed HS contract')
    need('usb-role-switch' not in nodes[dwc].props and 'qcom,select-utmi-as-pipe-clk' in nodes[dwc].props and dwc + '/ports' not in nodes, 'role/graph/UTMI contract')
    edge(dwc, 'phys', hs)
    edge(hs, 'phys', repeater)
    need(strs(hs, 'clock-names') == ['ref'], 'single PHY ref name')
    edge(hs, 'clocks', gcc, [31])
    need(cells(dwc, 'clocks')[-2:] == [ph(gcc), 175] and strs(dwc, 'clock-names')[-1] == 'xo', 'distinct DWC3 reference gate')
    need(strs(gcc, 'clock-names')[0] == 'bi_tcxo' and cells(gcc, 'clocks')[:2] == [ph(rpmh), 0], 'GCC bi_tcxo path')
    edge(rpmh, 'clocks', '/clocks/xo-board')
    need(cells('/clocks/xo-board', 'clock-frequency') == [76800000], 'XO nominal rate')
    src = (kernel / 'drivers/clk/qcom/gcc-sm8450.c').read_text()
    gate = src.split('static struct clk_branch gcc_eusb3_0_clkref_en = {', 1)[1].split('\n};', 1)[0]
    need('.fw_name = "bi_tcxo"' in gate and '.num_parents = 1' in gate and '0x9c00c' in gate, 'clock source parent/gate missing')
    rpmh_src = (kernel / 'drivers/clk/qcom/clk-rpmh.c').read_text()
    rate_map = rpmh_src.split('sm8450_rpmh_clocks[] = {', 1)[1].split('\n};', 1)[0]
    need(re.search(r'\[RPMH_CXO_CLK\]\s*= &clk_rpmh_bi_tcxo_div4.hw', rate_map), 'RPMh /4 reference source')
    need(strs(repeater, 'compatible') == ['nxp,ptn3222'] and strs(repeater, 'nxp,usb2-tuning-profile') == ['motorola,oneli'] and cells(repeater, 'reg') == [0x4f], 'PTN identity/profile')
    need(cells(repeater, 'reset-gpios') == [ph(pmic_gpio), 7, 1], 'PTN reset provider/polarity')
    need(cells('/pmic-glink', 'orientation-gpios') == [ph(tlmm), 91, 0], 'GPIO91 ownership')
    need(strs(tlmm + '/qup-i2c5-data-clk-state', 'pins') == ['gpio206', 'gpio207'] and strs(tlmm + '/qup-i2c5-data-clk-state', 'function') == ['qup5'], 'I2C pinctrl')
    edge(i2c, 'pinctrl-0', tlmm + '/qup-i2c5-data-clk-state')
    dma = [r for r in refs if r['consumer'] == i2c and r['property'] == 'dmas']
    need(len(dma) == 2 and all(r['provider'] == soc + '/dma-controller@900000' and r['provider_active'] and r['args'][1] == 5 for r in dma), 'I2C DMA transport')
    for path, prop, name in [(hs, 'vdd-supply', 'l5b'), (hs, 'vdda12-supply', 'l10c'), (repeater, 'vdd1v8-supply', 's10b'), (repeater, 'vdd3v3-supply', 'l2b'), (rsc + '/regulators-0', 'vdd-l2-l7-supply', 'bob'), (rsc + '/regulators-0', 'vdd-l3-l5-supply', 's11b'), (rsc + '/regulators-1', 'vdd-l10-supply', 's12b')]:
        edge(path, prop, rails[name])
    for name, lo, hi, mode in [('l5b', 880000, 880000, 3), ('l10c', 1200000, 1200000, 3), ('l2b', 2700000, 3300000, 3), ('bob', 3320000, 3960000, 2)]:
        p = rails[name]
        need(cells(p, 'regulator-min-microvolt') == [lo] and cells(p, 'regulator-max-microvolt') == [hi] and cells(p, 'regulator-initial-mode') == [mode], 'rail constraint: ' + name)
    need(not any(k.endswith('-supply') for k in nodes[rails['bob']].props), 'invented B_PLUS parent')
    suspicious = [r for r in refs if r['consumer_active'] and not r['provider_active']]
    # Existing optional GCC inputs to disabled PHYs are the prior accepted audit exception.
    need(all(r['consumer'] == gcc and r['property'] == 'clocks' and r['provider'] in (soc + '/phy@1c0e000', soc + '/phy@1d80000', soc + '/phy@88e8000') for r in suspicious), f'new disabled dependency: {suspicious}')
    # Reuse radio checker with precisely the intentionally enabled I2C5 exception.
    radio = (kernel / 'scripts/razr/check-oneli-wireless-staging.py').read_text()
    old_guard = 'soc + "/geniqup@9c0000/i2c@994000",'
    need(radio.count(old_guard) == 1, 'radio checker unexpected revision')
    adapted = evidence / 'radio-check-usb2.py'
    adapted.write_text(radio.replace(old_guard, ''))
    subprocess.run([sys.executable, str(adapted), str(dtb), str(config)], check=True)
    print('USB2_CONFIG_AND_FDT_GRAPH_PASS (nominal clock topology, not measured rate)')


if __name__ == '__main__':
    main()
