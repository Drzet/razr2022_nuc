#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Oneli +oneli6 ultrawide repeatability. Run as root with the camera app closed."""
import fcntl
import os
from pathlib import Path
import re
import signal
from statistics import median
import struct
import subprocess
import sys
import tempfile
import time

import numpy as np

# linux/videodev2.h, v4l2-controls.h, Linux asm-generic ioctl layout.
QUERY, GET, SET, FOCUS = 0xc0445624, 0xc008561b, 0xc008561c, 0x009a090a
UP = [415, 431, 447, 463, 479, 495, 503, 511, 527]
VISITS = [399] + UP + [543] + UP[::-1] + [399, 447, 511, 447]
WARM, HOLD = 90, 24
N = WARM + HOLD * len(VISITS)
SUFFIX = 'cci@ac16000/i2c-bus@1/camera@20'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def discover():
    ids = subprocess.check_output(['cam', '-l'], text=True, timeout=10,
                                  stderr=subprocess.STDOUT)
    cams = re.findall(r'^\d+: .*\((/\S*' + re.escape(SUFFIX) + r')\)$', ids, re.M)
    require(len(cams) == 1, 'Expected one HI1336 camera. ' + ids[-500:])
    nodes = []
    names = []
    for s in Path('/sys/class/video4linux').glob('v4l-subdev*'):
        name = (s / 'name').read_text().strip()
        if '9719' in name.lower():
            names.append(name)
        driver = s / 'device/driver'
        if driver.is_symlink() and driver.resolve().name == 'dw9719':
            nodes.append((Path('/dev') / s.name, s / 'device/power/runtime_status'))
    require(len(nodes) == 1, f'Expected one dw9719 subdevice, found {nodes}, names {names}')
    return cams[0], *nodes[0]


def control(fd, op=GET, value=0):
    buf = bytearray(struct.pack('=Ii', FOCUS, value))
    fcntl.ioctl(fd, op, buf)
    return struct.unpack('=Ii', buf)[1]


def validate(fd):
    q = bytearray(68)
    struct.pack_into('=I', q, 0, FOCUS)
    fcntl.ioctl(fd, QUERY, q)
    ident, kind, name, low, high, step, default, flags = struct.unpack_from('=II32s4iI', q)
    print('focus range', low, high, 'step', step, 'flags', hex(flags))
    require(ident == FOCUS and kind == 1 and not flags & 15 and step > 0 and
            all(low <= x <= high and (x-low) % step == 0 for x in VISITS),
            'Unexpected or locked focus control')


def contrast(g):
    lap = 4*g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var()) * 1000 / max(1, float(g.mean()))**2


def measure(frame):
    # Same central green Laplacian as quality-shot, plus temporal noise check.
    g = np.frombuffer(frame, np.uint8).reshape(1080, 1920, 4)[360:720, 640:1280, 1]
    g = g.astype(np.float32)
    return contrast(g), float(g.mean()), float((g >= 250).mean()*100), g


def read_frame(pipe, frame):
    view = memoryview(frame)
    signal.alarm(8)
    try:
        while view:
            n = pipe.readinto(view)
            require(n, 'Camera stopped mid-frame')
            view = view[n:]
    finally:
        signal.alarm(0)


def sweep(fd, pipe, frame, status):
    validate(fd)
    original = control(fd)
    require(original == 447, f'Expected installed ultrawide 447, got {original}')
    print('position | first 8 scores | last 8 median [min,max] | green | white% | averaged image score')
    results = {}
    try:
        for x in VISITS:
            require(status.read_text().strip() == 'active', 'Lens suspended')
            control(fd, SET, x)
            require(control(fd) == x, f'Control did not hold {x}')
            scores, levels, whites = [], [], []
            total = np.zeros((360, 640), np.float32)
            for i in range(HOLD):
                read_frame(pipe, frame)
                score, level, white, g = measure(frame)
                scores.append(score)
                if i >= HOLD-8:
                    total += g
                    levels.append(level)
                    whites.append(white)
            require(control(fd) == x, f'Control changed during {x}')
            tail = scores[-8:]
            smooth = contrast(total / 8)
            results.setdefault(x, []).append(smooth)
            print(x, '|', ' '.join(f'{a:.1f}' for a in scores[:8]), '|',
                  f'{median(tail):.2f} [{min(tail):.2f},{max(tail):.2f}] |',
                  f'{median(levels):.1f} | {median(whites):.1f} | {smooth:.2f}', flush=True)
    finally:
        control(fd, SET, original)
        require(control(fd) == original, 'Focus restore failed')
        print('Restored control', original)
    print('Repeated positions, averaged image scores')
    for x in UP:
        print(x, ' '.join(f'{a:.2f}' for a in results[x]))


def run():
    cam, node, status = discover()
    print('Ultrawide', cam, node, flush=True)
    time.sleep(1.5)
    with tempfile.TemporaryDirectory(dir='/run') as tmp:
        fifo = tmp + '/frames.bin'
        os.mkfifo(fifo, 0o600)
        frame = bytearray(1920*1080*4)
        # cam opens and closes the same raw sink per frame. Hold both ends.
        with open(fifo, 'r+b', buffering=0) as pipe, tempfile.TemporaryFile(dir=tmp) as log:
            args = ['timeout', '--foreground', '-k', '4', '65', 'cam', '-c', cam, '-s', 'width=1920,height=1080,pixelformat=XRGB8888',
                    '--strict-formats', f'-C{N+12}', '--file=' + fifo]
            p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                for i in range(WARM):
                    read_frame(pipe, frame)
                require(status.read_text().strip() == 'active', 'DW9719 inactive after warmup')
                with open(node, 'r+b', buffering=0) as lens:
                    sweep(lens.fileno(), pipe, frame, status)
                for i in range(12):
                    read_frame(pipe, frame)
                require(p.wait(timeout=6) == 0, 'cam failed')
            finally:
                if p.poll() is None:
                    os.killpg(p.pid, signal.SIGINT)
                    try:
                        p.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        os.killpg(p.pid, signal.SIGKILL)
                        p.wait()
                log.seek(0)
                lines = log.read().decode(errors='replace').splitlines()
                for line in lines:
                    if 'Lens at' in line or 'write error' in line:
                        print(line)
                if sys.exc_info()[0] or p.returncode:
                    print('\n'.join(lines[-5:]))
                else:
                    require(not any('write error' in l for l in lines), 'Incomplete stream')
    print('Complete', N+12, 'frames in one stream')


def stop(signum, _):
    raise RuntimeError('Frame timeout' if signum == signal.SIGALRM else 'Interrupted')


if __name__ == '__main__':
    for sig in (signal.SIGALRM, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, stop)
    try:
        run()
    except (OSError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as e:
        sys.exit(f'STOP: {e}')
