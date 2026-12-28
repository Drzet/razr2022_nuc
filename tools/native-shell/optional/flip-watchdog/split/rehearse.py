# SPDX-License-Identifier: GPL-2.0-only
"""Offline only. No real module, service, privileged operation or watchdog."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace as NS
from unittest.mock import Mock

HERE = Path(__file__).resolve().parent
ID = 'ab' * 20
REL = '7.3.0-rc6-margay3'


def package(tmp):
    src = tmp / 'src'
    src.mkdir()
    shutil.copy(HERE.parent / 'watchdog.patch', tmp)
    for name in ['build', 'for-phone', 'after', 'split.patch', 'restart.py']:
        shutil.copy(HERE / name, src)
    fake = tmp / 'bin'
    fake.mkdir()

    def tool(name, body):
        p = fake / name
        p.write_text('#!/bin/bash\nset -eu\n' + body + '\n')
        p.chmod(0o700)

    tool('uname', 'echo aarch64')
    tool('make', '''for arg; do case "$arg" in M=*) echo dummy > "${arg#M=}/oneli_wdt.ko";; esac; done''')
    tool('modinfo', 'echo ' + REL)
    tool('readelf', 'if [[ $1 == -n ]]; then echo "Build ID: '+ID+'"; else echo "R_AARCH64_CALL26  0 __arm_smccc_smc + 0"; fi')
    tool('strip', 'cp "$4" "$3"')
    env = dict(HOME=str(tmp), PATH=str(fake) + ':/usr/bin:/bin')
    def run(*args, ok=True):
        p = subprocess.run(['bash', *args], cwd=src, env=env, capture_output=True, text=True)
        assert (p.returncode == 0) == ok, p.stderr
        return p.stdout

    run('for-phone', 'backup-confirmed', ok=False)
    (src / 'released-restart').write_text('restart ' + run('build', 'review'))
    run('for-phone', 'backup-confirmed', ok=False)
    run('build', 'build', ok=False)
    home = tmp / 'oneli/margay3/home/oneli'
    out = home / 'linux-ncm/out'
    (out / 'include/config').mkdir(parents=True)
    (out / 'include/config/kernel.release').write_text(REL)
    (out / 'Module.symvers').write_text('dummy')
    (home / 'shell').mkdir()
    (home / 'shell/margay3.set').write_text(str(tmp / 'set'))
    (tmp / 'set').write_text('{"release":"'+REL+'","build_id":"'+ID+'","image_sha256":"a5dfb305410b99fccdce9a49e08c8d7ffbf3d0cb1cdbf0cd05b0987b2140ea89"}')
    (src / 'released-split').write_text('split ' + run('build', 'review'))
    assert run('for-phone', 'after') == (src / 'after').read_text()
    run('for-phone', ok=False)
    block = run('for-phone', 'backup-confirmed')
    assert run('for-phone', 'backup-confirmed') == block
    # Only execute the shell envelope in the temporary tree, with fake service manager.
    assert block.startswith("sudo bash -s <<'ONELI58'\n")
    tool('systemd-run', 'printf "%s\\n" "$@" > "$HOME/args"')
    body = block.split('\n', 1)[1].rsplit('ONELI58', 1)[0]
    body = body.replace('/var/lib/', str(tmp) + '/').replace('/run/', str(tmp) + '/')
    (src / 'outer').write_text(body)
    run('outer', ok=False)
    (tmp / 'oneli-wdt-restart-58').write_text('prior boot')
    run('outer')
    assert (tmp / 'oneli-wdt-restart-58').read_text() == 'prior boot'
    (tmp / 'oneli-wdt-split-58').touch()
    run('outer', ok=False)
    args = (tmp / 'args').read_text().splitlines()
    assert '--property=Restart=no' in args and args[-2] == ID
    assert args[-1] == hashlib.sha256(b'dummy\n').hexdigest()
    runner = Path(args[-3])
    assert runner.read_bytes() == (src / 'restart.py').read_bytes()
    (src / 'restart.py').write_text('changed')
    run('for-phone', 'backup-confirmed', ok=False)
    readback = (src / 'after').read_text().split("<<'PY'\n")[1].rsplit('\nPY', 1)[0]
    readback = readback.replace('/var/lib/oneli-wdt-split-58', str(tmp / 'old'))
    readback = readback.replace('/proc/sys/kernel/random/boot_id', str(tmp / 'new'))
    readback = readback.replace('/proc/bootconfig', str(tmp / 'bootconfig'))
    readback = readback.replace('os.uname().release', repr(REL))
    (tmp / 'old').write_text('boot1')
    for boot, reason, success in [('boot1','0x8000',False), ('boot2','0x4000',False),
                                  ('boot2','0x00008000',True), ('boot2','',False)]:
        (tmp / 'new').write_text(boot)
        (tmp / 'bootconfig').write_text(f'androidboot.powerup_reason = "{reason}"\n')
        result = subprocess.run(['/usr/bin/python3','-IB','-c',readback], capture_output=True)
        assert (result.returncode == 0) == success
    return runner, args[-1]


def scenario(path, checksum, case):
    # Execute the packaged Python definitions, replace all OS interfaces before trial().
    ns = dict(__file__=str(path), __name__='fixture')
    exec(compile(path.read_bytes(), 'restart.py', 'exec'), ns)
    events = []
    mark = path.parent / case
    boot = 'boot-1'
    def lookup(name):
        node = Mock()
        if name == '/proc/self/mountinfo':
            node.read_text.return_value = '1 2 8:1 / / rw - ext4 /dev/root rw'
        elif name == ns['OWNED']:
            node.read_text.return_value = '1' if case in ('stop','unsafe') and 'open' in events else '0'
        elif name == '/sys/kernel/notes':
            node.read_bytes.return_value = bytes.fromhex(ID)
        elif name.endswith('/compatible'):
            node.read_bytes.return_value = b'motorola,oneli\0'
        elif name.endswith('/download_mode'):
            node.read_text.return_value = 'full' if case == 'dump' else 'off'
        elif name.endswith('/boot_id'):
            node.read_text.return_value = boot
        elif name == '/sys/class/watchdog':
            dev = Mock()
            dev.name = 'watchdog0'
            dev.__truediv__ = lambda self, key: NS(read_text=lambda: '10:1')
            node.iterdir.return_value = [dev] if 'load' in events or case == 'other' else []
        elif name == '/dev':
            node.glob.return_value = []
        elif name == '/sys/module/oneli_wdt':
            node.exists.return_value = False
        elif name == '/dev/watchdog0':
            node.stat.return_value = NS(st_mode=0o020000, st_rdev=os.makedev(10, 1))
        else:
            raise AssertionError(name)
        return node

    def call(cmd, **kw):
        if 'insmod' in cmd[0]:
            events.append('load')
        elif 'rmmod' in cmd[0]:
            events.append('unload')
        elif 'reboot' in cmd:
            events.append('reboot')
        else:
            raise AssertionError(cmd)

    def op(name, flags):
        if name == ns['PERMIT']:
            assert mark.read_text().strip() == boot and events[-1] == 'sync'
            return 11
        assert name == ns['DEVICE'] and events[-1] == 'permit'
        events.append('open')
        if case in ('start','unsafe'):
            raise OSError('failed open')
        return 12

    def write(fd, data):
        assert (fd, data) == (11, b'1')
        events.append('permit')
        return 1

    def disable(fd, request, buf, mutate):
        assert (fd, request, bytes(buf), mutate) == (12, 0x80045704, b'\1\0\0\0', True)
        events.append('disable')
        if case == 'stop':
            raise OSError('failed stop')
        return 0

    clock = [0]
    def sleep(n):
        clock[0] += n
        if n == 30:
            events.append('wait30')

    slot = '/dev/disk entry 3 boot_a\n  now 0x1 (prio 3, active 1, retry 5, successful 1, unbootable 0)'
    if case == 'slot':
        slot = slot.replace('successful 1', 'successful 0') + '\n  new successful 1'
    sysfake = Mock(wraps=None)
    sysfake.uname.return_value.release = REL
    sysfake.stat.return_value.st_dev = mark.parent.stat().st_dev
    sysfake.statvfs.side_effect = lambda p: NS(f_flag=os.ST_RDONLY if case == 'vfs' else 0)
    for key in ('O_WRONLY','O_NOFOLLOW','O_CLOEXEC','W_OK','ST_RDONLY','major','minor'):
        setattr(sysfake, key, getattr(os, key))
    sysfake.open, sysfake.write = op, write
    sysfake.sync.side_effect = lambda: events.append('sync')
    sysfake.close.side_effect = lambda fd: events.append('close') if fd == 12 else None
    ns.update(FIRST=path.parent.parent / "oneli-wdt-restart-58", os=sysfake, Path=lookup, MARK=mark, fcntl=NS(ioctl=disable),
              time=NS(sleep=sleep, monotonic=lambda: clock[0]),
              subprocess=NS(run=call, check_output=lambda *a, **kw: slot))
    def attempt():
        try:
            ns['trial'](ID, 'bad' if case == 'hash' else checksum)
        except (RuntimeError, OSError):
            return
        raise AssertionError('surviving trial reported success')
    attempt()
    if case in ('slot','dump','other','hash','vfs'):
        assert not events and not mark.exists(), events
    else:
        expected = ['sync','load','sync','permit','open']
        if case in ('timeout','stop'):
            expected += ['wait30','disable']
        if case == 'timeout':
            expected += ['close']
        expected.append('reboot' if case in ('stop','unsafe') else 'unload')
        assert events == expected, (case, events)
        attempt()
        assert events == expected, 'repeat attempt'
    print('PASS', case, *events)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        worker, sha = package(Path(directory))
        for test in ('hash','dump','slot','other','unsafe','vfs','start','timeout','stop'):
            scenario(worker, sha, test)
        print('PASS closed and stale gates, staging, cache, duplicate refusal')
