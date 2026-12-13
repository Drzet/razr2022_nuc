#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Disposable GPIO7 candidate plus compiled-instance audit. No phone images."""
import argparse
import copy
import difflib
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

DTS = 'arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts'
DTS_BLOB = 'ec18c56899f5a95394b2e9e839b0b2c24314dd14'
R49_SHA = '2a0ba9558018ec4ca96f73e8780b095c271d95b109a433bba7030c11f2ba0767'
LINK = '\t\treset-gpios = <&pm8350c_gpios 7 GPIO_ACTIVE_LOW>;\n'
PAD = '''
&pm8350c_gpios {
	oneli_eusb2_reset_n: eusb2-reset-n-state {
		pins = "gpio7";
		function = "normal";
		power-source = <1>;
		qcom,drive-strength = <2>;
		bias-disable;
		input-enable;
		output-enable;
	};
};
'''

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def prepare(kernel, output):
    path = kernel / DTS
    raw = path.read_bytes()
    assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == DTS_BLOB
    before = raw.decode()
    assert before.count(LINK) == 1 and 'oneli_eusb2_reset_n' not in before
    after = before.replace(LINK, LINK + '\t\tpinctrl-names = "default";\n\t\tpinctrl-0 = <&oneli_eusb2_reset_n>;\n') + PAD
    patch = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                        'a/' + DTS, 'b/' + DTS))
    output.mkdir(parents=True, exist_ok=True)
    (output / 'gpio7-candidate.patch').write_text(patch)
    path.write_text(after)
    print('GPIO7 source candidate', sha(raw), sha(path.read_bytes()))

def verify(dtb, parser, summary, output):
    r48 = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'round48-reset.py'))
    api = r48['load_parser'](parser)
    raw = summary.read_bytes()
    assert sha(raw) == R49_SHA
    r49 = json.loads(raw)['usb']
    n = api['parse_fdt'](dtb.read_bytes())
    pm, ptn, hs, dwc, state = [r48[x] for x in ('PMIC','PTN','HS','DWC','STATE')]
    check = r48['check']
    assert check(n, api, markers=False) == state
    assert not any(k in n['/'].props for k in r48['MARKERS'])
    prop = n[state].props
    for k, v in r49['state_properties_hex'].items():
        if k != 'phandle':
            assert prop[k].hex() == v, k
    ph = {api['onecell'](x, 'phandle'):x for x in n.values() if 'phandle' in x.props}
    readback = {}
    for path, keys in ((ptn, ('vdd1v8-supply','vdd3v3-supply')), (hs, ('vdd-supply','vdda12-supply'))):
        expected = ('oneli-s10b-radio-io-usb-dp','oneli-l2b-usb-dp') if path == ptn else ('oneli-l5b-ufs-phy','oneli-l10c-ufs-pll')
        for key, name in zip(keys, expected):
            cells = api['u32'](n[path].props[key])
            assert len(cells) == 1
            supply = ph[cells[0]]
            assert r48['active'](supply) and supply.props['regulator-name'] == name.encode() + b'\0'
            readback[key] = {'provider':supply.path,'name':name}
    assert n[dwc].props['compatible'].hex() == r49['controller_compatible_hex']
    assert n[dwc].props['dr_mode'] == b'peripheral\0'
    assert n[dwc].props['maximum-speed'] == b'high-speed\0'
    assert n[dwc].props['phy-names'] == b'usb2-phy\0'
    assert 'usb-role-switch' not in n[dwc].props
    cases = []
    for path,key,value,reason in (
        (ptn,'pinctrl-0',None,'missing reset pinctrl'),
        (ptn,'reset-gpios',r48['cells'](api['onecell'](n[pm],'phandle'),7,0),'wrong reset polarity'),
        (state,'output-low',b'','unexpected reset pad property/child'),
        (state,'power-source',r48['cells'](0),'reset pad power-source'),
        (hs,'phys',r48['cells'](api['onecell'](n[hs],'phandle')),'wrong link phys '+hs),
    ):
        bad = copy.deepcopy(n)
        if value is None:
            del bad[path].props[key]
        else:
            bad[path].props[key] = value
        try:
            check(bad,api,markers=False)
        except ValueError as e:
            assert str(e) == reason, str(e)
            cases.append(reason)
        else:
            raise AssertionError('unexpected acceptance: '+reason)
    out = {'scope':'compiled disposable DTB, no hardware', 'dtb_sha256':sha(dtb.read_bytes()),
           'r49_summary_sha256':sha(raw), 'reset_provider':pm,
           'reset_gpios':api['u32'](n[ptn].props['reset-gpios']),
           'pinctrl_0':api['u32'](n[ptn].props['pinctrl-0']),
           'state':state, 'state_properties_hex':{k:v.hex() for k,v in prop.items()},
           'repeater':ptn, 'hsphy':hs, 'controller':dwc, 'supplies':readback,
           'negative_controls':cases}
    (output/'gpio7-readback.json').write_text(json.dumps(out,indent=2)+'\n')
    print('GPIO7_COMPILED_GRAPH_PASS', len(cases), 'negative controls')

def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('mode', choices=('prepare','verify'))
    a.add_argument('input', type=Path)
    a.add_argument('output', type=Path)
    a.add_argument('--parser',type=Path)
    a.add_argument('--summary',type=Path)
    args = a.parse_args()
    if args.mode == 'prepare':
        prepare(args.input,args.output)
    else:
        verify(args.input,args.parser,args.summary,args.output)
if __name__ == '__main__':
    main()
