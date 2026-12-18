#!/usr/bin/env python3
"""Compile selected production functions against deterministic host stubs.

This is a notification/role plumbing fixture, not firmware or real workqueues.
Run both with and without debug evaluation to check instrumentation transparency.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(sys.argv[1])
HERE = pathlib.Path(__file__).resolve().parent


def function(path, name):
    source = (ROOT / path).read_text()
    match = re.search(r'^([^\n;]+\b' + name + r'\([^;]*?\)\n)\{', source, re.M)
    if not match:
        raise AssertionError(name)
    start = match.end() - 1
    # Kernel functions end at a column-zero closing brace.
    end = source.index('\n}', start) + 2
    return source[match.start():end] + '\n'


ucsi = 'drivers/usb/typec/ucsi/ucsi.c'
glink = 'drivers/usb/typec/ucsi/ucsi_glink.c'
core = 'drivers/usb/dwc3/core.c'
drd = 'drivers/usb/dwc3/drd.c'
parts = [(core, 'dwc3_set_mode'), (drd, 'dwc3_usb_role_switch_set'),
         (ucsi, 'ucsi_notify_common'), (ucsi, 'ucsi_acknowledge'),
         (ucsi, 'ucsi_get_connector_status'), (ucsi, 'ucsi_partner_change'),
         (ucsi, 'ucsi_check_connection'), (ucsi, 'ucsi_handle_connector_change'),
         (ucsi, 'ucsi_connector_change'), (ucsi, 'ucsi_dr_swap'),
         (glink, 'pmic_glink_ucsi_connector_status'), (glink, 'pmic_glink_ucsi_notify'), (glink, 'pmic_glink_ucsi_callback')]
source = (HERE / 'recovery_stubs.h').read_text() + '\n'.join(function(*p) for p in parts) + (HERE / 'recovery_cases.h').read_text()
with tempfile.TemporaryDirectory() as tmp:
    c = pathlib.Path(tmp) / 'test.c'
    binary = c.with_suffix('')
    c.write_text(source)
    summaries = []
    for mode in ('TRACE', 'QUIET'):
        subprocess.run(['cc', '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-parameter', '-Wno-unused-function', '-Wno-unused-but-set-variable', '-g', '-fsanitize=undefined', '-fno-sanitize-recover=all', '-D' + mode, str(c), '-o', str(binary)], check=True)
        out = subprocess.run([str(binary)], check=True, text=True, capture_output=True).stdout
        traces = [line for line in out.splitlines() if 'oneli-ucsi' in line]
        if mode == 'TRACE':
            for marker in ('notify-rx len=24 raw=00000002', 'notify-rx len=12 raw=unavailable', 'notify-cci cci=00000000', 'notify-queue queued=0', 'notify-cci', 'core-cci', 'connector-pending', 'connector-work', 'ack-start', 'ack-end', 'status port=', 'status-error', 'role-request', 'role-result', 'dwc3-role', 'dwc3-queue', 'dr-swap-no-partner', 'connection-check', 'orientation port=1 gpio=1', 'orientation port=1 attached=0'):
                assert any(marker in line for line in traces), marker
            print(out, end='')
        else:
            assert not traces
        summaries.append([line for line in out.splitlines() if line.startswith('PASS ')])
    assert summaries[0] == summaries[1] and len(summaries[0]) == 12, summaries
    print('PASS debug enabled/disabled outcomes match (12 cases, UBSAN)')
