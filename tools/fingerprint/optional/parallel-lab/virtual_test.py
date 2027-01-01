# SPDX-License-Identifier: GPL-2.0-or-later
"""Private bus, simulated reader only. No system D-Bus or real credentials."""
import os, pathlib, pwd, socket, subprocess, sys, tempfile, time
import dbus
from contextlib import ExitStack
from supervisor import Transaction
ROOT = pathlib.Path(os.environ['LAB_SYSROOT']).resolve()
HERE = pathlib.Path(os.environ['LAB_BUILD_DIR']).resolve()

def wait_for(fn, timeout=5):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        try:
            val = fn()
            if val: return val
        except (dbus.DBusException, OSError): pass
        time.sleep(.025)
    raise RuntimeError('timed out waiting for fixture')

def stop(p):
    if p.poll() is None:
        p.terminate()
        try: p.wait(timeout=2)
        except subprocess.TimeoutExpired: p.kill(); p.wait()

def scan(path, value):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(2)
        s.connect(str(path)); s.sendall(('SCAN ' + value).encode())
        while s.recv(1024): pass

def main():
    assert os.getuid() != 0 and os.getuid() == os.geteuid()
    user = pwd.getpwuid(os.getuid()).pw_name
    with tempfile.TemporaryDirectory(prefix='oneli-lab-') as td, ExitStack() as stack:
        base = pathlib.Path(td)
        config=base/'private-bus.conf'
        config.write_text('<busconfig><type>session</type><listen>unix:path='+str(base/'bus.sock')+'</listen><auth>EXTERNAL</auth><policy context="default"><allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/></policy></busconfig>')
        bus = subprocess.Popen(['dbus-daemon', '--config-file='+str(config), '--nofork', '--print-address=1'], stdout=subprocess.PIPE, text=True, env={k:v for k,v in os.environ.items() if k != 'LD_LIBRARY_PATH'})
        stack.callback(stop, bus)
        address = bus.stdout.readline().strip()
        if not address.startswith('unix:path='+str(base/'bus.sock')):
            raise RuntimeError('private D-Bus unavailable; no virtual device test performed')
        os.environ['DBUS_SYSTEM_BUS_ADDRESS'] = address
        os.environ['ONELI_LAB_BUS_SOCKET'] = str(base/'bus.sock')
        # No stock system service activation is configured on the private bus.
        pol = subprocess.Popen([sys.executable, '-m', 'dbusmock', '--system', '-t', 'polkitd'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        stack.callback(stop, pol)
        conn = dbus.bus.BusConnection(address)
        mock = wait_for(lambda: conn.get_object('org.freedesktop.PolicyKit1','/org/freedesktop/PolicyKit1/Authority'), 5)
        mock.SetAllowed(['net.reactivated.fprint.device.verify','net.reactivated.fprint.device.enroll','net.reactivated.fprint.device.setusername'], dbus_interface='org.freedesktop.DBus.Mock')
        state, run = base/'state', base/'run'
        state.mkdir(); run.mkdir()
        sock = base/'sensor.sock'
        env = os.environ | {'STATE_DIRECTORY':str(state), 'RUNTIME_DIRECTORY':str(run), 'FP_VIRTUAL_DEVICE':str(sock)}
        log = open(base/'daemon.log','w+')
        stack.callback(log.close)
        daemon = subprocess.Popen([str(ROOT/'usr/libexec/fprintd'), '-t'], env=env, stdout=log, stderr=subprocess.STDOUT)
        stack.callback(stop, daemon)
        manager = wait_for(lambda: conn.get_object('net.reactivated.Fprint','/net/reactivated/Fprint/Manager'))
        devices = wait_for(lambda: manager.GetDevices(dbus_interface='net.reactivated.Fprint.Manager'))
        assert len(devices)==1
        dev = conn.get_object('net.reactivated.Fprint', devices[0])
        props = dbus.Interface(dev,'org.freedesktop.DBus.Properties')
        name = str(props.Get('net.reactivated.Fprint.Device','name'))
        assert 'Virtual device for debugging' == name, name
        wait_for(sock.exists)
        print('Actual daemon exposes isolated virtual device:', name, flush=True)
        # Enroll only synthetic virtual labels in temporary daemon storage.
        enroll = subprocess.Popen([str(ROOT/'usr/bin/fprintd-enroll'), '-f','right-index-finger',user], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        stack.callback(stop, enroll)
        for _ in range(10):
            if enroll.poll() is not None: break
            time.sleep(.15)
            if enroll.poll() is None:
                try: scan(sock,'test-print-A')
                except OSError:
                    if enroll.poll() is None: raise
        out = enroll.communicate(timeout=5)[0]
        assert enroll.returncode == 0, out
        print('Virtual enrollment PASS', flush=True)
        # Verify through packaged client and real fprintd/libfprint.
        verify = subprocess.Popen([str(ROOT/'usr/bin/fprintd-verify'), '-f','right-index-finger',user], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        stack.callback(stop, verify)
        time.sleep(.4); scan(sock,'test-print-A')
        out=verify.communicate(timeout=5)[0]
        assert 'verify-match' in out and verify.returncode == 0, out
        print('Virtual verification PASS', flush=True)
        # Packaged PAM worker in isolation, report real result even if sandbox blocks it.
        worker=[str(HERE/'pam-lab'),'finger',str(HERE/'conf')]
        with Transaction(base/'lease',worker,eligible=True) as tx:
            time.sleep(.5); scan(sock,'test-print-A')
            wait_for(lambda: tx.child is None or tx.child.poll() is not None)
            status=tx.child.returncode if tx.child else None
            print('Packaged private PAM worker status:', status, flush=True)
            if status == 0: assert tx.finger() == 'finger'
            else: assert tx.finger() is None
        with Transaction(base/'lease',worker,eligible=True) as tx:
            time.sleep(.3); assert tx.child is not None and tx.child.poll() is None
            child=tx.child; assert tx.cancel()=='cancel'; assert child.poll() is not None
        print('Running virtual PAM worker cancellation/reap PASS', flush=True)
        # A fresh real verify checks fprintd released the abandoned claim.
        def claim():
            dev.Claim(user,dbus_interface='net.reactivated.Fprint.Device'); return True
        wait_for(claim)
        dev.Release(dbus_interface='net.reactivated.Fprint.Device')
        print('Real daemon releases abandoned worker claim PASS', flush=True)
        if status != 0: raise RuntimeError('private packaged PAM fingerprint positive control failed')
if __name__ == '__main__': main()
