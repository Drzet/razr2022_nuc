#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Synthetic tests for tools/abl-sink. Needs dtc and fdtoverlay.

Optional: ONELI_AOSP_MKBOOTIMG=<pinned AOSP mkbootimg checkout> for vendor_boot
and pack cases; ONELI_NATIVE_DTB=<real compiled oneli DTB> to also run prepare
on the real native tree; ONELI_TEST_IMAGE=<arm64 Image> plus qemu-system-aarch64
and aarch64-linux-gnu-gcc for the PID 1 classification cases.
Run: python3 -I tests/abl-sink/test_abl_sink.py
"""
import gzip
import importlib.util
import io
import os
import shutil
import struct
import subprocess
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / 'tools' / 'abl-sink'
spec = importlib.util.spec_from_file_location('sink', TOOL / 'oneli_abl_sink.py')
sink = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sink)
fdtlib = sink.Fdt.__module__ and __import__('fdtlib')
AOSP = os.environ.get('ONELI_AOSP_MKBOOTIMG')
NATIVE_REAL = os.environ.get('ONELI_NATIVE_DTB')
IMAGE = os.environ.get('ONELI_TEST_IMAGE')

NATIVE = '''/dts-v1/;
/ {
	#address-cells = <2>; #size-cells = <2>;
	model = "native"; compatible = "motorola,oneli", "qcom,sm8475";
	chassis-type = "handset"; interrupt-parent = <&intc>;
	chosen { stdout-path = "serial0"; };
	memory@a0000000 { device_type = "memory"; reg = <0 0xa0000000 0 0>; };
	intc: interrupt-controller@17100000 { reg = <0 0x17100000 0 0x10000>; interrupt-controller; phandle = <1>; };
	soc@0 {
		#address-cells = <2>; #size-cells = <2>; ranges;
		tlmm: pinctrl@f100000 { reg = <0 0xf100000 0 0x300000>; status = "okay"; };
		usb_1: usb@a600000 { reg = <0 0xa600000 0 0x1000>; status = "okay"; };
	};
};
'''

BASE = '''/dts-v1/;
/ {{
	#address-cells = <2>; #size-cells = <2>;
	model = "stock base {n}"; compatible = "qcom,cape-mtp", "qcom,cape";
	qcom,msm-id = <0x213 0x10000>; qcom,board-id = <{board} 0>;
	qcom,pmic-id = <0x2f 0x30 0x31 0x32 0x33 0x34 0x35 0x36 0x37 0x38 0x39 0x3a 0x3b 0x3c 0x3d 0x3e>;
	mmi,fixture-id = <7>; interrupt-parent = <&gic>;
	gic: interrupt-controller@17100000 {{ reg = <0 0x17100000 0 0x10000>; }};
	soc {{
		tlmm: pinctrl@f100000 {{ reg = <0 0xf100000 0 0x300000>; }};
		usb0: usb@a600000 {{ reg = <0 0xa600000 0 0x1000>; }};
		rt_only_label: timer@17c20000 {{ reg = <0 0x17c20000 0 0x1000>; }};
	}};
}};
'''

OVERLAYS = [
    '''/dts-v1/; /plugin/;
&tlmm { moto,pin-config = <1 2 3>; status = "disabled"; };
&usb0 { compatible = "qcom,dwc3-stock"; pinctrl-0 = <&tlmm>; extra { ref = <&own>; own: leaf { value = <5>; }; }; };
''',
    '''/dts-v1/; /plugin/;
&usb0 { dr_mode = "otg"; };
/ { fragment@9 { target-path = "/"; __overlay__ { hypervisor { compatible = "qcom,gunyah-hypervisor"; }; }; }; };
''',
    '''/dts-v1/; /plugin/;
&tlmm { gpio-reserved-ranges = <0 4>; };
''',
]


def dtc(src, *flags):
    p = subprocess.run(['dtc', '-q', '-I', 'dts', '-O', 'dtb', *flags, '-o', '-', '-'],
                       input=src.encode(), capture_output=True, check=True)
    return p.stdout


def run_tool(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = sink.main(list(argv))
    return rc, out.getvalue() + err.getvalue()


def fdt(path):
    return fdtlib.Fdt.parse(Path(path).read_bytes())


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.d = Path(self.td.name)
        self.native = self.d / 'native.dtb'
        self.native.write_bytes(dtc(NATIVE))
        bases = [dtc(BASE.format(n=i, board=0x10008 + i), '-@') for i in range(2)]
        self.basecat = self.d / 'vendor_dtb'
        self.basecat.write_bytes(b''.join(bases))
        self.ovs = [dtc(o, '-@') for o in OVERLAYS]
        self.dtbo = self.d / 'dtbo.img'
        self.dtbo.write_bytes(fdtlib.build_dtbo(self.ovs))

    def tearDown(self):
        self.td.cleanup()

    def prepare(self, *extra, native=None, dtbo=None):
        out, rep = self.d / 'boot.dtb', self.d / 'report.json'
        rc, text = run_tool('prepare', '--native-dtb', str(native or self.native),
                            '--vendor-boot-dtb', str(self.basecat), '--dtbo', str(dtbo or self.dtbo),
                            '--cmdline', 'panic=10 clk_ignore_unused', '--out-dtb', str(out),
                            '--report', str(rep), *extra)
        return rc, text, out, rep


class Prepare(Base):
    def test_success_and_properties(self):
        rc, text, out, rep = self.prepare()
        self.assertEqual(rc, 0, text)
        t, base0 = fdt(out), fdtlib.Fdt.parse(fdtlib.split_concatenated(self.basecat.read_bytes())[0])
        for k, v in base0.root.props.items():
            if k not in sink.STRUCTURAL:
                self.assertEqual(t.root.props[k], v, k)
        self.assertNotIn('chassis-type', t.root.props)
        self.assertEqual(t.root.props['interrupt-parent'], struct.pack('>I', 1))
        self.assertEqual(t.root.props[sink.MARKER], b'v1\0')
        self.assertEqual(t.root.child('chosen').props['bootargs'], b'panic=10 clk_ignore_unused\0')
        s = t.root.child(sink.SINK)
        self.assertEqual(struct.unpack('>I', s.props['phandle'])[0], 2)
        syms = t.root.child('__symbols__').props
        self.assertTrue({'tlmm', 'usb0', 'gic', 'rt_only_label'} <= set(syms))
        self.assertEqual(set(syms.values()), {b'/' + sink.SINK.encode() + b'\0'})
        r = __import__('json').loads(rep.read_text())
        self.assertEqual(r['verify']['entries_applied_alone'], 3)
        self.assertEqual(r['verify']['new_root_nodes'], ['/hypervisor'])
        self.assertIn('compatible', r['root']['mirrored_or_changed'])
        self.assertIn('chassis-type', r['root']['removed'])

    def test_real_nodes_untouched_after_apply(self):
        rc, text, out, _ = self.prepare()
        self.assertEqual(rc, 0, text)
        res = self.d / 'applied.dtb'
        subprocess.run(['fdtoverlay', '-i', str(out), '-o', str(res)] +
                       [str(self.write_ov(i)) for i in range(3)], check=True)
        before, after = fdt(out).root, fdt(res).root
        for path in ('/soc@0/pinctrl@f100000', '/soc@0/usb@a600000', '/memory@a0000000'):
            self.assertEqual(before.find(path).props, after.find(path).props, path)
        self.assertIn('moto,pin-config', after.child(sink.SINK).props)

    def write_ov(self, i):
        p = self.d / ('o%d.dtbo' % i)
        p.write_bytes(self.ovs[i])
        return p

    def test_control_without_sink_fails_like_round47(self):
        p = subprocess.run(['fdtoverlay', '-i', str(self.native), '-o', str(self.d / 'x.dtb'),
                            str(self.write_ov(0))], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)

    def test_keep_native_compatible(self):
        rc, text, out, _ = self.prepare('--keep-native-compatible')
        self.assertEqual(rc, 0, text)
        self.assertEqual(fdt(out).root.props['compatible'], b'motorola,oneli\0qcom,sm8475\0')

    def test_disable_path(self):
        rc, text, out, _ = self.prepare('--disable', '/soc@0/usb@a600000')
        self.assertEqual(rc, 0, text)
        self.assertEqual(fdt(out).root.find('/soc@0/usb@a600000').props['status'], b'disabled\0')

    def test_compressed_dtbo_entry(self):
        blob = bytearray(fdtlib.build_dtbo(self.ovs, version=1))
        entries = fdtlib.dtbo_entries(bytes(blob))
        self.assertEqual(entries, self.ovs)
        gz = [gzip.compress(o, mtime=0) for o in self.ovs]
        img = bytearray(fdtlib.build_dtbo(gz, version=1))
        for i in range(len(gz)):
            struct.pack_into('>I', img, 32 + i * 32 + 16, 2)
        self.assertEqual(fdtlib.dtbo_entries(bytes(img)), self.ovs)


class FailClosed(Base):
    def assertStops(self, result, needle):
        rc, text = result[0], result[1]
        self.assertEqual(rc, 2, text)
        self.assertIn(needle, text)

    def test_missing_target_path(self):
        bad = dtc('/dts-v1/; /plugin/; / { fragment@0 { target-path = "/soc/moto-only"; '
                  '__overlay__ { x = <1>; }; }; };', '-@')
        img = self.d / 'bad.img'
        img.write_bytes(fdtlib.build_dtbo(self.ovs + [bad]))
        self.assertStops(self.prepare(dtbo=img), '/soc/moto-only')

    def test_raw_phandle_target(self):
        bad = dtc('/dts-v1/; / { fragment@0 { target = <0x1>; __overlay__ { x = <1>; }; }; '
                  '__fixups__ { gic = "/fragment@0:x:0"; }; };')
        img = self.d / 'raw.img'
        img.write_bytes(fdtlib.build_dtbo(self.ovs + [bad]))
        self.assertStops(self.prepare(dtbo=img), 'raw phandle')

    def test_native_with_symbols(self):
        n = self.d / 'sym.dtb'
        n.write_bytes(dtc(NATIVE, '-@'))
        self.assertStops(self.prepare(native=n), '__symbols__')

    def test_base_index_out_of_range(self):
        self.assertStops(self.prepare('--stock-base-index', '5'), 'not in 0..1')

    def test_root_fragment_cannot_overwrite_identity(self):
        bad = dtc('/dts-v1/; /plugin/; / { fragment@0 { target-path = "/"; '
                  '__overlay__ { qcom,board-id = <1 1>; }; }; };', '-@')
        img = self.d / 'id.img'
        img.write_bytes(fdtlib.build_dtbo(self.ovs + [bad]))
        self.assertStops(self.prepare(dtbo=img), 'selection identity')

    def test_overlay_writing_real_path_is_reported_not_hidden(self):
        ov = dtc('/dts-v1/; /plugin/; / { fragment@0 { target-path = "/soc@0"; '
                 '__overlay__ { moto { x = <1>; }; }; }; };', '-@')
        img = self.d / 'real.img'
        img.write_bytes(fdtlib.build_dtbo(self.ovs + [ov]))
        rc, text, _, rep = self.prepare(dtbo=img)
        self.assertEqual(rc, 0, text)
        r = __import__('json').loads(rep.read_text())
        self.assertEqual(r['target_path_fragments']['real_paths'], ['/soc@0'])


@unittest.skipUnless(NATIVE_REAL, 'ONELI_NATIVE_DTB not set')
class RealNative(Base):
    def test_real_oneli_dtb(self):
        rc, text, out, rep = self.prepare(native=Path(NATIVE_REAL))
        self.assertEqual(rc, 0, text)
        print('\n  real native:', text.strip())


@unittest.skipUnless(AOSP, 'ONELI_AOSP_MKBOOTIMG not set')
class Aosp(Base):
    def test_vendor_boot_v4_input(self):
        vr = self.d / 'vr'
        vr.write_bytes(b'\0' * 512)
        vb = self.d / 'vendor_boot.img'
        subprocess.run(['python3', '-E', '-s', str(Path(AOSP) / 'mkbootimg.py'), '--header_version', '4',
                        '--vendor_boot', str(vb), '--vendor_ramdisk', str(vr),
                        '--dtb', str(self.basecat)], check=True, capture_output=True)
        out, rep = self.d / 'b.dtb', self.d / 'r.json'
        rc, text = run_tool('prepare', '--native-dtb', str(self.native), '--vendor-boot', str(vb),
                            '--aosp', AOSP, '--dtbo', str(self.dtbo), '--cmdline', 'x',
                            '--out-dtb', str(out), '--report', str(rep))
        self.assertEqual(rc, 0, text)

    def test_pack_roundtrip(self):
        rc, text, out, _ = self.prepare()
        self.assertEqual(rc, 0, text)
        kern = self.d / 'Image'
        img = bytearray(4096)
        img[56:60] = b'ARMd'
        kern.write_bytes(bytes(img))
        rd = self.d / 'rd.cpio'
        rd.write_bytes(sink.newc([('init', 0o100755, b'x', 0, 0)]))
        boot = self.d / 'boot.img'
        rc, text = run_tool('pack', '--kernel', str(kern), '--ramdisk', str(rd), '--dtb', str(out),
                            '--aosp', AOSP, '--out', str(boot))
        self.assertEqual(rc, 0, text)
        self.assertEqual(boot.read_bytes()[:8], b'ANDROID!')
        self.assertEqual(struct.unpack('<I', boot.read_bytes()[40:44])[0], 2)

    def test_pack_control_with_stock_dtbs(self):
        kern = self.d / 'Image'
        img = bytearray(4096)
        img[56:60] = b'ARMd'
        kern.write_bytes(bytes(img))
        rd = self.d / 'rd'
        rd.write_bytes(b'x')
        boot = self.d / 'control.img'
        rc, text = run_tool('pack', '--kernel', str(kern), '--ramdisk', str(rd), '--dtb', str(self.basecat),
                            '--aosp', AOSP, '--control-unprepared-dtb', '--out', str(boot))
        self.assertEqual(rc, 0, text)
        rc, text = run_tool('prepare', '--native-dtb', str(self.native), '--vendor-boot-dtb', str(self.basecat),
                            '--dtbo', str(self.dtbo), '--cmdline', 'x', '--out-dtb', str(self.d / 'p.dtb'),
                            '--report', str(self.d / 'p.json'))
        rc, text = run_tool('pack', '--kernel', str(kern), '--ramdisk', str(rd), '--dtb', str(self.d / 'p.dtb'),
                            '--aosp', AOSP, '--control-unprepared-dtb', '--out', str(boot))
        self.assertEqual(rc, 2)
        self.assertIn('must not carry', text)

    def test_pack_uncompressed_kernel(self):
        rc, text, out, _ = self.prepare()
        self.assertEqual(rc, 0, text)
        kern = self.d / 'Image'
        img = bytearray(8192)
        img[56:60] = b'ARMd'
        kern.write_bytes(bytes(img))
        rd = self.d / 'rd'
        rd.write_bytes(b'x')
        boot = self.d / 'raw.img'
        rc, text = run_tool('pack', '--kernel', str(kern), '--ramdisk', str(rd), '--dtb', str(out),
                            '--aosp', AOSP, '--kernel-uncompressed', '--out', str(boot))
        self.assertEqual(rc, 0, text)
        u = self.d / 'u'
        subprocess.run(['python3', '-E', '-s', str(Path(AOSP) / 'unpack_bootimg.py'), '--boot_img', str(boot),
                        '--out', str(u)], check=True, capture_output=True)
        self.assertEqual((u / 'kernel').read_bytes(), bytes(img))

    def test_pack_rejects_unprepared_dtb(self):
        kern = self.d / 'Image'
        img = bytearray(4096)
        img[56:60] = b'ARMd'
        kern.write_bytes(bytes(img))
        rd = self.d / 'rd'
        rd.write_bytes(b'x')
        rc, text = run_tool('pack', '--kernel', str(kern), '--ramdisk', str(rd),
                            '--dtb', str(self.native), '--aosp', AOSP, '--out', str(self.d / 'b'))
        self.assertEqual(rc, 2)
        self.assertIn('not produced by prepare', text)


class Ramdisk(unittest.TestCase):
    def test_deterministic_and_static_only(self):
        if not shutil.which('aarch64-linux-gnu-gcc'):
            self.skipTest('no aarch64 gcc')
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src = TOOL / 'init' / 'abl_probe_init.c'
            subprocess.run(['aarch64-linux-gnu-gcc', '-static', '-O2', '-o', str(d / 'init'), str(src)],
                           check=True)
            subprocess.run(['aarch64-linux-gnu-gcc', '-O2', '-o', str(d / 'dyn'), str(src)], check=True)
            for n in ('a', 'b'):
                rc, text = run_tool('ramdisk', '--init', str(d / 'init'), '--out', str(d / n))
                self.assertEqual(rc, 0, text)
            self.assertEqual((d / 'a').read_bytes(), (d / 'b').read_bytes())
            rc, text = run_tool('ramdisk', '--init', str(d / 'dyn'), '--out', str(d / 'c'))
            self.assertEqual(rc, 2)
            self.assertIn('static', text)


@unittest.skipUnless(IMAGE and shutil.which('qemu-system-aarch64') and shutil.which('aarch64-linux-gnu-gcc'),
                     'ONELI_TEST_IMAGE, qemu or aarch64 gcc missing')
class Pid1(unittest.TestCase):
    """Boot the real init under QEMU virt with three tree variants."""

    def boot(self, d, dts_extra, root_marker):
        virt = d / 'virt.dtb'
        if not virt.exists():
            subprocess.run(['qemu-system-aarch64', '-M', 'virt,dumpdtb=' + str(virt), '-cpu', 'cortex-a57',
                            '-m', '1G', '-display', 'none'], capture_output=True)
        dts = subprocess.run(['dtc', '-q', '-I', 'dtb', '-O', 'dts', str(virt)], capture_output=True,
                             text=True, check=True).stdout
        marker = '\toneli,abl-sink-marker = "v1";\n' if root_marker else ''
        dts = dts.replace('/ {\n', '/ {\n' + marker, 1)
        cut = dts.rstrip().rfind('};')
        dts = dts[:cut] + dts_extra + dts[cut:]
        dtb = d / 'case.dtb'
        dtb.write_bytes(dtc(dts))
        log = d / 'log'
        log.unlink(missing_ok=True)
        q = subprocess.Popen(['qemu-system-aarch64', '-M', 'virt', '-cpu', 'cortex-a57', '-m', '1G',
                              '-display', 'none', '-no-reboot', '-kernel', IMAGE, '-initrd',
                              str(d / 'rd'), '-dtb', str(dtb), '-append',
                              'console=ttyAMA0 abl_probe_test', '-serial', 'file:' + str(log)],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            q.wait(timeout=180)
        except subprocess.TimeoutExpired:
            q.kill()
            self.fail('QEMU timeout')
        text = log.read_text(errors='replace')
        line = [l for l in text.splitlines() if l.startswith('abl-probe: class')]
        return line[0] if line else text[-500:]

    def test_classes(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            subprocess.run(['aarch64-linux-gnu-gcc', '-static', '-O2', '-o', str(d / 'init'),
                            str(TOOL / 'init' / 'abl_probe_init.c')], check=True)
            self.assertEqual(run_tool('ramdisk', '--init', str(d / 'init'), '--out', str(d / 'rd'))[0], 0)
            sinknode = '\toneli-abl-overlay-sink { phandle = <0x7777>; %s};\n'
            self.assertEqual(self.boot(d, sinknode % 'moto,pin-config = <1>; ', True),
                             'abl-probe: class A delay 90')
            self.assertEqual(self.boot(d, sinknode % '', True), 'abl-probe: class B delay 150')
            self.assertEqual(self.boot(d, '', False), 'abl-probe: class C delay 210')


if __name__ == '__main__':
    unittest.main(verbosity=2)
