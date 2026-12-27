#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Issue 57. On the phone as root, camera app closed. No pictures saved."""
import pwd
import subprocess
import sys
import time

CAMERA = {
    'main': '/base/soc@0/cci@ac15000/i2c-bus@1/camera@10',
    'ultrawide': '/base/soc@0/cci@ac16000/i2c-bus@1/camera@20',
}
GST = """
import gi, sys
gi.require_version('Gst', '1.0')
from gi.repository import Gst
Gst.init(None)
p = Gst.parse_launch('pipewiresrc target-object=' + sys.argv[1] +
                     ' num-buffers=8 ! video/x-raw,width=1920,height=1080 ! '
                     'fakesink name=out sync=false signal-handoffs=true')
frames = []
p.get_by_name('out').connect('handoff', lambda sink, buf, pad: frames.append(buf.get_size()))
try:
    p.set_state(Gst.State.PLAYING)
    msg = p.get_bus().timed_pop_filtered(15*Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
    if msg is None:
        sys.exit('No PipeWire answer in 15 seconds')
    if msg.type == Gst.MessageType.ERROR:
        sys.exit(msg.parse_error()[0].message)
    if len(frames) != 8 or not all(frames):
        sys.exit('Incomplete PipeWire stream: ' + str(frames))
finally:
    p.set_state(Gst.State.NULL)
"""


def check():
    users = set(subprocess.check_output(['ps', '-o', 'user:32=', '-C', 'kwin_wayland'],
                                        text=True).split()) - {'sddm', 'root'}
    if len(users) != 1:
        sys.exit('STOP: expected one logged-in desktop user.')
    user = users.pop()
    runtime = '/run/user/' + str(pwd.getpwnam(user).pw_uid)
    desktop = ['runuser', '-u', user, '--', 'env', 'XDG_RUNTIME_DIR=' + runtime,
               'DBUS_SESSION_BUS_ADDRESS=unix:path=' + runtime + '/bus']
    version = subprocess.check_output(['dpkg-query', '-W', '-f=${Version}', 'libcamera0.4'],
                                      text=True).strip()
    if not version.endswith('+oneli7'):
        sys.exit('STOP: expected +oneli7, got ' + version)
    print('Checking issue 57 on', version)
    # Prime the long-lived client. Force the opposite route, then ask for
    # the old route again. Also switch normally, then repeat the same route.
    for direct, target in [(None, 'main'), ('ultrawide', 'main'),
                           (None, 'ultrawide'), ('main', 'ultrawide'),
                           ('main', 'main')]:
        if direct:
            time.sleep(2)
            print('cam', direct, flush=True)
            subprocess.run(['timeout', '-k', '3', '15', 'cam', '-c', CAMERA[direct],
                            '-s', 'width=1920,height=1080', '-C8'],
                           stdout=subprocess.DEVNULL, check=True)
        time.sleep(2)
        name = 'libcamera_input.' + CAMERA[target].replace('/', '_').replace('@', '_')
        print('PipeWire', target, flush=True)
        subprocess.run(desktop + ['timeout', '-k', '3', '22', 'python3', '-c', GST, name],
                       check=True)
        print('Received 8 frames', flush=True)
    print('PASS: five PipeWire captures, no media reset.')


if __name__ == '__main__':
    try:
        check()
    except (OSError, KeyError, subprocess.CalledProcessError) as e:
        sys.exit('STOP: camera handover failed, ' +
                 ('exit ' + str(e.returncode) if hasattr(e, 'returncode') else str(e)))
