#!/usr/bin/env python3
"""Round 12 metadata-only evidence checks; never construct or write a DTB."""
import argparse
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('r10', Path(__file__).with_name('test-oneli-dt-selection-compat.py'))
r10 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r10)
# Owner-reported stock values, STATUS.md at pinned coordinator revision.
STATUS_REF = '498dcf445411f2df48113407fb116134973b32d7'
OBSERVED = dict(soc_id=530, revision='1.0', hw_platform='MTP', platform_version=65536,
                platform_subtype_id=0, platform_oem_variant_id=None, pmic_model=65583,
                pmic_die_revision=131072, dtb_idx=0, dtbo_idx=3, hwrev=0xc000)


def coverage_upper_bound(width):
    # Model the maximum number of required model comparisons performed by
    # the loop, NOT a valid property width or a proposed tuple. None = absent.
    return sum(1 << (20 + 2*i) for i in range(min(width or 0, 16)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('producer', type=Path)
    ap.add_argument('evidence', type=Path)
    a = ap.parse_args()
    nodes = r10.check_inputs(a.producer, a.evidence)
    with r10.checked_zip(a.evidence, r10.ROUND9, 'SHA256SUMS') as z:
        idx = json.loads(z.read('abl-round9-targeted-index.json'))
        pc = {}
        for name in z.namelist():
            if name.endswith('disassembly.txt'):
                for line in z.read(name).decode().splitlines():
                    if len(line) > 10 and line[8:10] == '  ' and all(c in '0123456789abcdef' for c in line[:8]):
                        pc[int(line[:8], 16)] = ' '.join(line[10:].split())
    assert idx['literal_addresses']['0xcdfdb'] == 'qcom,pmic-id'
    assert idx['literal_addresses']['0xdf914'] == 'qcom,pmic-id-size'
    # Additional guards on the retained loop, not a re-extraction or emulator.
    for addr, op in {
        0x6e854:'cbz x8, #0x6e884', 0x6e884:'mov w8, #4',
        0x6e898:'lsl w9, w9, #2', 0x6e8bc:'cbz w8, #0x6e928',
        0x71e94:'mov w8, #0x80', 0x71ef4:'ldr w9, [sp, #0x64]',
        0x71efc:'b.hs #0x721f0', 0x71fa0:'and w9, w9, #0xffffff00',
        0x71fb0:'ldrb w9, [x8, x10]', 0x71fc8:'bl #0x633d8',
        0x71fd4:'b.ne #0x72008', 0x72018:'cbnz w8, #0x7204c',
        0x7202c:'add w8, w8, #0x13', 0x72054:'stur x8, [x9, #-0x10]',
        0x720bc:'b.hi #0x721dc', 0x7226c:'b.hs #0x7229c',
        0x72368:'b #0x71eb4', 0x7145c:'bl #0x65138',
    }.items():
        assert pc[addr] == op, (hex(addr), pc.get(addr), op)
    tests = []
    def expect(name, actual, expected):
        assert actual == expected, (name, actual, expected)
        tests.append(dict(case=name, result=actual))
    o = OBSERVED
    rev = [int(x) for x in o['revision'].split('.')]
    expect('revision word from observed major/minor', (rev[0]<<16)|rev[1], 0x10000)
    expect('observed SoC eligible against reference base0', r10.soc_eligible(r10.cells(r10.BASE_TUPLES[0]), o['soc_id']), True)
    expect('observed SoC ineligible against reference base1', r10.soc_eligible(r10.cells(r10.BASE_TUPLES[1]), o['soc_id']), False)
    expect('observed SoC eligible against reference PVT list', r10.soc_eligible(r10.cells(*r10.PVT_MSM), o['soc_id']), True)
    expect('base index correspondence only', r10.BASE_TUPLES[o['dtb_idx']], (530, 65536))
    expect('PVT index revision correspondence only', r10.OVERLAY_BOARDS[o['dtbo_idx']][1], o['hwrev'])
    expect('MTP source enum', {'MTP': 8}[o['hw_platform']], 8)
    expect('OEM variant absent is unknown', o['platform_oem_variant_id'], None)
    expect('platform subtype observed', o['platform_subtype_id'], 0)
    expect('separate chip subtype not measured', o.get('chip_subtype'), None)
    expect('PMIC exposed word', hex(o['pmic_model']), '0x1002f')
    expect('low-byte model projection only', o['pmic_model'] & 255, 47)
    expect('remaining bits of exposed word', o['pmic_model'] & 0xffffff00, 0x10000)
    expect('separate die revision word', hex(o['pmic_die_revision']), '0x20000')
    expect('ordered loader PMIC positions measured', o.get('ordered_loader_pmic_models'), None)
    expect('candidate lacks root PMIC property', nodes['/'].props.get('qcom,pmic-id'), None)
    expect('required PMIC model bits', r10.PMIC_BITS.bit_count(), 16)
    other = r10.FULL_MASK & ~r10.PMIC_BITS
    for n in (None, 1, 4, 15):
        expect(f'upper bound at width {n} cannot give all required model bits', r10.exact_mask(other | coverage_upper_bound(n)), False)
    expect('default width covers at most four positions', coverage_upper_bound(4).bit_count(), 4)
    expect('four model bits leave twelve required comparisons absent', (r10.PMIC_BITS & ~coverage_upper_bound(4)).bit_count(), 12)
    expect('unknown ordered live PMIC values not a mismatch', o.get('ordered_loader_pmic_models') is None, True)
    expect('stock overlay symbols missing', '/__symbols__' not in nodes, True)
    print(json.dumps(dict(status_ref=STATUS_REF, observed=o, tests=tests, tests_passed=len(tests),
                          full_live_match=None, standalone_prototype='NO_GO_missing_ordered_inputs_and_format_support',
                          scope='metadata only; no binary identity or handset boot claim'), indent=2))


if __name__ == '__main__':
    main()
