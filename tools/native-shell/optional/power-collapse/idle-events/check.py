# SPDX-License-Identifier: GPL-2.0-only
"""Verify a final olddefconfig output. Never write the configuration."""
from pathlib import Path
import sys


def check(config):
    fragment = Path(__file__).with_name('event.config').read_text().splitlines()
    required = [line for line in fragment if line.startswith('CONFIG_')]
    required += ['CONFIG_' + k + '=y' for k in (
        'JUMP_LABEL TRACING TRACEPOINTS EVENT_TRACING RING_BUFFER NOP_TRACER '
        'CPU_IDLE ARM_PSCI_CPUIDLE ARM_PSCI_CPUIDLE_DOMAIN PM_GENERIC_DOMAINS HIGH_RES_TIMERS NO_HZ_IDLE'
    ).split()]
    required.append('CONFIG_HZ=250')
    forbidden = [line.split()[1] for line in fragment if line.startswith('# CONFIG')]
    forbidden += ['CONFIG_GENERIC_TRACER', 'CONFIG_DYNAMIC_FTRACE', 'CONFIG_KPROBE_EVENTS']
    lines = set(config.splitlines())
    return sorted([x for x in required if x not in lines] +
                  [k for k in forbidden if any(line.startswith(k + '=') and
                   not line.endswith('=n') for line in lines)])


if __name__ == '__main__':
    errors = check(Path(sys.argv[1]).read_text())
    if errors:
        sys.exit('unexpected config: ' + ', '.join(errors))
    print('event config checked')
