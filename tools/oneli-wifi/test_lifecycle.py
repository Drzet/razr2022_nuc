import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import lifecycle as l
import maintenance as m
import kit
from test_maintenance import FakeMaintenance, Clock

def snap(admin="down", manager="unmanaged", carrier=True):
    return {"wifi": {"admin": admin, "carrier": False},
            "wired": {"admin": "up", "carrier": carrier},
            "networkmanager": {"wifi": manager, "wired": "connected"}}

def markers(a=0, b=1, rddm=0):
    return {"available": True, "expected_identity_line_counts": {"A": a, "B": b},
            "marker_line_counts": {"RDDM": rddm}, "raw_data_exported": False}

class FakeDriver:
    def __init__(self, backend=None):
        self.backend = backend
        self.calls = []
        self.sample = snap()
        self.evidence = markers()
        self.bound = True
        self.fail = None

    def preflight(self):
        self.calls.append("preflight")
    def load_once(self):
        self.calls.append("load")
        if self.backend:
            self.backend.driver = True
        if self.fail:
            raise self.fail
    def snapshot(self):
        return self.sample
    def interface_bound(self):
        return self.bound
    def markers(self, since):
        return self.evidence
    def trace_evidence(self, since, origin, end):
        return {"available": False}
    def ordinary_evidence(self):
        return {"associated": None, "bluetooth_connected": None, "counters": {}}
    def cleanup(self):
        self.calls.append("cleanup")
        if self.backend:
            self.backend.driver = False
        return True

class RegistrationTests(unittest.TestCase):
    def observe(self, d):
        c = Clock()
        return l.observe_registration(d, "B", ready_seconds=3, idle_seconds=2,
                                      monotonic=c.monotonic, sleep=c.sleep, epoch=lambda: 100)
    def test_success_down_state_only(self):
        d = FakeDriver()
        r = self.observe(d)
        self.assertEqual(r["status"], "down-state observation complete")
        self.assertTrue(r["network_isolation_effective"])
        self.assertTrue(r["expected_identity_marker_observed"])
        self.assertFalse(r["loaded_identity_proven"])
        self.assertEqual(r["phase_evidence"]["interface up"], "skipped")
        self.assertEqual(r["phase_evidence"]["MHI"], "unknown")
        self.assertEqual(d.calls, ["preflight", "load"])
    def test_early_activation(self):
        d = FakeDriver()
        d.sample = snap(admin="up")
        self.assertEqual(self.observe(d)["status"], "unexpected early activation")
    def test_unmanaged_unknown(self):
        d = FakeDriver()
        d.sample = snap(manager="unknown")
        self.assertEqual(self.observe(d)["status"], "wireless isolation unverified")
    def test_wired_link_change(self):
        d = FakeDriver()
        d.sample = snap(carrier=False)
        self.assertEqual(self.observe(d)["status"], "wired state changed")
    def test_registration_timeout(self):
        d = FakeDriver()
        d.bound = False
        self.assertEqual(self.observe(d)["status"], "registration timeout")
    def test_expected_identity_not_observed(self):
        d = FakeDriver()
        d.evidence = markers(b=0)
        self.assertEqual(self.observe(d)["status"], "identity marker unverified")
    def test_wrong_identity(self):
        d = FakeDriver()
        d.evidence = markers(a=1, b=0)
        self.assertEqual(self.observe(d)["status"], "alternate identity marker; review required")
    def test_passive_marker_stops(self):
        d = FakeDriver()
        d.evidence = markers(rddm=1)
        self.assertEqual(self.observe(d)["status"], "diagnostic marker; review required")
        self.assertEqual(d.calls, ["preflight", "load"])
    def test_full_transaction_driver_removed_before_path(self):
        backend = FakeMaintenance()
        d = FakeDriver(backend)
        c = Clock()
        def cleanup():
            backend.calls.append("driver cleanup")
            backend.driver = False
            return True
        d.cleanup = cleanup
        r = m.apply_session(backend, Path("/unused"), {}, "B", "base", 1, driver=d,
                            monotonic=c.monotonic, sleep=c.sleep)
        self.assertEqual(r["status"], "down-state observation complete")
        self.assertTrue(r["driver_restored"])
        self.assertTrue(r["firmware_restored"])
        self.assertLess(backend.calls.index("driver cleanup"), backend.calls.index("restore path"))
    def test_full_transaction_cleanup_failure_retains(self):
        backend = FakeMaintenance()
        d = FakeDriver(backend)
        d.cleanup = Mock(return_value=False)
        c = Clock()
        r = m.apply_session(backend, Path("/unused"), {}, "B", "base", 1, driver=d,
                            monotonic=c.monotonic, sleep=c.sleep)
        self.assertFalse(r["driver_restored"])
        self.assertFalse(r["firmware_restored"])
        self.assertTrue(backend.stage)
        self.assertNotIn("restore path", backend.calls)
    def test_interrupted_registration_cleans_up(self):
        backend = FakeMaintenance()
        d = FakeDriver(backend)
        d.fail = KeyboardInterrupt()
        c = Clock()
        r = m.apply_session(backend, Path("/unused"), {}, "B", "base", 1, driver=d,
                            monotonic=c.monotonic, sleep=c.sleep)
        self.assertEqual(r["status"], "interrupted")
        self.assertTrue(r["driver_restored"])
        self.assertTrue(r["staging_removed"])


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.root = Path(self.t.name)
        (self.root / "proc").mkdir()
        (self.root / "sys/module/qrtr_mhi").mkdir(parents=True)
        self.names = {"mhi", "qrtr_mhi", "mac80211", "cfg80211"}
        self.backend = Mock()
        self.backend.path.side_effect = lambda p: self.root / str(p).lstrip("/")
        self.backend.driver_present.side_effect = lambda: "ath11k_pci" in self.names
        self.backend.command.side_effect = self.command
        self.calls = []
        self.write_modules()
        self.d = l.LocalDriver(self.backend)
    def tearDown(self):
        self.t.cleanup()
    def write_modules(self):
        (self.root / "proc/modules").write_text("".join(n + " 123 0 - Live 0x0\n" for n in sorted(self.names)))
    def command(self, args, timeout=8):
        self.calls.append((args, timeout))
        if args[1] == "--show-depends":
            return b"insmod /lib/modules/test/mac80211.ko\ninsmod /lib/modules/test/ath11k.ko\ninsmod /lib/modules/test/ath11k_pci.ko\n"
        if args == ["modprobe", "--first-time", "ath11k_pci"]:
            self.names.update(l.DRIVERS)
        elif args[0] == "rmmod":
            self.names.remove(args[1])
        else:
            raise AssertionError("unexpected command")
        self.write_modules()
        return b""
    def test_actual_adapter_load_once_cleanup(self):
        before = self.names.copy()
        self.d.preflight()
        self.d.load_once()
        with self.assertRaises(ValueError):
            self.d.load_once()
        self.assertTrue(self.d.cleanup())
        self.assertEqual(self.names, before)
        self.assertEqual([x[0] for x in self.calls], [
            ["modprobe", "--show-depends", "ath11k_pci"],
            ["modprobe", "--first-time", "ath11k_pci"],
            ["rmmod", "ath11k_pci"], ["rmmod", "ath11k"]])
    def test_unexpected_dependencies_refused(self):
        self.names.remove("mac80211")
        self.write_modules()
        with self.assertRaisesRegex(ValueError, "prerequisites"):
            self.d.preflight()
    def test_override_rejected(self):
        with self.assertRaisesRegex(ValueError, "dependency plan"):
            l.parse_dependency_plan(b"install /bin/true\n")
    def test_external_module_retained(self):
        self.d.preflight()
        self.d.load_once()
        self.names.add("unrelated")
        self.write_modules()
        self.assertFalse(self.d.cleanup())
        self.assertIn("ath11k_pci", self.names)
    def test_timeout_retains(self):
        self.d.preflight()
        self.backend.command.side_effect = subprocess.TimeoutExpired("module", 30)
        with self.assertRaises(subprocess.TimeoutExpired):
            self.d.load_once()
        self.assertFalse(self.d.cleanup())


class OwnerObservationTests(unittest.TestCase):
    def run_window(self, samples, evidence=None):
        d = FakeDriver()
        d.snapshot = Mock(side_effect=samples)
        if evidence is not None:
            d.markers = Mock(side_effect=evidence)
        c = Clock()
        report = {"phase_evidence": {"interface up": "skipped"}, "carrier_observed": False}
        return l.observe_owner_use(d, "B", 0, 12, report, monotonic=c.monotonic, sleep=c.sleep)
    def test_owner_state_observation(self):
        active = snap(admin="up")
        active["wifi"]["carrier"] = True
        r = self.run_window([snap()] + [active]*11)
        self.assertEqual(r["status"], "ordinary-use observation complete")
        self.assertTrue(r["carrier_observed"])
        self.assertEqual(r["phase_evidence"]["interface up"], "pass")
    def test_owner_no_activity(self):
        r = self.run_window([snap()]*13)
        self.assertEqual(r["status"], "ordinary use not observed")
        self.assertEqual(r["phase_evidence"]["interface up"], "skipped")
    def test_owner_state_reverts(self):
        r = self.run_window([snap(admin="up"), snap()])
        self.assertEqual(r["status"], "ordinary-use state did not remain up")
    def test_passive_marker_stops(self):
        r = self.run_window([snap(admin="up")], [markers(rddm=1)])
        self.assertEqual(r["status"], "diagnostic marker; review required")
        self.assertEqual(r["phase_evidence"]["interface up"], "unknown")


class PassiveEvidenceTests(unittest.TestCase):
    def test_link_and_bt_metadata_not_exported(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stats = root / "sys/class/net/wlan0/statistics"
            stats.mkdir(parents=True)
            (stats / "rx_bytes").write_text("25")
            (stats / "tx_bytes").write_text("30")
            backend = Mock()
            backend.wifi = "wlan0"
            backend.path.side_effect = lambda p: root / str(p).lstrip("/")
            backend.command.side_effect = [b"Connected to aa:bb:cc:dd:ee:ff (on wlan0)\nSSID: owner-secret",
                                           b"Device 11:22:33:44:55:66 headset-secret",
                                           b"BSS aa:bb:cc:dd:ee:ff(on wlan0)\nSSID: private-network"]
            d = l.LocalDriver(backend)
            r = d.ordinary_evidence()
            self.assertTrue(r["associated"])
            self.assertTrue(r["bluetooth_connected"])
            self.assertEqual(r["scan_cache_count"], 1)
            self.assertEqual(r["counters"], {"rx_bytes": 25, "tx_bytes": 30})
            self.assertNotIn("secret", json.dumps(r))
            self.assertNotIn("aa:bb", json.dumps(r))
            self.assertEqual([c.args[0] for c in backend.command.call_args_list],
                             [["iw", "dev", "wlan0", "link"],
                              ["bluetoothctl", "--timeout", "3", "devices", "Connected"],
                              ["iw", "dev", "wlan0", "scan", "dump"]])
    def test_only_passive_normal_activity_reported(self):
        d = FakeDriver()
        active = snap(admin="up")
        d.snapshot = Mock(return_value=active)
        d.ordinary_evidence = Mock(side_effect=[
            {"associated": True, "bluetooth_connected": True, "counters": {"rx_bytes": 1, "tx_bytes": 2}},
            {"associated": True, "bluetooth_connected": True, "counters": {"rx_bytes": 3, "tx_bytes": 4}}
        ])
        c = Clock()
        result = l.observe_owner_use(d, "B", 0, 10, {"phase_evidence": {}},
                                   monotonic=c.monotonic, sleep=c.sleep)
        self.assertTrue(result["ordinary_evidence"]["bidirectional_counter_increase"])
        self.assertTrue(result["ordinary_evidence"]["simultaneous_wifi_bt_observed"])
        self.assertFalse(result["ordinary_evidence"]["connectivity_proven"])
        self.assertFalse(result["ordinary_evidence"]["bluetooth_coexistence_proven"])


class BindingTests(unittest.TestCase):
    def test_only_nominated_bound_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            device = root / "sys/bus/pci/devices/test"
            device.mkdir(parents=True)
            driver = root / "sys/bus/pci/drivers/ath11k_pci"
            driver.mkdir(parents=True)
            (device / "driver").symlink_to(driver)
            (device / "vendor").write_text("0x17cb\n")
            (device / "device").write_text("0x1103\n")
            iface = root / "sys/class/net/wlan0"
            iface.mkdir(parents=True)
            (iface / "device").symlink_to(device)
            backend = Mock()
            backend.wifi = "wlan0"
            backend.path.side_effect = lambda p: root / str(p).lstrip("/")
            self.assertTrue(l.LocalDriver(backend).interface_bound())
            (device / "device").write_text("0x9999")
            self.assertFalse(l.LocalDriver(backend).interface_bound())
    def test_load_failure_does_not_claim_owned_modules(self):
        t = AdapterTests()
        t.setUp()
        try:
            t.d.preflight()
            t.backend.command.side_effect = subprocess.CalledProcessError(1, "modprobe")
            with self.assertRaises(subprocess.CalledProcessError):
                t.d.load_once()
            self.assertFalse(t.d.cleanup())
        finally:
            t.tearDown()
