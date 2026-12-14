#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepare and pack a header-v2 Oneli boot image that carries our own device tree.

Approach credit: yzddmr6/xiaomipad-6pro-mainline (MIT), tools/lib/abl-symbols.py
and abl-dtb-ids.py, which boot mainline Linux on SM8475 (Xiaomi liuqin) from
the vendor ABL. Independent implementation; no code copied.

prepare  native DTB + stock vendor_boot.img + stock dtbo.img -> ABL boot DTB
         1. mirror the root identity properties of the stock base DTB the
            loader accepts (default index 0), so private selection checks see
            exactly what they accepted before;
         2. export every label that a stock overlay or stock base can reference
            in /__symbols__, all pointing at one inert sink node with its own
            phandle, so the loader's mandatory DTBO apply succeeds and writes
            only into the sink;
         3. add a root marker and /chosen/bootargs;
         4. verify with libfdt's fdtoverlay that every DTBO entry applies, alone
            and cumulatively, and changes nothing outside the sink, /__symbols__
            and explicitly reported target-path fragments. Fail closed otherwise.
pack     kernel + ramdisk + ABL boot DTB -> header v2 boot image via the
         project's pinned AOSP mkbootimg, then independently unpacked and
         compared byte for byte.
ramdisk  build the deterministic newc initramfs for the PID 1 probe.

Host only. Never contacts a device. Outputs stay local; reports hold names,
counts and hashes, never stock bytes.
"""
import argparse
import gzip
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fdtlib import Fdt, FdtError, Node, dtbo_entries, split_concatenated  # noqa: E402

SINK = 'oneli-abl-overlay-sink'
MARKER = 'oneli,abl-sink-marker'
MARKER_VALUE = b'v1\0'
STRUCTURAL = {'#address-cells', '#size-cells', 'interrupt-parent', 'phandle', 'linux,phandle'}
AOSP_COMMIT = '7209a7164f1772db43f92928012c86a00f6202ff'
# Qualcomm header-v2 layout used by the Xiaomi liuqin images that boot.
V2 = dict(base='0x0', kernel_offset='0x8000', ramdisk_offset='0x1000000',
          tags_offset='0x100', dtb_offset='0x1f00000', pagesize='4096')


class Stop(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


def strings(value):
    return [s.decode('ascii', 'replace') for s in value.split(b'\0') if s]


# ---------------------------------------------------------------- inputs ----
def vendor_boot_dtbs(path, aosp):
    with tempfile.TemporaryDirectory() as d:
        run([sys.executable, '-E', '-s', str(Path(aosp) / 'unpack_bootimg.py'),
             '--boot_img', str(path), '--out', d])
        dtb = Path(d) / 'dtb'
        if not dtb.exists() or dtb.stat().st_size == 0:
            raise Stop('vendor_boot has no DTB section')
        return split_concatenated(dtb.read_bytes())


def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if p.returncode:
        raise Stop('%s failed: %s' % (Path(cmd[3] if cmd[0] == sys.executable else cmd[0]).name,
                                      (p.stderr or p.stdout).strip()[-400:]))
    return p


def overlay_info(fdt, index):
    """Labels referenced via __fixups__, and every fragment's target kind."""
    fix = fdt.root.child('__fixups__')
    labels, targets_by_fixup = set(), set()
    if fix is not None:
        for label, refs in fix.props.items():
            labels.add(label)
            for ref in strings(refs):
                path, prop, _ = (ref.split(':') + ['', ''])[:3]
                if prop == 'target':
                    targets_by_fixup.add(path)
    paths = []
    for frag in fdt.root.children:
        if frag.child('__overlay__') is None:
            continue
        fpath = '/' + frag.name
        if 'target-path' in frag.props:
            paths.append(strings(frag.props['target-path'])[0])
        elif 'target' in frag.props:
            if fpath not in targets_by_fixup:
                raise Stop('DTBO entry %d %s targets a raw phandle; cannot route it safely'
                           % (index, fpath))
        else:
            raise Stop('DTBO entry %d %s has no target' % (index, fpath))
    return labels, paths


# ---------------------------------------------------------------- prepare ---
def prepare(args):
    native = Fdt.parse(Path(args.native_dtb).read_bytes())
    root = native.root
    if root.child('__symbols__') is not None:
        raise Stop('native DTB already has /__symbols__; build it without -@')
    if root.child(SINK) is not None:
        raise Stop('native DTB already has /%s' % SINK)

    if args.vendor_boot_dtb:
        bases = split_concatenated(Path(args.vendor_boot_dtb).read_bytes())
    else:
        bases = vendor_boot_dtbs(args.vendor_boot, args.aosp)
    if not 0 <= args.stock_base_index < len(bases):
        raise Stop('stock base index %d not in 0..%d' % (args.stock_base_index, len(bases) - 1))
    base_trees = [Fdt.parse(b) for b in bases]
    overlays = dtbo_entries(Path(args.dtbo).read_bytes())
    overlay_trees = [Fdt.parse(o) for o in overlays]

    labels_fix, labels_base, target_paths = set(), set(), []
    for i, ov in enumerate(overlay_trees):
        lab, paths = overlay_info(ov, i)
        labels_fix |= lab
        target_paths += [(i, p) for p in paths]
    for b in base_trees:
        sym = b.root.child('__symbols__')
        if sym is not None:
            labels_base |= set(sym.props)
    union = sorted(labels_fix | labels_base)
    if not labels_fix:
        raise Stop('no stock overlay references a label; inputs look wrong')

    # 1. identity mirror
    stock_root = base_trees[args.stock_base_index].root
    mirrored, removed = [], []
    for k, v in stock_root.props.items():
        if k in STRUCTURAL or (k == 'compatible' and args.keep_native_compatible):
            continue
        if root.props.get(k) != v:
            mirrored.append(k)
        root.props[k] = v
    for k in list(root.props):
        if k not in stock_root.props and k not in STRUCTURAL and k != MARKER:
            if k == 'compatible' and args.keep_native_compatible:
                continue
            removed.append(k)
            del root.props[k]
    for prop in ('qcom,msm-id', 'qcom,board-id'):
        if prop not in root.props:
            raise Stop('stock base %d has no %s; wrong base?' % (args.stock_base_index, prop))

    # 2. marker, chosen, optional disables
    root.props[MARKER] = MARKER_VALUE
    chosen = root.child('chosen')
    if chosen is None:
        chosen = Node('chosen')
        root.children.append(chosen)
    chosen.props['bootargs'] = args.cmdline.encode('ascii') + b'\0'
    for path in args.disable or []:
        n = root.find(path)
        if n is None:
            raise Stop('--disable path not found: %s' % path)
        n.props['status'] = b'disabled\0'
    if root.find('/memory') is None:
        raise Stop('native DTB has no /memory node for loader fixups')

    # 3. sink + symbols
    sink = Node(SINK)
    sink.props['phandle'] = struct.pack('>I', native.max_phandle() + 1)
    root.children.append(sink)
    sym = Node('__symbols__')
    for label in union:
        sym.props[label] = ('/' + SINK).encode('ascii') + b'\0'
    root.children.append(sym)

    real_paths = sorted({p for _, p in target_paths if p != '/'})
    missing = [p for p in real_paths if root.find(p) is None]
    if missing:
        raise Stop('stock overlays use target-path to nodes absent from the native tree: '
                   + ', '.join(missing))

    out = native.to_bytes()
    Fdt.parse(out)  # round-trip sanity
    Path(args.out_dtb).write_bytes(out)

    root_frags = sum(1 for _, p in target_paths if p == '/')
    verify = verify_overlays(out, overlays, args.fdtoverlay, real_paths, root_frags > 0)
    report = {
        'tool': 'oneli_abl_sink.py prepare v1',
        'inputs': {'native_dtb_sha256': sha(Path(args.native_dtb).read_bytes()),
                   'dtbo_sha256': sha(Path(args.dtbo).read_bytes()),
                   'stock_bases': len(bases), 'stock_base_index': args.stock_base_index,
                   'dtbo_entries': len(overlays)},
        'symbols': {'from_overlay_fixups': len(labels_fix), 'from_stock_bases': len(labels_base),
                    'union': len(union)},
        'root': {'mirrored_or_changed': sorted(mirrored), 'removed': sorted(removed),
                 'compatible_mirrored': not args.keep_native_compatible},
        'target_path_fragments': {'root': root_frags, 'real_paths': real_paths},
        'disabled': args.disable or [],
        'verify': verify,
        'output_dtb_sha256': sha(out), 'output_dtb_bytes': len(out),
    }
    Path(args.report).write_text(json.dumps(report, indent=1) + '\n')
    print('PASS prepare: %d overlays apply alone and together; %d symbols -> /%s; output %s'
          % (len(overlays), len(union), SINK, sha(out)[:16]))
    return 0


def tree_props(blob):
    return {path: dict(n.props) for path, n in Fdt.parse(blob).root.walk()}


def allowed(path, real_paths):
    if path == '/__symbols__' or path == '/' + SINK or path.startswith('/' + SINK + '/'):
        return True
    return any(path == p or path.startswith(p.rstrip('/') + '/') for p in real_paths)


def verify_overlays(base_blob, overlays, fdtoverlay, real_paths, root_ok):
    before = tree_props(base_blob)
    seen = {'nodes': set(), 'root_props': set()}
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / 'base.dtb').write_bytes(base_blob)
        names = []
        for i, ov in enumerate(overlays):
            f = d / ('entry%03d.dtbo' % i)
            f.write_bytes(ov)
            names.append(str(f))
            run([fdtoverlay, '-i', str(d / 'base.dtb'), '-o', str(d / 'one.dtb'), str(f)])
            after = tree_props((d / 'one.dtb').read_bytes())
            check_diff(before, after, real_paths, root_ok, 'entry %d' % i, seen)
        run([fdtoverlay, '-i', str(d / 'base.dtb'), '-o', str(d / 'all.dtb')] + names)
        after = tree_props((d / 'all.dtb').read_bytes())
        check_diff(before, after, real_paths, root_ok, 'all entries', seen)
    return {'entries_applied_alone': len(overlays), 'cumulative_apply': 'ok',
            'new_root_nodes': sorted(seen['nodes']),
            'root_props_set_by_root_fragments': sorted(seen['root_props'])}


def check_diff(before, after, real_paths, root_ok, what, seen):
    for path, props in after.items():
        if path == '/' and props != before['/']:
            if not root_ok:
                raise Stop('%s changed root properties without a root fragment' % what)
            changed = {k for k in set(props) | set(before['/']) if props.get(k) != before['/'].get(k)}
            if MARKER in changed or 'qcom,msm-id' in changed or 'qcom,board-id' in changed:
                raise Stop('%s overwrote the marker or selection identity' % what)
            seen['root_props'] |= changed
            continue
        if path in before:
            if props != before[path] and not allowed(path, real_paths):
                raise Stop('%s changed real node %s' % (what, path))
        elif not allowed(path, real_paths):
            top = '/' + path.strip('/').split('/')[0]
            if top in before or not root_ok:
                raise Stop('%s added node %s outside the sink' % (what, path))
            seen['nodes'].add(top)
    for path in before:
        if path not in after:
            raise Stop('%s removed node %s' % (what, path))


# ---------------------------------------------------------------- ramdisk ---
def newc(entries):
    """entries: (name, mode, data, rdev_major, rdev_minor); deterministic newc cpio."""
    out = bytearray()

    def rec(ino, name, mode, data, maj, mino):
        nb = name.encode() + b'\0'
        hdr = ('070701' + ''.join('%08X' % v for v in (
            ino, mode, 0, 0, 1, 0, len(data), 0, 0, maj, mino, len(nb), 0))).encode()
        out.extend(hdr + nb)
        out.extend(b'\0' * ((4 - len(out) % 4) % 4))
        out.extend(data)
        out.extend(b'\0' * ((4 - len(out) % 4) % 4))

    for ino, (name, mode, data, maj, mino) in enumerate(entries, 1):
        rec(ino, name, mode, data, maj, mino)
    rec(0, 'TRAILER!!!', 0, b'', 0, 0)
    out.extend(b'\0' * ((512 - len(out) % 512) % 512))
    return bytes(out)


def ramdisk(args):
    init = Path(args.init).read_bytes()
    if init[:4] != b'\x7fELF' or init[4] != 2 or init[5] != 1 or \
            struct.unpack('<H', init[18:20])[0] != 183:
        raise Stop('init is not a 64-bit little-endian ARM ELF')
    phoff, = struct.unpack('<Q', init[32:40])
    phentsize, phnum = struct.unpack('<HH', init[54:58])
    for i in range(phnum):
        p_type, = struct.unpack('<I', init[phoff + i * phentsize:phoff + i * phentsize + 4])
        if p_type in (2, 3):  # PT_DYNAMIC, PT_INTERP
            raise Stop('init must be a static executable')
    blob = newc([('dev', 0o040755, b'', 0, 0), ('dev/console', 0o020600, b'', 5, 1),
                 ('proc', 0o040755, b'', 0, 0), ('sys', 0o040755, b'', 0, 0),
                 ('init', 0o100755, init, 0, 0)])
    Path(args.out).write_bytes(blob)
    print('PASS ramdisk: %d bytes sha256 %s (init %s)' % (len(blob), sha(blob), sha(init)[:16]))
    return 0


# ---------------------------------------------------------------- pack ------
def pack(args):
    aosp = Path(args.aosp)
    kernel = Path(args.kernel).read_bytes()
    if kernel[:2] == b'\x1f\x8b':
        if args.kernel_uncompressed:
            kernel = gzip.decompress(kernel)
    elif kernel[56:60] != b'ARMd':
        raise Stop('kernel is neither gzip nor an arm64 Image')
    elif not args.kernel_uncompressed:
        kernel = gzip.compress(kernel, compresslevel=9, mtime=0)
    if args.kernel_uncompressed and kernel[56:60] != b'ARMd':
        raise Stop('uncompressed kernel is not an arm64 Image')
    dtb = Path(args.dtb).read_bytes()
    if args.control_unprepared_dtb:
        trees = [Fdt.parse(b) for b in split_concatenated(dtb)]
        if any(MARKER in t.root.props for t in trees):
            raise Stop('control DTB must not carry the sink marker')
        root = trees[0].root
    else:
        root = Fdt.parse(dtb).root
        if MARKER not in root.props or root.child(SINK) is None:
            raise Stop('DTB was not produced by prepare')
    rd = Path(args.ramdisk).read_bytes()
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / 'kernel').write_bytes(kernel)
        cmd = [sys.executable, '-E', '-s', str(aosp / 'mkbootimg.py'), '--header_version', '2',
               '--kernel', str(d / 'kernel'), '--ramdisk', args.ramdisk, '--dtb', args.dtb,
               '--cmdline', args.header_cmdline if args.header_cmdline is not None else
               (strings(root.child('chosen').props['bootargs'])[0]
                if root.child('chosen') is not None and 'bootargs' in root.child('chosen').props else ''),
               '--output', args.out]
        for k, v in V2.items():
            cmd += ['--' + k, v]
        if args.os_version:
            cmd += ['--os_version', args.os_version]
        if args.os_patch_level:
            cmd += ['--os_patch_level', args.os_patch_level]
        run(cmd)
        u = d / 'unpacked'
        info = run([sys.executable, '-E', '-s', str(aosp / 'unpack_bootimg.py'),
                    '--boot_img', args.out, '--out', str(u)]).stdout
        checks = {'kernel': kernel, 'ramdisk': rd, 'dtb': dtb}
        for name, want in checks.items():
            got = (u / name).read_bytes()
            if got != want:
                raise Stop('unpacked %s differs from input' % name)
        if 'boot image header version: 2' not in info:
            raise Stop('unpacked header is not version 2')
    img = Path(args.out).read_bytes()
    manifest = {'tool': 'oneli_abl_sink.py pack v1', 'aosp_mkbootimg': AOSP_COMMIT,
                'control_unprepared_dtb': bool(args.control_unprepared_dtb),
                'kernel_uncompressed': bool(args.kernel_uncompressed),
                'header_version': 2, 'layout': V2,
                'image_sha256': sha(img), 'image_bytes': len(img),
                'kernel_payload_sha256': sha(kernel), 'ramdisk_sha256': sha(rd), 'dtb_sha256': sha(dtb)}
    Path(args.out + '.manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    print('PASS pack: header v2, %d bytes, sha256 %s; independent unpack matches'
          % (len(img), sha(img)))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('prepare')
    p.add_argument('--native-dtb', required=True)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--vendor-boot', help='stock vendor_boot.img (needs --aosp)')
    src.add_argument('--vendor-boot-dtb', help='already extracted vendor_boot DTB section')
    p.add_argument('--dtbo', required=True, help='stock dtbo.img')
    p.add_argument('--stock-base-index', type=int, default=0)
    p.add_argument('--cmdline', required=True)
    p.add_argument('--disable', action='append', metavar='PATH')
    p.add_argument('--keep-native-compatible', action='store_true')
    p.add_argument('--aosp', help='pinned AOSP mkbootimg checkout (%s)' % AOSP_COMMIT[:12])
    p.add_argument('--fdtoverlay', default='fdtoverlay')
    p.add_argument('--out-dtb', required=True)
    p.add_argument('--report', required=True)
    r = sub.add_parser('ramdisk')
    r.add_argument('--init', required=True)
    r.add_argument('--out', required=True)
    k = sub.add_parser('pack')
    k.add_argument('--kernel', required=True, help='arm64 Image or Image.gz')
    k.add_argument('--ramdisk', required=True)
    k.add_argument('--dtb', required=True, help='output of prepare')
    k.add_argument('--aosp', required=True)
    k.add_argument('--header-cmdline', help='default: same as the DTB bootargs')
    k.add_argument('--os-version')
    k.add_argument('--os-patch-level')
    k.add_argument('--kernel-uncompressed', action='store_true',
                   help='store the raw arm64 Image instead of gzip (as in Tests 5-9)')
    k.add_argument('--control-unprepared-dtb', action='store_true',
                   help='pack a stock (possibly concatenated) DTB as a control; PID 1 then reports class C')
    k.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    if args.cmd == 'prepare' and args.vendor_boot and not args.aosp:
        ap.error('--vendor-boot needs --aosp')
    try:
        return {'prepare': prepare, 'ramdisk': ramdisk, 'pack': pack}[args.cmd](args)
    except (Stop, FdtError, OSError) as exc:
        print('STOP. ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
