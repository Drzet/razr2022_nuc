import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

import kit
import runtime

CLEAR = {"prediction_clear": True, "blockers": [], "loaded_identity_proven": False}

def snapshot(wifi="down", carrier=True, manager="unmanaged"):
    return {"wifi": {"admin": wifi, "carrier": False},
            "wired": {"admin": "up", "carrier": carrier},
            "networkmanager": {"wifi": manager, "wired": "connected"}}

class FakeClock:
    def __init__(self):
        self.now = 0
    def monotonic(self):
        return self.now
    def sleep(self, seconds):
        self.now += seconds

class ObservationTests(unittest.TestCase):
    def run_case(self, samples, prediction=CLEAR, cleanup=None, seconds=2):
        clock = FakeClock()
        backend = Mock()
        backend.snapshot.side_effect = samples
        backend.markers.return_value = {"available": True, "raw_data_exported": False}
        backend.close.side_effect = cleanup
        out = runtime.observe(backend, prediction, seconds,
                              monotonic=clock.monotonic, sleep=clock.sleep, epoch=lambda: 123)
        backend.close.assert_called_once()
        self.assertFalse(out["state_modified_by_observer"])
        self.assertFalse(out["hardware_restoration_verified"])
        return out, backend

    def test_complete(self):
        out, backend = self.run_case([snapshot()] * 3)
        self.assertEqual(out["status"], "observation complete")
        self.assertTrue(out["observer_resources_released"])
        self.assertEqual(len(out["samples"]), 3)
        backend.markers.assert_called_once_with(123)

    def test_ambiguous_preflight(self):
        out, backend = self.run_case([], {"prediction_clear": False})
        self.assertEqual(out["status"], "selection ambiguous")
        backend.snapshot.assert_not_called()
        backend.markers.assert_not_called()

    def test_early_activation(self):
        out, backend = self.run_case([snapshot(wifi="up")])
        self.assertEqual(out["status"], "initial wireless state not down")
        self.assertEqual(backend.snapshot.call_count, 1)

    def test_unmanaged_state_unknown(self):
        out, _ = self.run_case([snapshot(manager="unknown")])
        self.assertEqual(out["status"], "wireless manager isolation unverified")

    def test_observed_activation_stops(self):
        out, _ = self.run_case([snapshot(), snapshot(wifi="up")])
        self.assertEqual(out["status"], "wireless administrative state changed")

    def test_wired_link_unknown(self):
        out, _ = self.run_case([snapshot(carrier=None)])
        self.assertEqual(out["status"], "wired link unverified")

    def test_wired_link_drop(self):
        out, _ = self.run_case([snapshot(), snapshot(carrier=False)])
        self.assertEqual(out["status"], "wired link changed")

    def test_wired_manager_state_change(self):
        second = snapshot()
        second["networkmanager"]["wired"] = "disconnected"
        out, _ = self.run_case([snapshot(), second])
        self.assertEqual(out["status"], "wired link changed")

    def test_manager_state_change(self):
        out, _ = self.run_case([snapshot(), snapshot(manager="connecting")])
        self.assertEqual(out["status"], "wireless manager state changed")

    def test_interruption(self):
        out, _ = self.run_case([snapshot(), KeyboardInterrupt()])
        self.assertEqual(out["status"], "interrupted")
        self.assertTrue(out["observer_resources_released"])

    def test_timeout(self):
        out, _ = self.run_case([subprocess.TimeoutExpired("read-only", 2)])
        self.assertEqual(out["status"], "observation unavailable")

    def test_cleanup_failure_is_not_restoration_success(self):
        out, _ = self.run_case([snapshot()] * 3, cleanup=OSError("failed"))
        self.assertFalse(out["observer_resources_released"])
        self.assertFalse(out["hardware_restoration_verified"])

    def test_invalid_duration(self):
        for seconds in (-1, 0, 121):
            with self.assertRaises(ValueError):
                runtime.observe(Mock(), CLEAR, seconds)


class ActualReadOnlyAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for iface, carrier, flags in (("wlan0", "0", "0x1002"), ("eth0", "1", "0x1003")):
            directory = self.root / "sys/class/net" / iface
            directory.mkdir(parents=True)
            (directory / "carrier").write_text(carrier)
            (directory / "flags").write_text(flags)
        self.calls = []
    def tearDown(self):
        self.tmp.cleanup()
    def mock_run(self, args, **kw):
        self.calls.append(args)
        self.assertTrue(kw["check"])
        self.assertGreater(kw["timeout"], 0)
        if args[0] == "nmcli":
            self.assertEqual(args, ["nmcli", "--terse", "--fields", "DEVICE,TYPE,STATE", "device", "status"])
            return subprocess.CompletedProcess(args, 0, stdout=b"wlan0:wifi:unmanaged\neth0:ethernet:connected\nprivate:ethernet:connected\n")
        self.assertEqual(args, ["journalctl", "--dmesg", "--boot", "--since", "@123", "--lines=256", "--no-pager", "--output=cat"])
        return subprocess.CompletedProcess(args, 0, stdout=b"ath11k RDDM mentioned; SSID SecretNetwork private:10.0.0.1")
    def test_actual_adapter_through_mocked_interfaces(self):
        backend = runtime.LocalObservation("wlan0", "eth0", self.root, self.mock_run)
        self.assertEqual(backend.snapshot(), snapshot())
        evidence = backend.markers(123)
        self.assertEqual(evidence["marker_line_counts"]["RDDM"], 1)
        self.assertNotIn("SecretNetwork", json.dumps(evidence))
        self.assertNotIn("10.0.0.1", json.dumps(evidence))
        self.assertEqual(len(self.calls), 2)
    def test_read_only_commands_unavailable(self):
        backend = runtime.LocalObservation("wlan0", "eth0", self.root,
                                           Mock(side_effect=subprocess.TimeoutExpired("status", 3)))
        self.assertEqual(backend.manager_states(), {"wifi": "unknown", "wired": "unknown"})
        self.assertEqual(backend.markers(0), {"available": False})
    def test_invalid_interface(self):
        for iface in ("../foo", ".", "..", "wlan0:1", "/sys"):
            with self.assertRaises(ValueError):
                runtime.LocalObservation(iface, "eth0", self.root, self.mock_run)
    def test_prediction_competing_api2_candidate(self):
        base = self.root / "lib/firmware" / kit.DEST
        base.mkdir(parents=True)
        manifests = {"profiles": {"A": {}}}
        for name in kit.NAMES:
            data = name.encode()
            (base / name).write_bytes(data)
            manifests["profiles"]["A"][name] = {"sha256": hashlib.sha256(data).hexdigest()}
        self.assertTrue(runtime.inspect(self.root, "test", "base", "A", manifests)["prediction_clear"])
        (base / "firmware-2.bin").write_bytes(b"opaque")
        result = runtime.inspect(self.root, "test", "base", "A", manifests)
        self.assertIn("firmware-2.bin: alternate API present", result["blockers"])
        self.assertFalse(result["prediction_clear"])
