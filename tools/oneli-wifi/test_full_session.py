"""End-to-end offline qualification of the actual transaction and report pipeline.

All interfaces, module inventory, firmware files and logs are synthetic. No
hardware, external commands, real clock sleeps or network calls are required.
"""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import kit
import lifecycle
import maintenance
import qualification
import timeline

from test_maintenance import Clock


class Fixture:
    """Private simulated filesystem and strict mocked command responses."""
    def __init__(self, directory, profile, scenario, baseline):
        self.root = Path(directory)
        self.profile = profile
        self.scenario = scenario
        self.original = baseline
        self.clock = Clock()
        self.calls = []
        self.names = {"mhi", "qrtr_mhi", "mac80211", "cfg80211"}
        self.initial_names = self.names.copy()
        self.loaded_at = None
        self.lock = False
        self.pci = self.root / "sys/bus/pci/devices/0000:01:00.0"
        self.wifi = self.root / "sys/class/net/wlan0"
        self.wired = self.root / "sys/class/net/eth0"
        self.param = self.root / str(maintenance.PARAMETER).lstrip("/")
        self.inputs = self.root / "inputs"
        for path in (self.pci, self.wired, self.param.parent, self.inputs,
                     self.root / "run/NetworkManager", self.root / "proc",
                     self.root / "sys/module/qrtr_mhi", self.root / "lib/firmware",
                     self.root / "sys/bus/pci/drivers/ath11k_pci", self.root / "mnt/fw/image"):
            path.mkdir(parents=True, exist_ok=True)
        self.param.write_text(baseline + "\n")
        (self.pci / "vendor").write_text("0x17cb\n")
        (self.pci / "device").write_text("0x1103\n")
        (self.wired / "flags").write_text("0x1")
        (self.wired / "carrier").write_text("1")
        self.baseline_other = self.root / "mnt/fw/image/other-device.bin"
        self.baseline_other.write_bytes(b"unrelated fixture")
        if scenario == "fallback":
            path = self.root / "lib/firmware" / kit.DEST / "firmware-2.bin"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"competing fixture")
        self.input_entries = {}
        for name in kit.NAMES:
            data = (profile + ":" + name if name in kit.NAMES[:2] else "shared:" + name).encode()
            path = self.inputs / name
            path.write_bytes(data)
            self.input_entries[name] = {"path": name, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
        if scenario == "missing":
            (self.inputs / "m3.bin").unlink()
        # Internal stage contract: prevalidated input records. This is NOT an
        # authentic firmware manifest and never enters the live CLI.
        self.manifest = {"synthetic": False, "profiles": {profile: self.input_entries}}
        self.module_inventory()
        self.backend = maintenance.LinuxMaintenance("wlan0", "eth0", root=self.root)
        self.backend.acquire = self.acquire
        self.backend.release = self.release
        self.backend.set_path = self.set_path
        self.backend.command = self.respond
        self.backend.observer.run = self.observer_run
        self.driver = lifecycle.LocalDriver(self.backend)

    def acquire(self):
        assert not self.lock
        self.lock = True

    def release(self):
        self.lock = False

    def set_path(self, value):
        # Regular temporary file models counted sysfs write/readback; original
        # adapter encoding is exercised independently by test_maintenance.
        maintenance.encode_parameter(value)
        self.calls.append(("parameter", "restore" if value == self.original else "select"))
        self.param.write_text(value + "\n")

    def module_inventory(self):
        (self.root / "proc/modules").write_text("".join(
            n + " 1 0 - Live 0x0\n" for n in sorted(self.names)))

    def register_fixture(self):
        self.names.update(lifecycle.DRIVERS)
        self.module_inventory()
        for name in lifecycle.DRIVERS:
            (self.root / "sys/module" / name).mkdir(exist_ok=True)
        self.loaded_at = self.clock.now

    def bind_fixture(self):
        self.wifi.mkdir(exist_ok=True)
        (self.pci / "driver").symlink_to(self.root / "sys/bus/pci/drivers/ath11k_pci")
        (self.wifi / "device").symlink_to(self.pci)
        (self.wifi / "statistics").mkdir()
        self.update_wifi(False)

    def update_wifi(self, up):
        (self.wifi / "flags").write_text("0x1" if up else "0x0")
        (self.wifi / "carrier").write_text("1" if up else "0")
        for field in ("rx_bytes", "tx_bytes"):
            (self.wifi / "statistics" / field).write_text(str(int(self.clock.now * 100)))

    def sleep(self, seconds):
        self.clock.sleep(seconds)
        if self.loaded_at is None:
            return
        elapsed = self.clock.now - self.loaded_at
        if self.scenario == "interrupt" and elapsed == 5:
            raise KeyboardInterrupt
        if self.scenario == "wired loss" and elapsed == 8:
            (self.wired / "carrier").write_text("0")
        if self.scenario == "external path" and elapsed == 8:
            self.param.write_text("/external/path\n")
        if elapsed >= 4 and not self.wifi.exists() and self.scenario not in ("SBL stall", "timeout"):
            self.bind_fixture()
        if self.wifi.exists():
            # In-memory input describing independent ordinary activity, not a
            # device command. The same observer handles these fixture samples.
            active = self.scenario not in ("no activity", "idle only") and elapsed >= 71
            if self.scenario == "early activation":
                active = True
            if self.scenario == "link dropped" and elapsed >= 75:
                active = False
            self.update_wifi(active)

    def messages(self):
        if self.loaded_at is None:
            return []
        if self.scenario == "SBL stall":
            return [(1, "SBL fixture stall")]
        if self.scenario == "timeout":
            return []
        identity = ("B" if self.profile == "A" else "A") if self.scenario == "wrong identity" else self.profile
        messages = [(1, timeline.MISSION),
                    (2, "fw_version 0x123 fw_build_timestamp fixture fw_build_id " + kit.VERSIONS[identity]),
                    (3, timeline.READY)]
        if self.scenario == "missing MHI":
            messages = messages[1:]
        if self.scenario == "RDDM":
            messages.append((73, timeline.RDDM))
        if self.scenario == "unscoped diagnostic":
            messages.append((73, "unscoped diagnostic RDDM"))
        return [(stamp, msg) for stamp, msg in messages if stamp <= self.clock.now - self.loaded_at]

    def respond(self, args, timeout=8):
        self.calls.append(tuple(args))
        assert 0 < timeout <= 30
        if args == ["modprobe", "--show-depends", "ath11k_pci"]:
            return b"insmod /lib/modules/mock/mac80211.ko\ninsmod /lib/modules/mock/ath11k.ko\ninsmod /lib/modules/mock/ath11k_pci.ko\n"
        if args == ["modprobe", "--first-time", "ath11k_pci"]:
            assert self.loaded_at is None
            assert self.backend.nm_file.exists()
            assert self.backend.current_path() != self.original
            self.register_fixture()
            return b""
        if args in (["rmmod", "ath11k_pci"], ["rmmod", "ath11k"]):
            if self.scenario == "restoration failure":
                raise subprocess.CalledProcessError(1, args)
            name = args[1]
            self.names.remove(name)
            (self.root / "sys/module" / name).rmdir()
            self.module_inventory()
            if name == "ath11k_pci" and self.wifi.exists():
                (self.pci / "driver").unlink()
                shutil.rmtree(self.wifi)
            return b""
        if args == ["nmcli", "general", "reload", "conf"]:
            return b""
        if args == ["/fixture/NetworkManager", "--print-config"]:
            return self.backend.nm_file.read_bytes()
        if args == ["nmcli", "--terse", "--fields", "DEVICE,TYPE,STATE", "device", "status"]:
            return b"eth0:ethernet:connected\nwlan0:wifi:unmanaged\n"
        if args[0] == "journalctl" and args[-1] in ("--output=cat", "--output=json"):
            prefix = "ath11k_pci " + self.pci.name + ": "
            messages = self.messages()
            if args[-1] == "--output=cat":
                return "\n".join(prefix + msg for _, msg in messages).encode()
            return "\n".join(json.dumps({"MESSAGE": prefix + msg, "__MONOTONIC_TIMESTAMP":
                    str(int((self.loaded_at + stamp) * 1_000_000))})
                    for stamp, msg in messages).encode()
        if args == ["iw", "dev", "wlan0", "link"]:
            if self.scenario == "optional unavailable":
                raise subprocess.TimeoutExpired(args, timeout)
            return b"Connected to 00:11:22:33:44:55\nSSID: fixture-private"
        if args == ["bluetoothctl", "--timeout", "3", "devices", "Connected"]:
            if self.scenario == "optional unavailable":
                raise subprocess.TimeoutExpired(args, timeout)
            return b"Device 00:11:22:33:44:66 fixture-private"
        if args == ["iw", "dev", "wlan0", "scan", "dump"]:
            if self.scenario == "optional unavailable":
                raise subprocess.TimeoutExpired(args, timeout)
            return b"BSS 00:11:22:33:44:55(on wlan0)\nSSID: fixture-private"
        raise AssertionError("unexpected mocked command: " + repr(args))

    def observer_run(self, args, **kwargs):
        return subprocess.CompletedProcess(args, 0, self.respond(args, kwargs["timeout"]))

    def run(self):
        class ReadOnly:
            f_flag = maintenance.os.ST_RDONLY

        with ExitStack() as stack:
            stack.enter_context(patch.object(maintenance.os, "statvfs", return_value=ReadOnly()))
            stack.enter_context(patch.object(maintenance.shutil, "which", return_value="/fixture/NetworkManager"))
            # Fail closed if any code attempts to escape the mock commands.
            stack.enter_context(patch.object(subprocess, "run", side_effect=AssertionError("real process forbidden")))
            stack.enter_context(patch.object(maintenance.time, "sleep", side_effect=AssertionError("real sleep forbidden")))
            return maintenance.apply_session(
                self.backend, self.inputs, self.manifest, self.profile, "base", 1,
                driver=self.driver, owner_seconds=0 if self.scenario == "idle only" else 20,
                monotonic=self.clock.monotonic, sleep=self.sleep)


class FullSessionTests(unittest.TestCase):
    def execute(self, profile, scenario, baseline="/mnt/fw/image"):
        with tempfile.TemporaryDirectory() as directory:
            f = Fixture(directory, profile, scenario, baseline)
            result = f.run()
            self.assertLessEqual(f.clock.now, 90 + 60 + 20)
            self.assertFalse(f.lock)
            self.assertLessEqual(f.calls.count(("modprobe", "--first-time", "ath11k_pci")), 1)
            self.assertEqual(f.baseline_other.read_bytes(), b"unrelated fixture")
            serialized = json.dumps(result)
            for private in ("fixture-private", "00:11:22:33:44", f.pci.name, directory):
                self.assertNotIn(private, serialized)
            phases = kit.evaluate(profile, result["events"])["phases"]
            if scenario not in ("restoration failure", "external path"):
                self.assertEqual(f.backend.current_path(), baseline)
                self.assertEqual(f.names, f.initial_names)
                self.assertFalse(f.wifi.exists())
                self.assertIsNone(result["retained_session"])
                self.assertFalse(list((f.root / "run/NetworkManager").rglob("*.conf")))
            else:
                self.assertIsNotNone(result["retained_session"])
                self.assertTrue(f.backend.nm_file.exists())
            if ("parameter", "restore") in f.calls:
                self.assertLess(f.calls.index(("rmmod", "ath11k")),
                                f.calls.index(("parameter", "restore")))
            return result, phases, f.calls

    def test_success_for_both_profiles_and_both_initial_paths(self):
        for profile in kit.VERSIONS:
            for baseline in maintenance.BASELINE_PATHS:
                with self.subTest(profile=profile, baseline=baseline):
                    r, phases, calls = self.execute(profile, "success", baseline)
                    self.assertEqual(r["status"], "ordinary-use observation complete")
                    self.assertEqual(phases["interface up"]["status"], "pass")
                    self.assertEqual(phases["cleanup"]["status"], "pass")
                    evidence = r["registration"]["ordinary_evidence"]
                    self.assertEqual(evidence["scan_cache_entries"], 1)
                    self.assertTrue(evidence["association_observed"])
                    self.assertTrue(evidence["bidirectional_counter_increase"])
                    self.assertTrue(evidence["simultaneous_wifi_bt_observed"])
                    self.assertFalse(evidence["fresh_scan_proven"])
                    self.assertFalse(evidence["connectivity_proven"])
                    self.assertFalse(evidence["bluetooth_coexistence_proven"])

    def test_actual_report_comparison(self):
        a, _, _ = self.execute("A", "RDDM")
        b, _, _ = self.execute("B", "success")
        comparison = qualification.compare(a["events"], b["events"])
        self.assertIn("different observed", comparison["verdict"])
        self.assertEqual(comparison["activation_evidence"]["A"], "activation failure; RDDM reported")
        self.assertEqual(comparison["activation_evidence"]["B"], "stable activation observed")

    def test_preflight_staging_failures_do_not_change_configuration(self):
        for profile in kit.VERSIONS:
            for scenario in ("missing", "fallback"):
                with self.subTest(profile=profile, scenario=scenario):
                    r, phases, calls = self.execute(profile, scenario)
                    self.assertEqual(r["failure_at"], "stage")
                    self.assertEqual(phases["cleanup"]["status"], "pass")
                    self.assertNotIn(("parameter", "select"), calls)
                    self.assertNotIn(("modprobe", "--first-time", "ath11k_pci"), calls)
                    self.assertNotIn(("nmcli", "general", "reload", "conf"), calls)

    def test_readiness_failures_stop_without_optional_queries(self):
        expected = {"SBL stall": "registration timeout", "timeout": "registration timeout",
                    "wrong identity": "alternate identity marker; review required",
                    "early activation": "unexpected early activation", "interrupt": "interrupted",
                    "wired loss": "wired state changed", "external path": "preparation failed"}
        for profile in kit.VERSIONS:
            for scenario, status in expected.items():
                with self.subTest(profile=profile, scenario=scenario):
                    r, phases, calls = self.execute(profile, scenario)
                    self.assertEqual(r["status"], status)
                    self.assertNotEqual(phases["interface up"]["status"], "pass")
                    self.assertFalse(any(c[0] in ("iw", "bluetoothctl") for c in calls))

    def test_no_positive_evidence_no_positive_verdict(self):
        for profile in kit.VERSIONS:
            for scenario in ("no activity", "idle only", "link dropped", "missing MHI",
                             "unscoped diagnostic", "restoration failure"):
                with self.subTest(profile=profile, scenario=scenario):
                    trial, phases, _ = self.execute(profile, scenario)
                    peer, _, _ = self.execute("B" if profile == "A" else "A", "success")
                    a, b = (trial, peer) if profile == "A" else (peer, trial)
                    self.assertTrue(qualification.compare(a["events"], b["events"])["verdict"].startswith("inconclusive"))
                    if scenario == "restoration failure":
                        self.assertEqual(phases["cleanup"]["status"], "failure")

    def test_optional_unavailable_does_not_fabricate_success(self):
        for profile in kit.VERSIONS:
            with self.subTest(profile=profile):
                r, phases, _ = self.execute(profile, "optional unavailable")
                self.assertEqual(phases["interface up"]["status"], "pass")
                self.assertEqual(phases["association"]["status"], "unknown")
                self.assertEqual(phases["scan"]["status"], "skipped")
                self.assertEqual(phases["traffic"]["status"], "unknown")
                self.assertEqual(phases["coexistence"]["status"], "unknown")
                self.assertEqual(phases["cleanup"]["status"], "pass")
                self.assertIsNone(r["registration"]["ordinary_evidence"]["scan_cache_entries"])


if __name__ == "__main__":
    unittest.main()
