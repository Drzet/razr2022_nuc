#!/usr/bin/env python3
"""Classify the previous-boot kernel log in an Android bugreport. Host only.

Reads one or more `adb bugreport` ZIPs (or extracted bugreport .txt files) and
reports, without printing log content, whether dumpstate's "LAST KMSG" section
holds a retained console-ramoops record. No ADB, root, Fastboot or device access.

dumpstate DoKmsg() reads /sys/fs/pstore/console-ramoops, then console-ramoops-0,
then falls back to /proc/last_kmsg, on every build type (AOSP frameworks/native
cmds/dumpstate/dumpstate.cpp). Output formats used here come from AOSP
DumpstateUtil.cpp and utils.cpp; anything else is reported as UNRECOGNISED.

Bugreports contain personal data. Keep them local; share only this summary.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

SECTION = re.compile(rb'^------ (?P<title>[^(]+?) \((?P<rest>.*)\) ------$')
TRAILER = re.compile(rb"^------ [\d.]+s was the duration of '(?P<title>[^']+)' ------$")
ERROR = re.compile(rb'^\*\*\* Error dumping (?P<path>\S+) \(LAST KMSG\): (?P<err>.+)$')
KLINE = re.compile(rb'^(?:<\d+>)?\[\s*(?P<ts>\d+\.\d+)\]')
SHUTDOWN = re.compile(rb'(?i)reboot: (?:restarting system|power down)|'
                      rb'restarting system|machine restart|power down')
PANIC = re.compile(rb'(?i)kernel panic|Internal error:|Oops')

OUTCOMES = {
    'RETAINED': 'Previous-boot console record present and readable.',
    'PRESENT_NO_SHUTDOWN': 'Record present but no clean shutdown marker; may be partial or from a crash.',
    'EMPTY': 'pstore file visible but empty.',
    'DENIED': 'pstore file exists but dumpstate could not read it.',
    'NOT_VISIBLE': 'No console-ramoops visible to dumpstate (absent, wiped, console disabled, or not searchable).',
    'UNRECOGNISED': 'LAST KMSG section not found in a recognised format.',
}


def load(path):
    p = Path(path)
    if p.suffix.lower() == '.zip':
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
            main = None
            if 'main_entry.txt' in names:
                main = z.read('main_entry.txt').decode('utf8', 'replace').strip()
            if main not in names:
                txts = [n for n in names if re.match(r'(?:.*/)?bugreport-.*\.txt$', n)]
                if not txts:
                    raise ValueError('no bugreport-*.txt in ZIP')
                main = max(txts, key=lambda n: z.getinfo(n).file_size)
            return z.read(main)
    return p.read_bytes()


def last_kmsg(data):
    """Return (outcome, details) for the LAST KMSG section."""
    lines = data.replace(b'\r\n', b'\n').split(b'\n')
    body, path, inside = [], None, False
    for line in lines:
        if not inside:
            m = SECTION.match(line)
            if m and m.group('title').strip() == b'LAST KMSG':
                inside = True
                path = m.group('rest').split(b':')[0].decode('utf8', 'replace').strip()
            continue
        if TRAILER.match(line) or SECTION.match(line):
            break
        body.append(line)
    if not inside:
        # DumpFileToFd prints only an error line, no header, when open() fails.
        for line in lines:
            m = ERROR.match(line)
            if m:
                err = m.group('err').decode('utf8', 'replace')
                path = m.group('path').decode('utf8', 'replace')
                if 'permission denied' in err.lower():
                    return 'DENIED', {'path': path}
                return 'NOT_VISIBLE', {'path': path, 'error': err}
        return 'UNRECOGNISED', {}
    text = b'\n'.join(body).strip()
    if not text:
        return 'EMPTY', {'path': path}
    stamps = [float(m.group('ts')) for m in map(KLINE.match, body) if m]
    details = {
        'path': path,
        'bytes': len(text),
        'kernel_lines': len(stamps),
        'last_timestamp_s': max(stamps) if stamps else None,
        'shutdown_marker': bool(SHUTDOWN.search(text)),
        'panic_marker': bool(PANIC.search(text)),
    }
    return ('RETAINED' if details['shutdown_marker'] else 'PRESENT_NO_SHUTDOWN'), details


def marker_lines(data, pattern):
    """Lines inside LAST KMSG that match a sanitized marker pattern."""
    rx = re.compile(pattern.encode())
    out, inside = [], False
    for line in data.replace(b'\r\n', b'\n').split(b'\n'):
        if not inside:
            m = SECTION.match(line)
            inside = bool(m and m.group('title').strip() == b'LAST KMSG')
            continue
        if TRAILER.match(line) or SECTION.match(line):
            break
        if rx.search(line):
            out.append(line.decode('utf8', 'replace').strip())
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('reports', nargs='+', help='bugreport ZIP or extracted .txt, in capture order')
    ap.add_argument('--marker', help='regex for sanitized diagnostic lines to count')
    ap.add_argument('--show-marker-lines', action='store_true',
                    help='print matching lines (only for markers designed to be sanitized)')
    args = ap.parse_args(argv)
    status = 0
    for r in args.reports:
        try:
            data = load(r)
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            print(f'{Path(r).name}: STOP. {exc}')
            status = 2
            continue
        outcome, d = last_kmsg(data)
        print(f'{Path(r).name}: {outcome} - {OUTCOMES[outcome]}')
        for k, v in d.items():
            print(f'  {k}: {v}')
        if args.marker:
            hits = marker_lines(data, args.marker)
            print(f'  marker_lines: {len(hits)}')
            if args.show_marker_lines:
                for h in hits[:64]:
                    print('    ' + h)
    return status


if __name__ == '__main__':
    sys.exit(main())
