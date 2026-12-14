#!/usr/bin/env python3
"""QEMU virt end-to-end cases for the Oneli splash autorefresh probe.

Boots the real ARM64 kernel with a synthetic /reserved-memory variant, reads
the probe result printed by a tiny init, then dumps the splash range from
guest RAM with the QEMU monitor and checks every byte.
"""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE = Path(sys.argv[1]).resolve()
BASE, SIZE, BAND = 0xB8000000, 0x2B00000, 0x100000

def node(name, size=SIZE, extra=''):
    return (f'\t\t{name} {{\n\t\t\treg = <0x0 0x{BASE:x} 0x0 0x{size:x}>;\n'
            f'{extra}\t\t}};\n')

def rm(*children):
    return ('\treserved-memory {\n\t\t#address-cells = <2>;\n\t\t#size-cells = <2>;\n'
            '\t\tranges;\n' + ''.join(children) + '\t};\n')

SPLASH = node('splash_region', extra='\t\t\tlabel = "cont_splash_region";\n')
CASES = [
    # name, reserved-memory text, probe param, expected code, expect bands
    ('written',        rm(SPLASH), True,  1, True),
    ('param-off',      rm(SPLASH), False, 0, False),
    ('no-map',         rm(node('splash_region', extra='\t\t\tno-map;\n')), True, 4, False),
    ('compatible',     rm(node('splash_region', extra='\t\t\tcompatible = "fixture,unknown";\n')), True, 4, False),
    ('absent',         '', True, 2, False),
    ('wrong-size',     rm(node('splash_region', size=SIZE - BAND)), True, 2, False),
    ('duplicate',      rm(SPLASH, node('splash_copy')), True, 3, False),
]

def build_dtb(name, text, work):
    dts = (HERE / 'virt-8.2-4G.dts').read_text()
    marker = '\tchosen {'
    assert dts.count(marker) == 1
    dts = dts.replace(marker, text + marker, 1)
    src, out = work / f'{name}.dts', work / f'{name}.dtb'
    src.write_text(dts)
    subprocess.run(['dtc', '-q', '-I', 'dts', '-O', 'dtb', '-o', str(out), str(src)], check=True)
    return out

def run(name, dtb, param, work):
    log, sock, dump = work / f'{name}.log', work / f'{name}.sock', work / f'{name}.bin'
    for f in (log, sock, dump):
        f.unlink(missing_ok=True)
    args = 'console=ttyAMA0 rdinit=/init panic=-1' + (' oneli_splash_probe=1' if param else '')
    q = subprocess.Popen(['qemu-system-aarch64', '-M', 'virt', '-cpu', 'cortex-a57', '-m', '4G',
                          '-display', 'none', '-no-reboot', '-no-shutdown',
                          '-kernel', str(IMAGE), '-initrd', str(HERE / 'initramfs.cpio'),
                          '-dtb', str(dtb), '-append', args,
                          '-serial', f'file:{log}', '-monitor', f'unix:{sock},server,nowait'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    deadline = time.monotonic() + 240
    text = ''
    while time.monotonic() < deadline:
        time.sleep(1)
        text = log.read_text(errors='replace') if log.exists() else ''
        if 'reboot: Power down' in text or 'Kernel panic' in text or q.poll() is not None:
            break
    else:
        q.kill()
        return text, None, 'TIMEOUT'
    if q.poll() is not None:
        return text, None, 'QEMU exited: ' + q.stderr.read().decode(errors='replace')[-300:]
    s = socket.socket(socket.AF_UNIX)
    s.connect(str(sock))
    s.sendall(f'pmemsave 0x{BASE:x} 0x{SIZE:x} "{dump}"\n'.encode())
    for _ in range(60):
        time.sleep(0.5)
        if dump.exists() and dump.stat().st_size == SIZE:
            break
    s.close()
    q.terminate()
    try:
        q.wait(timeout=30)
    except subprocess.TimeoutExpired:
        q.kill()
        q.wait()
    data = dump.read_bytes() if dump.exists() else None
    return text, data, None

def bands_ok(data):
    for i in range(SIZE // BAND):
        want = 0xFF if i % 2 == 0 else 0x00
        chunk = data[i * BAND:(i + 1) * BAND]
        if chunk.count(want) != BAND:
            return False
    return True

def main():
    work = HERE / 'work'
    work.mkdir(exist_ok=True)
    failures = 0
    for name, text, param, code, bands in CASES:
        out, data, err = run(name, build_dtb(name, text, work), param, work)
        probe = next((l for l in out.splitlines() if l.startswith('PROBE: ')), 'PROBE: missing')
        klog = next((l.split('] ', 1)[-1] for l in out.splitlines() if 'oneli-splash-probe:' in l), '-')
        ok = err is None and probe.strip() == f'PROBE: v1 {code}'
        if data is None:
            ok = False
            mem = 'no dump'
        elif bands:
            mem = 'bands' if bands_ok(data) else 'NOT bands'
            ok = ok and mem == 'bands'
        else:
            mem = 'untouched' if data.count(0) == SIZE else 'MODIFIED'
            ok = ok and mem == 'untouched'
        failures += not ok
        print(f'{"PASS" if ok else "FAIL"} {name:12} {probe.strip():18} memory={mem:10} log="{klog}"'
              + (f' error={err}' if err else ''), flush=True)
    print(f'{len(CASES) - failures}/{len(CASES)} cases passed')
    return 1 if failures else 0

if __name__ == '__main__':
    sys.exit(main())
