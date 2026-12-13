#!/usr/bin/env python3
"""Owner-operated stock Oneli retention comparison. No root or Fastboot."""
import hashlib, os, re, subprocess, sys, tempfile, time
from pathlib import Path

BUILD = 'U2SLS34.1-42-14-11'
def adb(*args, limit=15):
    p = subprocess.run(['adb', *args], capture_output=True, timeout=limit)
    if p.returncode:
        raise RuntimeError('ADB command failed: ' + args[-1])
    return p.stdout.replace(b'\r\n', b'\n')

def shell(*args):
    return adb('-s', serial, 'shell', *args).decode('utf8','replace').strip()

def verify():
    fp = shell('getprop','ro.build.fingerprint')
    if ('oneli' not in fp.lower() or BUILD not in fp or
        shell('getprop','ro.boot.slot_suffix') != '_a' or
        shell('getprop','sys.boot_completed') != '1'):
        raise RuntimeError('Expected completed stock Oneli Android ' + BUILD + ' on slot A')
    return fp

def capture(stage):
    data = adb('-s', serial, 'shell','dumpsys','dropbox','--print','SYSTEM_LAST_KMSG',limit=45)
    (folder / (stage+'.txt')).write_bytes(data)
    if b'Drop box contents:' not in data or b'Permission Denial' in data or b'DUMP TIMEOUT' in data:
        raise RuntimeError('DropBox unavailable or incomplete. Check private capture locally')
    records = {}
    for part in re.split(rb'(?m)^={40}\n',data):
        line,_,body = part.partition(b'\n')
        if b' SYSTEM_LAST_KMSG (' not in line:
            continue
        key = hashlib.sha256(line+b'\n'+body.strip()).digest()
        records[key] = body.strip()
    if not records and b'(No entries found.)' not in data:
        raise RuntimeError('Unrecognised DropBox response')
    try:
        names = shell('ls','-1','/sys/fs/pstore')
        pstore = 'unavailable' if 'denied' in names.lower() or 'ls:' in names else str(sum(n.startswith('console-ramoops') for n in names.splitlines()))
    except RuntimeError:
        pstore = 'unavailable'
    print(stage, 'DropBox entries', len(records), '| console-ramoops files',pstore, flush=True)
    return records

def main():
    global serial, folder
    devices = [line.split() for line in adb('devices').decode().splitlines()[1:] if line.strip()]
    if len(devices)!=1 or devices[0][1:]!=['device']:
        raise RuntimeError('Connect exactly one authorised ADB device')
    serial = devices[0][0]
    fp = verify()
    os.umask(0o077)
    folder = Path(tempfile.mkdtemp(prefix='oneli-retention-',dir=str(Path.home())))
    print('Private captures in ~/'+folder.name)
    before = capture('before')
    if input('Stock Oneli A verified. Save work, then type REBOOT for one normal Android restart: ').strip()!='REBOOT':
        return
    if verify()!=fp:
        raise RuntimeError('Build changed')
    uptime = float(shell('cat','/proc/uptime').split()[0])
    start = time.monotonic()
    adb('-s',serial,'reboot')
    print('Unlock Android when it returns. Waiting up to five minutes.',flush=True)
    while time.monotonic()-start < 300:
        time.sleep(3)
        try:
            if shell('getprop','sys.boot_completed')!='1':
                continue
            current = float(shell('cat','/proc/uptime').split()[0])
        except (RuntimeError,subprocess.TimeoutExpired,IndexError,ValueError):
            continue
        if current < uptime + time.monotonic()-start - 2:
            break
    else:
        raise RuntimeError('Restart unconfirmed within five minutes. No retry')
    if verify()!=fp:
        raise RuntimeError('Unexpected build after restart')
    time.sleep(25)
    after = capture('after')
    fresh = [after[k] for k in after.keys()-before.keys()]
    print('Stock A restart confirmed | new or changed entries',len(fresh))
    for n,body in enumerate(fresh,1):
        lines = len(re.findall(rb'(?m)^(?:<\d+>)?\[\s*\d+\.\d+\]',body))
        print('Entry',n,'| bytes',len(body),'| kernel-style lines',lines,'| shutdown marker',bool(re.search(rb'(?i)restarting system|reboot:|shutdown:|power down',body)))
    if not fresh:
        print('No new DropBox evidence. Retention remains unknown.')

if __name__=='__main__':
    try:
        main()
    except (RuntimeError,OSError,subprocess.TimeoutExpired,IndexError,ValueError,EOFError,KeyboardInterrupt) as exc:
        sys.exit('STOP. '+str(exc))
