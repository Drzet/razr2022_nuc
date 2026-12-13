#!/usr/bin/env python3
"""Compare static reserved spans. No claim about live DDR, ownership or fixups."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy
from oneli_native_check import DTB, sha
from oneli_recovery import require

PARSER = '9101b845162c1c24caa5a20b98f7025099143391007f9d2fbcf49e6c76e5d535'
STOCK = 'bd6eec87bf40abe558f7ea21cbb2650e2ec0cf49102977b6f18f5fe0ba3500e7'


def classify(start, end, regions):
    cursor = start
    for first, last in sorted(regions):
        if last <= cursor or first >= end:
            continue
        if first > cursor:
            return 'partial'
        cursor = max(cursor, last)
        if cursor >= end:
            return 'covered'
    return 'partial' if cursor > start else 'absent'


def compare(parser, native):
    require(sha(parser.read_bytes()) == PARSER, 'wrong parser')
    require(sha(native) == DTB, 'wrong native DTB')
    dt = runpy.run_path(str(parser))
    nodes = dt['parse_fdt'](native)
    regions, overlaps = dt['memory_report'](nodes)
    active = [(r['start'], r['end']) for r in regions if r['active']]
    nomap = [(r['start'], r['end']) for r in regions if r['active'] and r['no_map']]
    stock = (Path(__file__).resolve().parents[1] /
             'docs/boot/evidence/oneli-stock-composed-pvt3-2026-12-13.json').read_bytes()
    require(sha(stock) == STOCK, 'wrong stock report')
    rows = []
    for item in json.loads(stock)['reserved_memory'][1:]:
        cells = item['cells'].get('reg', [])
        require(len(cells) % 4 == 0, 'unexpected reg encoding')
        if item['status'] not in ('ok', 'okay'):
            continue
        for i in range(0, len(cells), 4):
            ah, al, sh, sl = cells[i:i+4]
            start, size = (ah << 32) + al, (sh << 32) + sl
            if size:
                rows.append(dict(path=item['path'], start=hex(start), size=hex(size),
                                 coverage=classify(start, start+size, active),
                                 no_map=classify(start, start+size, nomap) if item['no_map'] else None))
    return dict(native_active_spans=len(active), native_overlap_pairs=len(overlaps),
                fixed_stock_coverage=Counter(r['coverage'] for r in rows),
                stock_no_map_coverage=Counter(r['no_map'] for r in rows if r['no_map']),
                spans=rows)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('parser', type=Path)
    cli.add_argument('native_dtb', type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(args.parser, args.native_dtb.read_bytes()), indent=2))
