#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Round 48 host fixture, no live devices, firmware, or output DTB."""
import argparse
import copy
import hashlib
import struct
import zipfile
from pathlib import Path

PARSER_PREFIX = '26b45adbd1b65c97447b91d02366fdfe4dd1c389ae916bd7b99784eb720b942c'
DTB_SHA = 'a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2'
ZIP_SHA = 'a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279'
PMIC = '/soc@0/spmi@c400000/pmic@2/gpio@8800'
PTN = '/soc@0/geniqup@9c0000/i2c@994000/phy@4f'
HS = '/soc@0/phy@88e3000'
DWC = '/soc@0/usb@a600000'
TLMM = '/soc@0/pinctrl@f100000'
STATE = PMIC + '/eusb2-reset-n-state'
MARKERS = {'oneli,native-base': b'round47-native-base-v1\0',
           'oneli,native-overlay': b'round47-pvt-c000-v1\0'}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def cells(*values):
    return struct.pack('>' + 'I' * len(values), *values)


def load_parser(path):
    # Reuse only the pinned parser and phandle-report prefix, not its obsolete
    # minimal-boot CLI (which intentionally forbids USB). No new FDT parser.
    raw = path.read_bytes().split(b'def memory_report(nodes):', 1)[0]
    need(sha(raw) == PARSER_PREFIX, 'wrong pinned parser prefix')
    api = {'__name__': 'round48_pinned_parser'}
    exec(compile(raw, str(path), 'exec'), api)
    return api


def active(n):
    return all(a.props.get('status') in (None, b'ok\0', b'okay\0')
               for a in ancestors(n))


def ancestors(n):
    while n is not None:
        yield n
        n = n.parent


def descendants(n):
    yield n
    for child in n.children:
        yield from descendants(child)


def state_props(ph):
    return {'phandle': cells(ph), 'pins': b'gpio7\0', 'function': b'normal\0',
            'power-source': cells(1), 'qcom,drive-strength': cells(2),
            'bias-disable': b'', 'input-enable': b'', 'output-enable': b''}


def check(nodes, api, markers=True):
    """Strict check for this selected graph, not a generic GPIO binding parser."""
    u32 = api['u32']
    for n in nodes.values():
        n.effective = active(n)
    if markers:
        for prop, expected in MARKERS.items():
            need(nodes['/'].props.get(prop) == expected, 'marker ' + prop)
    for path in (PMIC, PTN, HS, DWC):
        need(path in nodes and active(nodes[path]), 'inactive/missing ' + path)
    pm, ptn = nodes[PMIC], nodes[PTN]
    need(pm.props.get('compatible') == b'qcom,pm8350c-gpio\0qcom,spmi-gpio\0'
         and pm.props.get('gpio-controller') == b''
         and pm.props.get('#gpio-cells') == cells(2), 'wrong reset provider')
    need(ptn.props.get('compatible') == b'nxp,ptn3222\0'
         and ptn.props.get('reg') == cells(0x4f)
         and ptn.props.get('#phy-cells') == cells(0)
         and ptn.props.get('nxp,usb2-tuning-profile') == b'motorola,oneli\0', 'PTN contract')
    ph = {}
    for n in nodes.values():
        aliases = [u32(n.props[k]) for k in ('phandle', 'linux,phandle') if k in n.props]
        if aliases:
            need(len(aliases[0]) == 1 and aliases[0][0] not in (0, 0xffffffff)
                 and all(v == aliases[0] for v in aliases), 'malformed phandle')
            pid = aliases[0][0]
            need(pid not in ph, 'duplicate phandle')
            ph[pid] = n
    def resolve(pid):
        need(pid in ph, 'unresolved phandle')
        return ph[pid]
    reset = u32(ptn.props.get('reset-gpios', b''))
    need(len(reset) == 3, 'reset specifier length')
    need(resolve(reset[0]) is pm, 'wrong reset provider')
    need(reset[1] == 7, 'wrong reset pin')
    need(reset[2] == 1, 'wrong reset polarity')
    # Reuse the earlier graph traversal and exact-edge contract.
    refs, errors = api['phandle_report'](nodes)
    need(not errors, 'graph reference error: ' + '; '.join(errors))
    def edge(consumer, prop, provider):
        found = [r for r in refs if r['consumer'] == consumer and r['property'] == prop]
        need(len(found) == 1 and found[0]['provider'] == provider
             and found[0]['provider_active'] and found[0]['args'] == [], 'wrong link ' + prop + ' ' + consumer)
    edge(DWC, 'phys', HS)
    edge(HS, 'phys', PTN)
    need('pinctrl-0' in ptn.props and 'pinctrl-names' in ptn.props, 'missing reset pinctrl')
    need(ptn.props['pinctrl-names'] == b'default\0'
         and [k for k in ptn.props if k.startswith('pinctrl-') and k[8:].isdigit()] == ['pinctrl-0'],
         'reset default state contract')
    state_ref = u32(ptn.props['pinctrl-0'])
    need(len(state_ref) == 1, 'reset state specifier length')
    state = resolve(state_ref[0])
    need(state.parent is pm, 'wrong pinctrl provider')
    need(active(state), 'disabled reset pinctrl')
    edge(PTN, 'pinctrl-0', state.path)
    expected = state_props(state_ref[0])
    for key, value in expected.items():
        need(state.props.get(key) == value, 'reset pad ' + key)
    need(not state.children and set(state.props) <= set(expected) | {'status', 'linux,phandle'},
         'unexpected reset pad property/child')
    # A declaration alone is not ownership: examine active GPIO consumers,
    # local GPIO hogs and references to other states under this controller.
    for n in nodes.values():
        if not active(n):
            continue
        for key, raw in n.props.items():
            if key == 'gpios' and 'gpio-hog' in n.props:
                if n.parent is pm:
                    a = u32(raw)
                    need(len(a) % 2 == 0, 'malformed PMIC hog')
                    need(7 not in a[::2], 'conflicting GPIO hog')
                continue
            if key in ('gpio', 'gpios') or key.endswith(('-gpio', '-gpios')):
                a = u32(raw)
                j = 0
                while j < len(a):
                    pid = a[j]
                    j += 1
                    if pid == 0:
                        continue
                    provider = resolve(pid)
                    width = u32(provider.props.get('#gpio-cells', b''))
                    need(len(width) == 1 and 0 < width[0] <= len(a)-j, 'malformed GPIO reference')
                    if provider is pm and a[j] == 7:
                        need(n is ptn and key == 'reset-gpios', 'conflicting GPIO consumer')
                    j += width[0]
            if key.startswith('pinctrl-') and key[8:].isdigit():
                for pid in u32(raw):
                    if not pid:
                        continue
                    target = resolve(pid)
                    for group in descendants(target):
                        if pm in ancestors(group) and b'gpio7' in group.props.get('pins', b'').split(b'\0'):
                            need(n is ptn and key == 'pinctrl-0' and target is state,
                                 'conflicting pinctrl consumer')
    return state.path


def add(nodes, api, parent, name, props):
    node = api['Node'](name, nodes[parent])
    need(node.path not in nodes, 'fixture duplicate node')
    node.props = props
    nodes[parent].children.append(node)
    nodes[node.path] = node
    return node


def run(raw, api):
    need(len(raw) == 108326 and sha(raw) == DTB_SHA, 'wrong native DTB')
    baseline = api['parse_fdt'](raw)
    count = 0
    def reject(name, nodes, expected, markers=True):
        nonlocal count
        try:
            check(nodes, api, markers)
        except ValueError as exc:
            need(str(exc) == expected, name + ': wrong rejection: ' + str(exc))
        else:
            raise AssertionError(name + ': accepted invalid fixture')
        count += 1
        print('PASS', name, '->', expected)
    need(not any(k in baseline['/'].props for k in MARKERS), 'baseline unexpectedly marked')
    reject('pinned baseline gap', baseline, 'missing reset pinctrl', False)
    good = copy.deepcopy(baseline)
    good['/'].props.update(MARKERS)
    ph = max(api['onecell'](n, 'phandle', 0) for n in good.values()) + 1
    add(good, api, PMIC, 'eusb2-reset-n-state', state_props(ph))
    good[PTN].props.update({'pinctrl-names': b'default\0', 'pinctrl-0': cells(ph)})
    need(check(good, api) == STATE, 'corrected state')
    count += 1
    print('PASS corrected synthetic state')
    pm = api['onecell'](good[PMIC], 'phandle')
    tlmm = api['onecell'](good[TLMM], 'phandle')
    def mutate(name, path, key, value, reason):
        x = copy.deepcopy(good)
        if value is None:
            del x[path].props[key]
        else:
            x[path].props[key] = value
        reject(name, x, reason)
    mutate('wrong provider', PTN, 'reset-gpios', cells(tlmm, 7, 1), 'wrong reset provider')
    mutate('wrong pin', PTN, 'reset-gpios', cells(pm, 6, 1), 'wrong reset pin')
    mutate('wrong polarity', PTN, 'reset-gpios', cells(pm, 7, 0), 'wrong reset polarity')
    mutate('extra reset cells', PTN, 'reset-gpios', cells(pm, 7, 1, 0), 'reset specifier length')
    mutate('disabled pinctrl', STATE, 'status', b'disabled\0', 'disabled reset pinctrl')
    mutate('disabled PMIC ancestor', good[PMIC].parent.path, 'status', b'disabled\0', 'inactive/missing ' + PMIC)
    mutate('wrong pinctrl provider', PTN, 'pinctrl-0', cells(tlmm), 'wrong pinctrl provider')
    mutate('missing default link', PTN, 'pinctrl-0', None, 'missing reset pinctrl')
    mutate('wrong default name', PTN, 'pinctrl-names', b'sleep\0', 'reset default state contract')
    mutate('wrong pinctrl pin', STATE, 'pins', b'gpio6\0', 'reset pad pins')
    mutate('wrong power source', STATE, 'power-source', cells(0), 'reset pad power-source')
    mutate('wrong drive', STATE, 'qcom,drive-strength', cells(1), 'reset pad qcom,drive-strength')
    mutate('missing input enable', STATE, 'input-enable', None, 'reset pad input-enable')
    mutate('forced reset level', STATE, 'output-high', b'', 'unexpected reset pad property/child')
    mutate('wrong HS link', HS, 'phys', cells(api['onecell'](good[HS], 'phandle')), 'wrong link phys ' + HS)
    for key, expected in MARKERS.items():
        mutate('missing ' + key, '/', key, None, 'marker ' + key)
        mutate('stale ' + key, '/', key, b'stale\0', 'marker ' + key)
        mutate('unterminated ' + key, '/', key, expected[:-1], 'marker ' + key)
        mutate('duplicate ' + key, '/', key, expected + expected, 'marker ' + key)
        mutate('swapped ' + key, '/', key, next(v for k, v in MARKERS.items() if k != key), 'marker ' + key)
    for kind, props, parent, reason in (
        ('GPIO consumer', {'reset-gpios': cells(pm, 7, 1)}, '/', 'conflicting GPIO consumer'),
        ('GPIO hog', {'gpio-hog': b'', 'gpios': cells(7, 0), 'output-high': b''}, PMIC, 'conflicting GPIO hog'),
        ('pinctrl consumer', {'pinctrl-0': cells(ph)}, '/', 'conflicting pinctrl consumer'),
    ):
        x = copy.deepcopy(good)
        add(x, api, parent, 'round48-conflict', props)
        reject(kind, x, reason)
        x[(parent.rstrip('/') + '/round48-conflict')].props['status'] = b'disabled\0'
        need(check(x, api) == STATE, 'disabled ' + kind)
        count += 1
        print('PASS disabled', kind, 'ignored')
    x = copy.deepcopy(good)
    add(x, api, PMIC, 'other-state', state_props(ph + 1))
    add(x, api, '/', 'round48-other-state-user', {'pinctrl-0': cells(ph + 1)})
    reject('different pinctrl state for gpio7', x, 'conflicting pinctrl consumer')
    x = copy.deepcopy(good)
    add(x, api, '/', 'round48-other-gpio', {'reset-gpios': cells(tlmm, 7, 1)})
    need(check(x, api) == STATE, 'unrelated provider pin 7')
    count += 1
    print('PASS unrelated provider pin 7')
    print('ROUND48_USB_PASS', count, 'cases; fixture graph only')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('parser', type=Path)
    cli.add_argument('producer_zip', type=Path)
    args = cli.parse_args()
    need(sha(args.producer_zip.read_bytes()) == ZIP_SHA, 'wrong producer ZIP')
    with zipfile.ZipFile(args.producer_zip) as z:
        need(z.testzip() is None, 'ZIP CRC')
        run(z.read('release/sm8475-motorola-oneli.dtb'), load_parser(args.parser))
