#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
from template_alias import ensure_serial0, SERIAL0

dtc = os.environ.get("DTC", "dtc")
existing = '/dts-v1/;\n\n/ {\n\taliases {\n\t\tserial0 = "/pl011@9000000";\n\t};\n};\n'
without_property = '/dts-v1/;\n\n/ {\n\taliases {\n\t\tother = "/fake";\n\t};\n};\n'
without_node = '/dts-v1/;\n\n/ {\n\tcompatible = "linux,dummy-virt";\n\tchosen { };\n};\n'
# Keep the known QEMU10 input transformation byte-identical.
assert ensure_serial0(existing) == existing.replace('serial0 = "/pl011@9000000";', SERIAL0)
with tempfile.TemporaryDirectory() as work:
    w = Path(work)
    for dts in (existing, without_property, without_node):
        output = ensure_serial0(dts)
        assert output.count(SERIAL0) == 1
        if "other =" in dts:
            assert 'other = "/fake";' in output
        assert ensure_serial0(output) == output
        (w / "tree.dts").write_text(output)
        subprocess.run([dtc, "-q", "-I", "dts", "-O", "dtb", "-o", w/"tree.dtb", w/"tree.dts"], check=True)
        roundtrip = subprocess.check_output([dtc, "-q", "-I", "dtb", "-O", "dts", w/"tree.dtb"], text=True)
        assert SERIAL0 in roundtrip
bad = [existing.replace('serial0 =', 'serial0 = "/foo";\n\t\tserial0 ='),
       existing.replace('serial0 = "/pl011@9000000";', 'serial0 = <1>;'),
       'not a device tree']
for dts in bad:
    try:
        ensure_serial0(dts)
    except ValueError as err:
        assert str(err).startswith("QEMU template:")
    else:
        raise AssertionError("unsupported alias input accepted")
# Exercise the actual prepare.py entry point too, with a DT that has no
# aliases node and an inert BusyBox placeholder. This is not a boot test.
source = Path(__file__).resolve().parent
dtc_path = str(Path(shutil.which(dtc) or dtc).resolve())
with tempfile.TemporaryDirectory() as work:
    w = Path(work)
    (w / "virt.dts").write_text("""/dts-v1/;
/ {
    #address-cells = <2>;
    #size-cells = <2>;
    compatible = "linux,dummy-virt";
    memory@40000000 {
        device_type = "memory";
        reg = <0 0x40000000 0 0x80000000>;
    };
    chosen { bootargs = "synthetic"; };
};
""")
    subprocess.run([dtc_path, "-q", "-I", "dts", "-O", "dtb", "-o", w/"virt.dtb", w/"virt.dts"], check=True)
    shutil.copyfile(source/"stock.dts", w/"stock.dts")
    (w/"sysroot/usr/bin").mkdir(parents=True)
    (w/"sysroot/usr/bin/busybox").write_bytes(b"Inert synthetic fixture. Never boot.")
    subprocess.run([sys.executable, source/"prepare.py"], cwd=w, env=dict(os.environ, DTC=dtc_path), check=True)
    assert (w/"initrd.cpio").is_file()
    roundtrip = subprocess.check_output([dtc_path, "-q", "-I", "dtb", "-O", "dts", w/"template.dtb"], text=True)
    assert SERIAL0 in roundtrip
print("PASS: existing alias unchanged; absent property/node fixed; malformed fixtures rejected; prepare.py entry point compiled its missing-alias template.")
