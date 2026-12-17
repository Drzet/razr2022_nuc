#!/usr/bin/env python3
"""Source-only checks for the Boot-owned staged DP transport fragment.

Usage: python3 check_transport_source.py BASE_DTS SM8450_DTSI SM8475_DTSI TRANSPORT_DTSI
This is not dtc, schema validation, firmware validation, or a live test.
"""
import argparse
import re
from pathlib import Path


def clean(src):
    return re.sub(r'/\*.*?\*/|//[^\n]*', '', src, flags=re.S)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def match(src, pattern, message):
    require(re.search(pattern, src) is not None, message)


def block(src, pattern):
    m = re.search(pattern + r'\s*\{', src)
    require(m is not None, f'missing block: {pattern}')
    start, depth = m.end(), 1
    for i in range(start, len(src)):
        if src[i] == '{':
            depth += 1
        elif src[i] == '}':
            depth -= 1
            if depth == 0:
                return src[start:i]
    raise ValueError(f'unclosed block: {pattern}')


def endpoint(src, label, remote, override=False):
    pattern = (r'&' + label if override else r'\b' + label + r'\s*:\s*endpoint')
    match(block(src, pattern), r'\bremote-endpoint\s*=\s*<&' + remote + r'>\s*;',
          f'endpoint {label} must link to {remote}')


def validate(base, soc, sm8475, tr):
    base, soc, sm8475, tr = map(clean, (base, soc, sm8475, tr))
    conn = block(tr, r'&\{/pmic-glink\}')
    sbu_conn = block(tr, r'&\{/pmic-glink/connector@0\}')
    for n, label in [(0, 'usb_hs_connector'), (1, 'oneli_dp_usb_ss')]:
        node = block(conn, rf'\bport@{n}')
        match(node, rf'\b{label}\s*:\s*endpoint', f'connector port {n}')
    match(block(sbu_conn, r'\bport@2'), r'\boneli_connector_sbu\s*:\s*endpoint',
          'connector port 2 must be AUX')
    for a, b in [('usb_hs_connector', 'usb_1_dwc3_hs'),
                 ('oneli_dp_usb_ss', 'oneli_ps5169_out'),
                 ('oneli_connector_sbu', 'oneli_sbu_in')]:
        endpoint(tr, a, b)
        endpoint(tr, b, a)
    endpoint(tr, 'oneli_ps5169_in', 'usb_1_qmpphy_out')
    endpoint(tr, 'usb_1_qmpphy_out', 'oneli_ps5169_in', override=True)
    endpoint(soc, 'usb_1_qmpphy_dp_in', 'mdss_dp0_out')
    endpoint(soc, 'mdss_dp0_out', 'usb_1_qmpphy_dp_in')
    match(sm8475, r'&usb_1_qmpphy\s*\{\s*compatible\s*=\s*"qcom,sm8475-qmp-usb3-dp-phy"',
          'SM8475 QMP binding changed')
    # These are the four transport GPIO uses, plus the inherited PTN reset.
    all_gpio = re.findall(r'\b[a-z0-9-]+-gpios\s*=\s*<&tlmm\s+(\d+)\s+([A-Z_]+)>', base + tr)
    for pin, polarity in [(2, 'GPIO_ACTIVE_LOW'), (71, 'GPIO_ACTIVE_HIGH'),
                          (19, 'GPIO_ACTIVE_HIGH'), (91, 'GPIO_ACTIVE_HIGH')]:
        require([flag for n, flag in all_gpio if int(n) == pin] == [polarity],
                f'TLMM{pin} has missing, duplicate or wrong-polarity GPIO consumer')
    require(not re.search(r'&tlmm\s+91\b', tr), 'transport must leave GLINK orientation owner alone')
    match(base, r'reset-gpios\s*=\s*<&pm8350c_gpios\s+7\s+GPIO_ACTIVE_LOW>',
          'base PM8350C PTN reset changed')
    match(base, r'gpio-reserved-ranges\s*=\s*<28\s+4>\s*,\s*<36\s+4>',
          'base reserved range changed')
    match(block(soc, r'\bqup_i2c18_data_clk\s*:\s*[\w-]+'), r'pins\s*=\s*"gpio68"\s*,\s*"gpio69"',
          'I2C18 pin assignment changed')
    sbu = block(tr, r'\boneli_sbu_mux\s*:\s*sbu-mux')
    match(sbu, r'vcc-supply\s*=\s*<&oneli_l2b>', 'AUX supply must be shared L2B')
    match(base, r'vdd3v3-supply\s*=\s*<&oneli_l2b>', 'PTN supply changed')
    match(base, r'\boneli_l2b\s*:\s*ldo2', 'shared L2B provider missing')
    retimer = block(tr, r'\boneli_ps5169\s*:\s*retimer@30')
    require(not re.search(r'\bport@2\b', retimer), 'AUX is independent, not a PS5169 endpoint')
    match(retimer, r'vcc-supply\s*=\s*<&oneli_s10b>', 'PS5169 VCC mismatch')
    match(retimer, r'vio-supply\s*=\s*<&oneli_l8c>', 'PS5169 VIO mismatch')
    dwc = block(tr, r'&usb_1')
    match(dwc, r'maximum-speed\s*=\s*"high-speed"', 'USB2-only invariant')
    match(dwc, r'role-switch-default-mode\s*=\s*"peripheral"', 'default peripheral invariant')
    match(dwc, r'phys\s*=\s*<&usb_1_hsphy>', 'USB2 PHY invariant')
    require(not re.search(r'\b(?:vbus-supply|source-pdos)\b', tr), 'no new VBUS policy')
    require(not re.search(r'\bfsa4480\b', tr, re.I), 'no FSA4480 enablement')
    require(not re.search(r'&(?:mdss(?:_\w+)?|dispcc|usb_1_qmpphy)\s*\{', tr),
            'transport must not enable Display-owned PHY/DRM nodes')
    # Fragment references should resolve in these source inputs. This is a
    # lexical check; actual DTS overlay merge/deletion needs dtc.
    labels = set(re.findall(r'\b([A-Za-z_]\w*)\s*:', base + soc + sm8475 + tr))
    refs = set(re.findall(r'&([A-Za-z_]\w*)', tr))
    require(refs <= labels, 'unresolved source labels: ' + ', '.join(sorted(refs - labels)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('soc', type=Path)
    parser.add_argument('sm8475', type=Path)
    parser.add_argument('transport', type=Path)
    args = parser.parse_args()
    inputs = [p.read_text() for p in (args.base, args.soc, args.sm8475, args.transport)]
    validate(*inputs)
    print('PASS staged transport source contract')
    original = inputs[-1]
    mutations = [
        ('AUX polarity', '2 GPIO_ACTIVE_LOW', '2 GPIO_ACTIVE_HIGH'),
        ('missing reciprocal edge', 'remote-endpoint = <&oneli_sbu_in>;', ''),
        ('duplicate orientation GPIO owner', 'enable-gpios = <&tlmm 19', 'enable-gpios = <&tlmm 91'),
        ('USB speed drift', '"high-speed"', '"super-speed"'),
        ('PS5169 VIO rail drift', 'vio-supply = <&oneli_l8c>', 'vio-supply = <&oneli_s10b>'),
        ('forced VBUS policy', 'role-switch-default-mode = "peripheral";',
         'role-switch-default-mode = "peripheral"; vbus-supply = <&oneli_l2b>;'),
    ]
    for name, before, after in mutations:
        require(before in original, f'fixture no longer applies: {name}')
        try:
            validate(*inputs[:-1], original.replace(before, after, 1))
        except ValueError as exc:
            print(f'PASS expected rejection: {name}: {exc}')
        else:
            raise ValueError(f'negative fixture accepted: {name}')
    print(f'TRANSPORT_SOURCE_PASS 1 positive, {len(mutations)} negative fixtures')


if __name__ == '__main__':
    main()
