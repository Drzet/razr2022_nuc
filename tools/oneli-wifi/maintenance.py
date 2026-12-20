#!/usr/bin/env python3
"""Reversible, owner-run firmware lookup and device-specific NM preparation.

Default is inspection only. Explicit registration mode can load and remove
only the assigned initially absent local driver modules once. No radio activation,
scan, association or traffic is initiated by the toolkit. Uncertain driver state
retains temporary inputs and isolation rather than mixing firmware or modifying
an external device.
"""
import argparse
import configparser
import fcntl
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time

import kit
import lifecycle
import qualification
import runtime

PARAMETER = Path("/sys/module/firmware_class/parameters/path")
NM_DIR = Path("/run/NetworkManager/conf.d")
MODULES = (Path("/sys/module/ath11k"), Path("/sys/module/ath11k_pci"))
LOCK = Path("/run/oneli-wifi-kit.lock")


def encode_parameter(value):
    # Pinned kernel param_set_copystring uses strlen and copies its terminator.
    # A single NUL is a non-zero length sysfs write setting an empty string.
    # Never use a newline: firmware_loader strips it only during lookup.
    kit.need(isinstance(value, str) and "\x00" not in value and "\n" not in value and "\r" not in value,
             "invalid firmware parameter")
    kit.need(not value or Path(value).is_absolute(), "firmware parameter must be absolute")
    payload = value.encode("utf-8")
    kit.need(len(payload) <= 255, "firmware parameter too long")
    return payload or b"\x00"


def decode_parameter(raw):
    kit.need(raw.endswith("\n"), "unexpected parameter format")
    value = raw[:-1]
    encode_parameter(value)
    return value


class LinuxMaintenance:
    """Fixed local configuration operations, isolated from test interfaces."""
    def __init__(self, wifi, wired, root=Path("/")):
        self.root = root.resolve(strict=True)
        self.observer = runtime.LocalObservation(wifi, wired, self.root)
        self.wifi = wifi
        self.wired = wired
        self.work = None
        self.nm_file = None
        self.nm_bytes = None
        self.nm_inode = None
        self.created_dir = False
        self.lock_fd = None

    def path(self, absolute):
        return self.root / str(absolute).lstrip("/")

    def verify_platform(self):
        compatible = self.path("/sys/firmware/devicetree/base/compatible").read_bytes()
        kit.need(b"motorola,oneli" in compatible.split(b"\0"), "not the assigned Oneli platform")

    def acquire(self):
        self.verify_platform()
        kit.need(os.geteuid() == 0, "apply requires administrative privileges")
        fd = os.open(self.path(LOCK), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            st = os.fstat(fd)
            kit.need(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1,
                     "maintenance lock not root-owned regular file")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BaseException:
            os.close(fd)
            raise
        self.lock_fd = fd

    def release(self):
        if self.lock_fd is not None:
            os.close(self.lock_fd)
            self.lock_fd = None

    def driver_present(self):
        # Do not infer absent modules prove no built-in driver; also require no
        # interface at the nominated name and no WLAN PCI driver binding.
        pci = self.path("/sys/bus/pci/devices")
        kit.need(pci.is_dir(), "PCI inventory unavailable")
        found = False
        for dev in pci.iterdir():
            if (dev / "vendor").read_text().strip() == "0x17cb" and (dev / "device").read_text().strip() == "0x1103":
                found = True
                if (dev / "driver").is_symlink():
                    return True
        kit.need(found, "assigned WLAN PCI function absent")
        return any(self.path(p).exists() for p in MODULES) or (self.path("/sys/class/net") / self.wifi).exists()

    def wired_ok(self):
        snapshot = self.observer.snapshot()
        return (snapshot["wired"]["admin"] == "up" and snapshot["wired"]["carrier"] is True
                and snapshot["networkmanager"]["wired"] in ("connected", "connected (externally)"))

    def current_path(self):
        return decode_parameter(self.path(PARAMETER).read_bytes().decode("utf-8"))

    def set_path(self, value):
        data = encode_parameter(value)
        # Sysfs parameter file: write once, no shell, no truncation/creation.
        fd = os.open(self.path(PARAMETER), os.O_WRONLY)
        try:
            kit.need(os.write(fd, data) == len(data), "short parameter write")
        finally:
            os.close(fd)

    def prepare_stage(self, inputs, manifest, profile):
        self.work = Path(tempfile.mkdtemp(prefix="oneli-wifi-kit-", dir=self.path("/run")))
        destination = self.work / "firmware"
        kit.stage(inputs, manifest, profile, destination)
        return "/" + str(destination.relative_to(self.root))

    def predict(self, manifest, profile, selector, custom):
        return qualification.predict(self.root, platform.release(), custom, selector, profile, manifest)

    def install_exclusion(self):
        kit.need(self.work is not None, "no session directory")
        directory = self.path(NM_DIR)
        kit.need(directory.parent.is_dir() and not directory.parent.is_symlink(),
                 "NetworkManager runtime directory missing")
        if not directory.exists():
            directory.mkdir(mode=0o755)
            self.created_dir = True
        kit.need(directory.is_dir() and not directory.is_symlink(), "unsafe NetworkManager runtime directory")
        tag = self.work.name
        name = "99-" + tag + ".conf"
        path = directory / name
        kit.need(not (self.path("/etc/NetworkManager/conf.d") / name).exists(),
                 "runtime configuration shadowed")
        content = ("[device-" + tag + "]\nmatch-device=interface-name:" + self.wifi + "\nmanaged=0\n").encode()
        tmp = self.work / "nm.conf"
        tmp.write_bytes(content)
        os.chmod(tmp, 0o644)
        self.nm_file = path
        self.nm_bytes = content
        st = tmp.stat()
        self.nm_inode = (st.st_dev, st.st_ino)
        os.link(tmp, path)
        self.reload_nm()
        # Inspect on-disk merged configuration. This is a scoped declaration,
        # not evidence that the daemon has applied it to a future interface.
        binary = shutil.which("NetworkManager")
        kit.need(binary is not None, "NetworkManager configuration inspection unavailable")
        merged = self.command([binary, "--print-config"])
        parser = configparser.ConfigParser(interpolation=None, strict=False)
        parser.read_string(merged.decode("utf-8"))
        section = "device-" + tag
        kit.need(parser.has_section(section) and
                 parser.get(section, "match-device", fallback="") == "interface-name:" + self.wifi and
                 parser.get(section, "managed", fallback="") in ("0", "false", "no"),
                 "runtime exclusion absent from merged configuration")

    @staticmethod
    def command(args, timeout=8):
        return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              check=True, timeout=timeout,
                              env={**os.environ, "LC_ALL": "C"}).stdout

    def reload_nm(self):
        self.command(["nmcli", "general", "reload", "conf"])

    def remove_exclusion(self):
        if self.nm_file is not None:
            if self.nm_file.exists() or self.nm_file.is_symlink():
                st = self.nm_file.lstat()
                kit.need(stat.S_ISREG(st.st_mode) and (st.st_dev, st.st_ino) == self.nm_inode and
                         self.nm_file.read_bytes() == self.nm_bytes,
                         "runtime exclusion changed externally")
                self.nm_file.unlink()
            self.reload_nm()
            self.nm_file = None
        if self.created_dir:
            try:
                self.path(NM_DIR).rmdir()
            except OSError:
                # Another daemon or application may now use the directory;
                # don't remove anything unexpected.
                pass
            self.created_dir = False

    def remove_stage(self):
        if self.work is not None:
            shutil.rmtree(self.work)
            self.work = None

    def attach_retained(self, session):
        # Only recover a root-owned, private staging directory generated by
        # this toolkit; no caller-supplied filesystem path.
        kit.need(re.fullmatch(r"oneli-wifi-kit-[A-Za-z0-9_-]{6,40}", session),
                 "invalid retained session")
        work = self.path("/run") / session
        st = work.lstat()
        kit.need(stat.S_ISDIR(st.st_mode) and st.st_uid == os.geteuid() and
                 st.st_mode & 0o077 == 0, "retained directory not private")
        self.work = work
        nm = work / "nm.conf"
        live = self.path(NM_DIR) / ("99-" + session + ".conf")
        if nm.exists() or nm.is_symlink() or live.exists() or live.is_symlink():
            expected = ("[device-" + session + "]\nmatch-device=interface-name:" +
                        self.wifi + "\nmanaged=0\n").encode()
            ns = nm.lstat()
            kit.need(stat.S_ISREG(ns.st_mode) and ns.st_uid == os.geteuid() and
                     nm.read_bytes() == expected, "retained exclusion not owned")
            self.nm_file = live
            self.nm_bytes = expected
            self.nm_inode = (ns.st_dev, ns.st_ino)
            if live.exists() or live.is_symlink():
                ls = live.lstat()
                kit.need(stat.S_ISREG(ls.st_mode) and (ls.st_dev, ls.st_ino) == self.nm_inode,
                         "runtime exclusion changed externally")
        return "/run/" + session + "/firmware"

    def retained_session(self):
        return self.work.name if self.work is not None else None


def apply_session(backend, inputs, manifest, profile, selector, seconds, *,
                  monotonic=time.monotonic, sleep=time.sleep, driver=None, owner_seconds=0, notify=None):
    """Transaction, with external driver changes treated as an unsafe race."""
    kit.need(type(seconds) is int and 1 <= seconds <= 120, "duration outside bounds")
    kit.need(type(owner_seconds) is int and (owner_seconds == 0 or driver is not None and 10 <= owner_seconds <= 120),
             "invalid owner observation window")
    result = {"profile": profile, "status": "not started", "predicted_selection": False,
              "loaded_identity_proven": False, "network_isolation_declared": False,
              "network_isolation_effective": False, "firmware_restored": False,
              "network_config_restored": False, "staging_removed": False,
              "retained_session": None, "lock_released": False, "failure_at": None,
              "wired_after": None}
    locked = False
    staged = False
    nm_attempted = False
    path_attempted = False
    original = None
    custom = None
    driver_attempted = False
    phase = "lock"
    try:
        backend.acquire()
        locked = True
        phase = "preflight"
        kit.need(backend.wired_ok(), "wired state unverified")
        kit.need(not backend.driver_present(), "wireless driver or interface already present")
        original = backend.current_path()
        kit.need(original == "", "custom firmware path already in use")
        phase = "stage"
        staged = True
        custom = backend.prepare_stage(inputs, manifest, profile)
        encode_parameter(custom)
        kit.need(backend.predict(manifest, profile, selector, custom)["prediction_clear"],
                 "firmware lookup ambiguous")
        phase = "network isolation"
        nm_attempted = True
        backend.install_exclusion()
        result["network_isolation_declared"] = True
        kit.need(backend.wired_ok() and not backend.driver_present(), "state changed during preparation")
        phase = "firmware selection"
        path_attempted = True
        backend.set_path(custom)
        kit.need(backend.current_path() == custom, "firmware path readback mismatch")
        kit.need(backend.predict(manifest, profile, selector, custom)["prediction_clear"],
                 "firmware lookup ambiguous after selection")
        result["predicted_selection"] = True
        phase = "observation"
        if driver is not None:
            driver_attempted = True
            result["registration"] = lifecycle.observe_registration(
                driver, profile, owner_seconds=owner_seconds, monotonic=monotonic, sleep=sleep, notify=notify)
            result["status"] = result["registration"]["status"]
            result["network_isolation_effective"] = result["registration"]["network_isolation_effective"]
        start = monotonic()
        for _ in (range(seconds + 1) if driver is None else ()):
            if backend.driver_present():
                result["status"] = "external driver load; retained"
                break
            if backend.current_path() != custom:
                result["status"] = "external firmware parameter change"
                break
            if not backend.wired_ok():
                result["status"] = "wired state changed"
                break
            elapsed = monotonic() - start
            if elapsed >= seconds:
                result["status"] = "preparation interval complete"
                break
            sleep(min(1.0, max(0.0, seconds - elapsed)))
        if result["status"] == "not started":
            result["status"] = "sampling bound reached"
    except KeyboardInterrupt:
        result["status"] = "interrupted"
        result["failure_at"] = phase
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, configparser.Error):
        result["status"] = "preparation failed"
        result["failure_at"] = phase
    finally:
        if locked:
            # The external owner must not start the driver during this
            # preparation-only session. If it happened, avoid mixed loads and
            # possible automatic activation on removing NM exclusion.
            external = True
            if driver_attempted:
                result["driver_restored"] = False
                try:
                    result["driver_restored"] = driver.cleanup()
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                    pass
            try:
                external = backend.driver_present() or (driver_attempted and not result["driver_restored"])
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                pass
            if not external:
                try:
                    if path_attempted:
                        kit.need(not backend.driver_present(), "driver state changed during cleanup")
                        actual = backend.current_path()
                        if actual == custom:
                            backend.set_path(original)
                        kit.need(backend.current_path() == original, "path not restored")
                    result["firmware_restored"] = True
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                    pass
                # Do not remove selection materials or isolation if the path
                # still points into the staged tree.
                if result["firmware_restored"]:
                    try:
                        if nm_attempted:
                            kit.need(not backend.driver_present(), "driver state changed during cleanup")
                            backend.remove_exclusion()
                        result["network_config_restored"] = True
                    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                        pass
                    if result["network_config_restored"]:
                        try:
                            if staged:
                                backend.remove_stage()
                            result["staging_removed"] = True
                        except (OSError, ValueError, RuntimeError, KeyboardInterrupt):
                            pass
            result["retained_session"] = backend.retained_session()
            try:
                result["wired_after"] = backend.wired_ok()
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                pass
            try:
                backend.release()
                result["lock_released"] = True
            except (OSError, RuntimeError, KeyboardInterrupt):
                pass
    return result


def recover_session(backend, session):
    """Restore only a toolkit-owned retained preparation, with driver absent."""
    out = {"status": "recovery refused", "firmware_restored": False,
           "network_config_restored": False, "staging_removed": False,
           "lock_released": False}
    locked = False
    try:
        backend.acquire()
        locked = True
        kit.need(not backend.driver_present(), "driver present")
        kit.need(backend.wired_ok(), "wired link unverified")
        custom = backend.attach_retained(session)
        actual = backend.current_path()
        kit.need(actual in ("", custom), "custom path changed externally")
        kit.need(not backend.driver_present(), "driver state changed")
        if actual == custom:
            backend.set_path("")
        kit.need(backend.current_path() == "", "firmware path not restored")
        out["firmware_restored"] = True
        kit.need(not backend.driver_present(), "driver state changed")
        backend.remove_exclusion()
        out["network_config_restored"] = True
        backend.remove_stage()
        out["staging_removed"] = True
        out["status"] = "recovered"
    except KeyboardInterrupt:
        out["status"] = "interrupted"
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        pass
    finally:
        if locked:
            try:
                backend.release()
                out["lock_released"] = True
            except (OSError, RuntimeError, KeyboardInterrupt):
                pass
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("inputs", type=Path)
    prepare.add_argument("manifest", type=Path)
    prepare.add_argument("profile", choices=kit.VERSIONS)
    prepare.add_argument("--selector", choices=qualification.SELECTORS, required=True)
    prepare.add_argument("--seconds", type=int, default=30)
    prepare.add_argument("--register-driver", action="store_true", help="one local driver registration with passive idle observation; no radio activation")
    prepare.add_argument("--observe-owner-use", type=int, default=0, metavar="SECONDS", help="optional bounded passive observation of independently initiated ordinary use")
    recovery = sub.add_parser("recover")
    recovery.add_argument("session")
    for q in (prepare, recovery):
        q.add_argument("--wireless", required=True)
        q.add_argument("--wired", required=True)
        q.add_argument("--apply", action="store_true", help="enable reversible local maintenance")
    a = p.parse_args()
    def interrupt(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupt)
    try:
        backend = LinuxMaintenance(a.wireless, a.wired)
        if a.mode == "recover":
            kit.need(re.fullmatch(r"oneli-wifi-kit-[A-Za-z0-9_-]{6,40}", a.session), "invalid retained session")
            if not a.apply:
                result = {"dry_run": True, "system_modified": False, "recovery_attempted": False}
            else:
                result = recover_session(backend, a.session)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0 if (not a.apply or result["status"] == "recovered" and result["lock_released"]) else 2
        m = kit.validate(a.inputs, json.loads(a.manifest.read_text()))
        kit.need(a.observe_owner_use == 0 or a.register_driver and 10 <= a.observe_owner_use <= 120, "invalid owner observation window")
        if not a.apply:
            result = {"profile": a.profile, "public_source": m.get("public_source", "checkout"),
                      "dry_run": True, "validated": True, "system_modified": False,
                      "loaded_identity_proven": False}
        else:
            result = apply_session(backend, a.inputs, m, a.profile, a.selector, a.seconds,
                                   driver=lifecycle.LocalDriver(backend) if a.register_driver else None, owner_seconds=a.observe_owner_use,
                                   notify=lambda message: print(message, file=sys.stderr, flush=True))
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if (not a.apply or result["status"] in ("preparation interval complete", "down-state observation complete", "ordinary-use observation complete") and
                     result["firmware_restored"] and result["network_config_restored"] and
                     result["staging_removed"] and result["lock_released"] and result["wired_after"] is True) else 2
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        return 130
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError):
        print("FAILED: invalid or unavailable maintenance inputs", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
