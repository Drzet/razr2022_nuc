#!/usr/bin/env python3
"""Reversible, owner-run firmware lookup and device-specific NM preparation.

Default is inspection only. Explicit registration mode can load and remove
only the assigned initially absent local driver modules once. Opt-in health-check
mode performs ordinary local Wi-Fi operations. Uncertain driver state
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
import health
import timeline
import qualification
import runtime

PARAMETER = Path("/sys/module/firmware_class/parameters/path")
NM_DIR = Path("/run/NetworkManager/conf.d")
MODULES = (Path("/sys/module/ath11k"), Path("/sys/module/ath11k_pci"))
LOCK = Path("/run/oneli-wifi-kit.lock")
BASELINE_PATHS = ("", "/mnt/fw/image")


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


def validate_original(value):
    encode_parameter(value)
    kit.need(value in BASELINE_PATHS, "unexpected firmware path")
    return value


def mirror_baseline(source, destination):
    """Delegate every non-overridden existing firmware lookup to the RO source.

    Descend only into the real directories already made by kit.stage; untouched
    directory subtrees are linked as a whole. Never modify the original tree.
    """
    kit.need(source.is_dir() and not source.is_symlink(), "baseline firmware tree unavailable")
    kit.need(destination.is_dir() and not destination.is_symlink(), "invalid staged firmware tree")
    original_root = source.resolve(strict=True)
    allowed = {kit.DEST / n for n in kit.NAMES} | {kit.DEST / "nfa765" / n for n in kit.NAMES}

    def merge(src, dst, relative):
        kit.need(src.resolve(strict=True).is_relative_to(original_root),
                 "baseline overlay directory resolves outside baseline")
        for entry in src.iterdir():
            target = dst / entry.name
            rel = relative / entry.name
            if target.exists() or target.is_symlink():
                if target.is_dir() and not target.is_symlink():
                    kit.need(entry.is_dir(), "baseline directory conflict")
                    merge(entry, target, rel)
                else:
                    kit.need(rel in allowed and target.is_file() and not target.is_symlink()
                             and not entry.is_dir(), "unexpected overlay conflict")
                    # Only the selected validated firmware files replace existing names.
            else:
                # Link the original pathname rather than copying contents or
                # reinterpreting relative symlinks; kernel lookup semantics stay intact.
                target.symlink_to(entry.absolute())
    merge(source, destination, Path())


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
        self.baseline_identity = None
        self.created_dir = False
        self.lock_fd = None

    def path(self, absolute):
        return self.root / str(absolute).lstrip("/")

    def verify_platform(self):
        compatible = self.path("/sys/firmware/devicetree/base/compatible").read_bytes()
        kit.need(b"motorola,oneli" in compatible.split(b"\0"), "not the assigned Oneli platform")

    def verify_loader_namespace(self):
        # Firmware loader resolves paths from init's mount namespace.
        kit.need(os.readlink(self.path("/proc/self/ns/mnt")) ==
                 os.readlink(self.path("/proc/1/ns/mnt")), "not in init mount namespace")
        a, b = self.root.stat(), self.path("/proc/1/root").stat()
        kit.need((a.st_dev, a.st_ino) == (b.st_dev, b.st_ino), "not in init filesystem root")

    def acquire(self):
        self.verify_platform()
        self.verify_loader_namespace()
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

    def baseline_snapshot(self, original):
        validate_original(original)
        if not original:
            return None
        source = self.path(original)
        kit.need(source.is_dir() and not source.is_symlink() and
                 os.statvfs(source).f_flag & os.ST_RDONLY,
                 "documented baseline firmware tree must be mounted read-only")
        st = source.stat()
        return [st.st_dev, st.st_ino]

    def verify_baseline(self, original):
        kit.need(self.baseline_snapshot(original) == self.baseline_identity, "baseline tree changed")

    def prepare_stage(self, inputs, manifest, profile, original):
        self.baseline_identity = self.baseline_snapshot(original)
        self.work = Path(tempfile.mkdtemp(prefix="oneli-wifi-kit-", dir=self.path("/run")))
        destination = self.work / "firmware"
        custom = "/" + str(destination.relative_to(self.root))
        # Persist exact recovery metadata before any live parameter or NM mutation.
        state = {"schema": 1, "session": self.work.name, "original_path": original,
                 "custom_path": custom, "wireless": self.wifi, "wired": self.wired,
                 "baseline_identity": self.baseline_identity}
        fd = os.open(self.work / "state.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        kit.stage(inputs, manifest, profile, destination)
        if original:
            mirror_baseline(self.path(original), destination)
        self.verify_baseline(original)
        return custom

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
        record = work / "state.json"
        rs = record.lstat()
        kit.need(stat.S_ISREG(rs.st_mode) and rs.st_uid == os.geteuid() and
                 rs.st_nlink == 1 and rs.st_mode & 0o077 == 0, "retained state not private")
        state = json.loads(record.read_bytes())
        custom = "/run/" + session + "/firmware"
        kit.need(isinstance(state, dict) and set(state) == {"schema", "session", "original_path",
                 "custom_path", "wireless", "wired", "baseline_identity"} and state["schema"] == 1 and
                 state["session"] == session and state["custom_path"] == custom and
                 state["wireless"] == self.wifi and state["wired"] == self.wired,
                 "retained state mismatch")
        original = validate_original(state["original_path"])
        self.baseline_identity = state["baseline_identity"]
        self.verify_baseline(original)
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
        return custom, original

    def retained_session(self):
        return self.work.name if self.work is not None else None


def apply_session(backend, inputs, manifest, profile, selector, seconds, *,
                  monotonic=time.monotonic, sleep=time.sleep, driver=None, owner_seconds=0, notify=None, health_check=None):
    """Transaction, with external driver changes treated as an unsafe race."""
    kit.need(type(seconds) is int and 1 <= seconds <= 120, "duration outside bounds")
    kit.need(type(owner_seconds) is int and (owner_seconds == 0 or driver is not None and 10 <= owner_seconds <= 120),
             "invalid owner observation window")
    kit.need(health_check is None or driver is not None and owner_seconds == 0, "health checks require driver registration and no passive window")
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
    health_attempted = False
    timeline_origin = monotonic()
    phase = "lock"
    try:
        backend.acquire()
        locked = True
        phase = "preflight"
        kit.need(backend.wired_ok(), "wired state unverified")
        kit.need(not backend.driver_present(), "wireless driver or interface already present")
        original = backend.current_path()
        validate_original(original)
        # Prerequisite checks are performed before staging or applying any
        # network/firmware changes; load_once also rechecks the module baseline.
        if driver is not None:
            driver.preflight()
        if health_check is not None:
            health_check.preflight()
        phase = "stage"
        staged = True
        custom = backend.prepare_stage(inputs, manifest, profile, original)
        encode_parameter(custom)
        kit.need(backend.predict(manifest, profile, selector, custom)["prediction_clear"],
                 "firmware lookup ambiguous")
        phase = "network isolation"
        nm_attempted = True
        backend.install_exclusion()
        result["network_isolation_declared"] = True
        kit.need(backend.wired_ok() and not backend.driver_present() and backend.current_path() == original,
                 "state changed during preparation")
        phase = "firmware selection"
        backend.verify_baseline(original)
        path_attempted = True
        backend.set_path(custom)
        kit.need(backend.current_path() == custom, "firmware path readback mismatch")
        kit.need(backend.predict(manifest, profile, selector, custom)["prediction_clear"],
                 "firmware lookup ambiguous after selection")
        result["predicted_selection"] = True
        phase = "observation"
        if driver is not None:
            timeline_origin = monotonic()
            def guard():
                backend.verify_baseline(original)
                kit.need(backend.current_path() == custom, "external firmware parameter change")
            driver_attempted = True
            health_attempted = health_check is not None
            result["registration"] = lifecycle.observe_registration(
                driver, profile, preflight_done=True, owner_seconds=owner_seconds, monotonic=monotonic, sleep=sleep, notify=notify, guard=guard, timeline_origin=timeline_origin, health_check=health_check)
            result["status"] = result["registration"]["status"]
            result["network_isolation_effective"] = result["registration"]["network_isolation_effective"]
        start = monotonic()
        for _ in (range(seconds + 1) if driver is None else ()):
            if backend.driver_present():
                result["status"] = "external driver load; retained"
                break
            backend.verify_baseline(original)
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
            health_restored = True
            if health_attempted:
                health_restored = False
                try:
                    health_restored = health_check.cleanup()
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                    pass
                result["health_restored"] = health_restored
            if driver_attempted:
                result["driver_restored"] = False
                try:
                    result["driver_restored"] = driver.cleanup()
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                    pass
            try:
                external = backend.driver_present() or (driver_attempted and not result["driver_restored"]) or not health_restored
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                pass
            if not external:
                try:
                    if path_attempted:
                        kit.need(not backend.driver_present(), "driver state changed during cleanup")
                        backend.verify_baseline(original)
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
    if driver is not None:
        cleanup_ok = ((not driver_attempted or result.get("driver_restored") is True) and result["firmware_restored"] and
                      result["network_config_restored"] and result["staging_removed"] and
                      result["lock_released"] and result["wired_after"] is True)
        result["events"] = timeline.build(profile, result.get("registration"), cleanup_ok,
                                          max(0.0, monotonic() - timeline_origin),
                                          result["predicted_selection"])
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
        custom, original = backend.attach_retained(session)
        # If a health-check profile retained after abnormal termination,
        # refuse to declare recovery without independent confirmation.
        if isinstance(backend, LinuxMaintenance):
            profiles = backend.command(["nmcli", "-g", "NAME", "connection", "show"]).decode().splitlines()
            kit.need(session + "-health" not in profiles, "temporary health profile remains")
        backend.verify_baseline(original)
        actual = backend.current_path()
        kit.need(actual in (original, custom), "custom path changed externally")
        kit.need(not backend.driver_present(), "driver state changed")
        if actual == custom:
            backend.set_path(original)
        kit.need(backend.current_path() == original, "firmware path not restored")
        out["firmware_restored"] = True
        kit.need(not backend.driver_present(), "driver state changed")
        backend.remove_exclusion()
        out["network_config_restored"] = True
        backend.remove_stage()
        out["staging_removed"] = True
        out["status"] = "recovered"
    except KeyboardInterrupt:
        out["status"] = "interrupted"
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError):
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
    prepare.add_argument("--reference-report", type=Path, help="optional previous opposite-profile report for automatic comparison")
    prepare.add_argument("--health-check", action="store_true", help="bounded ordinary local Wi-Fi health checks")
    prepare.add_argument("--connection-uuid", help="optional saved owner Wi-Fi connection UUID")
    prepare.add_argument("--local-peer", help="optional authorized directly connected private IPv4 peer")
    prepare.add_argument("--bluetooth-coexistence", action="store_true", help="check local peer while an existing Bluetooth connection remains connected")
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
        kit.need(not a.health_check or a.register_driver and not a.observe_owner_use,
                 "health checks require driver registration and no passive window")
        kit.need(a.health_check or not (a.connection_uuid or a.local_peer or a.bluetooth_coexistence),
                 "optional health checks require --health-check")
        reference = None
        if a.reference_report:
            kit.need(a.register_driver, "comparison requires a registration session")
            reference = json.loads(a.reference_report.read_text())
            opposite = "B" if a.profile == "A" else "A"
            kit.need(isinstance(reference, dict) and reference.get("profile") == opposite,
                     "reference must be a previous opposite-profile report")
            kit.evaluate(opposite, reference["events"])
        health_check = health.LocalHealth(backend, a.connection_uuid, a.local_peer,
                                        a.bluetooth_coexistence) if a.health_check else None
        if not a.apply:
            result = {"profile": a.profile, "public_source": m.get("public_source", "checkout"),
                      "dry_run": True, "validated": True, "system_modified": False,
                      "loaded_identity_proven": False}
        else:
            result = apply_session(backend, a.inputs, m, a.profile, a.selector, a.seconds,
                                   driver=lifecycle.LocalDriver(backend) if a.register_driver else None, owner_seconds=a.observe_owner_use,
                                   notify=lambda message: print(message, file=sys.stderr, flush=True), health_check=health_check)
            if reference is not None:
                first, second = (result, reference) if a.profile == "A" else (reference, result)
                result["comparison"] = qualification.compare(first, second)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if (not a.apply or result["status"] in ("preparation interval complete", "down-state observation complete", "ordinary-use observation complete", "normal health checks complete") and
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
