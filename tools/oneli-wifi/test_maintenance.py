import unittest
from pathlib import Path
from unittest.mock import Mock
import maintenance as m

CUSTOM = "/run/oneli-wifi-kit-fixture/firmware"

class Clock:
    def __init__(self):
        self.now = 0
    def monotonic(self):
        return self.now
    def sleep(self, seconds):
        self.now += seconds

class FakeMaintenance:
    def __init__(self):
        self.calls = []
        self.path = ""
        self.stage = False
        self.exclusion = False
        self.lock = False
        self.driver = False
        self.wired = True
        self.clear = True
        self.fail = None
    def record(self, action):
        self.calls.append(action)
        if self.fail == action:
            raise OSError("mock failure")
    def acquire(self):
        self.record("acquire")
        self.lock = True
    def release(self):
        self.record("release")
        self.lock = False
    def driver_present(self):
        return self.driver
    def wired_ok(self):
        return self.wired
    def current_path(self):
        return self.path
    def set_path(self, path):
        self.record("set selection" if path == CUSTOM else "restore path")
        self.path = path
    def verify_baseline(self, original):
        pass
    def prepare_stage(self, inputs, manifest, profile, original):
        self.stage = True
        self.record("stage")
        return CUSTOM
    def predict(self, manifest, profile, selector, custom):
        self.record("predict")
        return {"prediction_clear": self.clear}
    def install_exclusion(self):
        self.exclusion = True
        self.record("exclude")
    def remove_exclusion(self):
        self.record("restore exclusion")
        self.exclusion = False
    def remove_stage(self):
        self.record("remove stage")
        self.stage = False
    def retained_session(self):
        return "oneli-wifi-kit-fixture" if self.stage else None


class MaintenanceTests(unittest.TestCase):
    def run_case(self, backend, hook=None):
        clock = Clock()
        def sleep(seconds):
            clock.sleep(seconds)
            if hook is not None:
                hook()
        return m.apply_session(backend, Path("/unused"), {}, "B", "base", 2,
                               monotonic=clock.monotonic, sleep=sleep)
    def test_success_order(self):
        backend = FakeMaintenance()
        r = self.run_case(backend)
        self.assertEqual(r["status"], "preparation interval complete")
        self.assertTrue(r["predicted_selection"])
        self.assertFalse(r["loaded_identity_proven"])
        self.assertTrue(r["network_isolation_declared"])
        self.assertFalse(r["network_isolation_effective"])
        self.assertTrue(r["firmware_restored"])
        self.assertTrue(r["network_config_restored"])
        self.assertTrue(r["staging_removed"])
        self.assertTrue(r["lock_released"])
        self.assertEqual(backend.path, "")
        self.assertEqual(backend.calls, ["acquire", "stage", "predict", "exclude", "set selection",
                                         "predict", "restore path", "restore exclusion", "remove stage", "release"])
    def test_lock_failure_does_not_touch(self):
        backend = FakeMaintenance()
        backend.fail = "acquire"
        r = self.run_case(backend)
        self.assertEqual(backend.calls, ["acquire"])
        self.assertEqual(r["failure_at"], "lock")
    def test_wired_not_ready(self):
        backend = FakeMaintenance()
        backend.wired = False
        r = self.run_case(backend)
        self.assertEqual(backend.calls, ["acquire", "release"])
        self.assertEqual(r["failure_at"], "preflight")
    def test_driver_already_loaded(self):
        backend = FakeMaintenance()
        backend.driver = True
        r = self.run_case(backend)
        self.assertEqual(backend.calls, ["acquire", "release"])
        self.assertEqual(r["failure_at"], "preflight")
    def test_nonempty_custom_path_preserved(self):
        backend = FakeMaintenance()
        backend.path = "/other/firmware"
        r = self.run_case(backend)
        self.assertEqual(backend.path, "/other/firmware")
        self.assertEqual(backend.calls, ["acquire", "release"])
    def test_competing_paths_no_live_changes(self):
        backend = FakeMaintenance()
        backend.clear = False
        r = self.run_case(backend)
        self.assertEqual(r["failure_at"], "stage")
        self.assertEqual(backend.calls, ["acquire", "stage", "predict", "remove stage", "release"])
    def test_stage_failure_cleanup(self):
        backend = FakeMaintenance()
        backend.fail = "stage"
        r = self.run_case(backend)
        self.assertFalse(backend.stage)
        self.assertNotIn("exclude", backend.calls)
        self.assertTrue(r["staging_removed"])
    def test_exclusion_failed_after_mutation(self):
        backend = FakeMaintenance()
        backend.fail = "exclude"
        r = self.run_case(backend)
        self.assertFalse(backend.exclusion)
        self.assertFalse(backend.stage)
        self.assertNotIn("set selection", backend.calls)
        self.assertEqual(r["failure_at"], "network isolation")
    def test_failed_path_write(self):
        backend = FakeMaintenance()
        backend.fail = "set selection"
        r = self.run_case(backend)
        self.assertTrue(r["firmware_restored"])
        self.assertTrue(r["network_config_restored"])
    def test_partial_path_write_recovered(self):
        backend = FakeMaintenance()
        def set_path(path):
            backend.path = path
            if path:
                raise OSError("mock interrupted write after mutation")
        backend.set_path = set_path
        r = self.run_case(backend)
        self.assertEqual(backend.path, "")
        self.assertTrue(r["firmware_restored"])
        self.assertTrue(r["staging_removed"])
    def test_interrupted(self):
        backend = FakeMaintenance()
        def interrupt():
            raise KeyboardInterrupt
        r = self.run_case(backend, interrupt)
        self.assertEqual(r["status"], "interrupted")
        self.assertTrue(r["staging_removed"])
    def test_wired_changed(self):
        backend = FakeMaintenance()
        r = self.run_case(backend, lambda: setattr(backend, "wired", False))
        self.assertEqual(r["status"], "wired state changed")
        self.assertTrue(r["staging_removed"])
    def test_external_driver_retains_session(self):
        backend = FakeMaintenance()
        r = self.run_case(backend, lambda: setattr(backend, "driver", True))
        self.assertEqual(r["status"], "external driver load; retained")
        self.assertTrue(backend.exclusion)
        self.assertEqual(backend.path, CUSTOM)
        self.assertTrue(backend.stage)
        self.assertFalse(r["firmware_restored"])
        self.assertIsNotNone(r["retained_session"])
        self.assertTrue(r["lock_released"])
    def test_external_path_not_overwritten(self):
        backend = FakeMaintenance()
        r = self.run_case(backend, lambda: setattr(backend, "path", "/another/path"))
        self.assertEqual(backend.path, "/another/path")
        self.assertFalse(r["firmware_restored"])
        self.assertTrue(backend.stage)
    def test_cleanup_path_write_failure(self):
        backend = FakeMaintenance()
        backend.fail = "restore path"
        r = self.run_case(backend)
        self.assertFalse(r["firmware_restored"])
        self.assertTrue(backend.exclusion)
        self.assertTrue(backend.stage)
    def test_cleanup_network_failure(self):
        backend = FakeMaintenance()
        backend.fail = "restore exclusion"
        r = self.run_case(backend)
        self.assertTrue(r["firmware_restored"])
        self.assertFalse(r["network_config_restored"])
        self.assertTrue(backend.stage)
    def test_cleanup_staging_failure(self):
        backend = FakeMaintenance()
        backend.fail = "remove stage"
        r = self.run_case(backend)
        self.assertTrue(r["network_config_restored"])
        self.assertFalse(r["staging_removed"])
        self.assertTrue(backend.stage)
    def test_cleanup_lock_failure(self):
        backend = FakeMaintenance()
        backend.fail = "release"
        r = self.run_case(backend)
        self.assertFalse(r["lock_released"])
    def test_parameter_encoding(self):
        self.assertEqual(m.encode_parameter(""), b"\x00")
        self.assertEqual(m.decode_parameter("\n"), "")
        self.assertEqual(m.encode_parameter(CUSTOM), CUSTOM.encode())
        self.assertEqual(m.decode_parameter(CUSTOM+"\n"), CUSTOM)
        for invalid in ("relative", "/bad\npath", "/bad\x00path", "/" + "x" * 255):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    m.encode_parameter(invalid)


class RealAdapterMockedInterfaces(unittest.TestCase):
    """Exercise real adapter against private files and mocked command responses."""
    def setUp(self):
        import tempfile
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for d in ("run/NetworkManager", "sys/module/firmware_class/parameters",
                  "sys/class/net", "sys/bus/pci/devices", "etc/NetworkManager/conf.d",
                  "sys/firmware/devicetree/base"):
            (self.root / d).mkdir(parents=True)
        (self.root / "sys/module/firmware_class/parameters/path").write_text("\n")
        self.adapter = m.LinuxMaintenance("wlan0", "eth0", root=self.root)
        self.adapter.work = self.root / "run/oneli-wifi-kit-fixture"
        self.adapter.work.mkdir()
    def tearDown(self):
        self.temp.cleanup()
    def test_platform_guard(self):
        compatible = self.root / "sys/firmware/devicetree/base/compatible"
        compatible.write_bytes(b"other,device\0")
        with self.assertRaisesRegex(ValueError, "not the assigned"):
            self.adapter.verify_platform()
        compatible.write_bytes(b"motorola,oneli\0qcom,sm8475\0")
        self.adapter.verify_platform()
    def test_real_sysfs_parameter_read_and_write_encoding(self):
        from unittest.mock import patch
        a = self.adapter
        self.assertEqual(a.current_path(), "")
        with patch.object(m.os, "open", return_value=42) as op, patch.object(m.os, "write", return_value=1) as wr, patch.object(m.os, "close") as close:
            a.set_path("")
            op.assert_called_once_with(self.root / "sys/module/firmware_class/parameters/path", m.os.O_WRONLY)
            wr.assert_called_once_with(42, b"\x00")
            close.assert_called_once_with(42)
    def test_real_nm_scoped_config_install_restore(self):
        from unittest.mock import patch
        a = self.adapter
        calls = []
        def command(args):
            calls.append(args)
            if args[-1] == "--print-config":
                paths = list((self.root / "run/NetworkManager/conf.d").glob("*.conf"))
                return paths[0].read_bytes()
            return b""
        a.command = command
        with patch.object(m.shutil, "which", return_value="/mock/NetworkManager"):
            a.install_exclusion()
        config = a.nm_file
        self.assertIn(b"match-device=interface-name:wlan0\nmanaged=0\n", config.read_bytes())
        self.assertNotIn(b"eth0", config.read_bytes())
        a.remove_exclusion()
        self.assertFalse(config.exists())
        self.assertEqual(calls, [["nmcli", "general", "reload", "conf"], ["/mock/NetworkManager", "--print-config"], ["nmcli", "general", "reload", "conf"]])
    def test_externally_changed_runtime_config_is_not_deleted(self):
        from unittest.mock import patch
        a = self.adapter
        def command(args):
            if args[-1] == "--print-config":
                return a.nm_file.read_bytes()
            return b""
        a.command = command
        with patch.object(m.shutil, "which", return_value="/mock/NetworkManager"):
            a.install_exclusion()
        a.nm_file.write_text("external change")
        with self.assertRaisesRegex(ValueError, "changed externally"):
            a.remove_exclusion()
        self.assertTrue(a.nm_file.exists())
        self.assertEqual(a.nm_file.read_text(), "external change")
    def test_driver_presence(self):
        with self.assertRaisesRegex(ValueError, "absent"):
            self.adapter.driver_present()
        dev = self.root / "sys/bus/pci/devices" / "fixture"
        dev.mkdir()
        (dev / "vendor").write_text("0x17cb\n")
        (dev / "device").write_text("0x1103\n")
        self.assertFalse(self.adapter.driver_present())
        (dev / "driver").symlink_to("mock-driver")
        self.assertTrue(self.adapter.driver_present())


class RecoveryTests(unittest.TestCase):
    def test_recovery_owned_session(self):
        backend = FakeMaintenance()
        backend.path = CUSTOM
        backend.exclusion = True
        backend.stage = True
        backend.attach_retained = Mock(return_value=(CUSTOM, ""))
        r = m.recover_session(backend, "oneli-wifi-kit-fixture")
        self.assertEqual(r["status"], "recovered")
        self.assertEqual(backend.path, "")
        self.assertFalse(backend.stage)
        self.assertFalse(backend.exclusion)
    def test_recovery_refuses_external_path(self):
        backend = FakeMaintenance()
        backend.path = "/external"
        backend.attach_retained = Mock(return_value=(CUSTOM, ""))
        r = m.recover_session(backend, "oneli-wifi-kit-fixture")
        self.assertEqual(r["status"], "recovery refused")
        self.assertEqual(backend.calls, ["acquire", "release"])
        self.assertEqual(backend.path, "/external")
    def test_recovery_refuses_live_driver(self):
        backend = FakeMaintenance()
        backend.driver = True
        backend.attach_retained = Mock(return_value=(CUSTOM, ""))
        r = m.recover_session(backend, "oneli-wifi-kit-fixture")
        self.assertEqual(r["status"], "recovery refused")
        backend.attach_retained.assert_not_called()


class OneliBaselineRegressionTests(unittest.TestCase):
    def run_case(self, backend, hook=None):
        clock = Clock()
        def sleep(seconds):
            clock.sleep(seconds)
            if hook:
                hook()
        return m.apply_session(backend, Path("/unused"), {}, "B", "base", 2,
                               monotonic=clock.monotonic, sleep=sleep)

    def test_baseline_clean_exit(self):
        backend = FakeMaintenance()
        backend.path = "/mnt/fw/image"
        r = self.run_case(backend)
        self.assertEqual(r["status"], "preparation interval complete")
        self.assertEqual(backend.path, "/mnt/fw/image")
        self.assertTrue(r["firmware_restored"])
        self.assertTrue(r["staging_removed"])

    def test_baseline_interrupt_restores(self):
        backend = FakeMaintenance()
        backend.path = "/mnt/fw/image"
        def interrupt():
            raise KeyboardInterrupt
        r = self.run_case(backend, interrupt)
        self.assertEqual(r["status"], "interrupted")
        self.assertEqual(backend.path, "/mnt/fw/image")
        self.assertTrue(r["firmware_restored"])

    def test_external_path_not_overwritten(self):
        backend = FakeMaintenance()
        backend.path = "/mnt/fw/image"
        r = self.run_case(backend, lambda: setattr(backend, "path", "/different"))
        self.assertFalse(r["firmware_restored"])
        self.assertEqual(backend.path, "/different")

    def test_retained_recovery_restores_original(self):
        backend = FakeMaintenance()
        backend.path = CUSTOM
        backend.stage = True
        backend.exclusion = True
        backend.attach_retained = Mock(return_value=(CUSTOM, "/mnt/fw/image"))
        r = m.recover_session(backend, "oneli-wifi-kit-fixture")
        self.assertEqual(r["status"], "recovered")
        self.assertEqual(backend.path, "/mnt/fw/image")
        self.assertFalse(backend.stage)

    def test_prerequisites_before_any_mutation(self):
        backend = FakeMaintenance()
        backend.path = "/mnt/fw/image"
        driver = Mock()
        driver.preflight.side_effect = ValueError("QRTR MHI readiness unverified")
        c = Clock()
        r = m.apply_session(backend, Path("/unused"), {}, "B", "base", 1,
                            monotonic=c.monotonic, sleep=c.sleep, driver=driver)
        self.assertEqual(r["failure_at"], "preflight")
        self.assertEqual(backend.calls, ["acquire", "release"])
        driver.load_once.assert_not_called()
        self.assertEqual(backend.path, "/mnt/fw/image")


class BaselineTreeTests(unittest.TestCase):
    def setUp(self):
        import tempfile, hashlib, kit
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for directory in ("run", "mnt/fw/image", "inputs", "lib/firmware"):
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        self.source = self.root / "mnt/fw/image"
        (self.source / "adsp.mdt").write_bytes(b"remoteproc")
        (self.source / "shared").mkdir()
        (self.source / "shared/other.bin").write_bytes(b"other")
        (self.source / "relative.mdt").symlink_to("adsp.mdt")
        self.variant = self.source / kit.DEST
        self.variant.mkdir(parents=True)
        (self.variant / "amss.bin").write_bytes(b"original-amss")
        (self.variant / "extra.bin").write_bytes(b"untouched")
        self.inputs = self.root / "inputs"
        entries = {}
        for name in kit.NAMES:
            data = ("staged-" + name).encode()
            (self.inputs / name).write_bytes(data)
            entries[name] = {"path": name, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
        self.manifest = {"synthetic": False, "profiles": {"B": entries}}
        self.adapter = m.LinuxMaintenance("wlan0", "eth0", root=self.root)
    def tearDown(self):
        self.temp.cleanup()
    def stage(self):
        from unittest.mock import patch
        class ReadOnly:
            f_flag = m.os.ST_RDONLY
        with patch.object(m.os, "statvfs", return_value=ReadOnly()):
            custom = self.adapter.prepare_stage(self.inputs, self.manifest, "B", "/mnt/fw/image")
        return self.root / custom.lstrip("/")
    def test_overlay_delegates_untouched_lookup_and_preserves_source(self):
        import kit, json
        stage = self.stage()
        self.assertEqual((stage / "adsp.mdt").read_bytes(), b"remoteproc")
        self.assertEqual((stage / "relative.mdt").read_bytes(), b"remoteproc")
        self.assertEqual((stage / "shared/other.bin").read_bytes(), b"other")
        self.assertEqual((stage / kit.DEST / "extra.bin").read_bytes(), b"untouched")
        self.assertEqual((stage / kit.DEST / "amss.bin").read_bytes(), b"staged-amss.bin")
        self.assertEqual((self.variant / "amss.bin").read_bytes(), b"original-amss")
        state = self.adapter.work / "state.json"
        self.assertEqual(state.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(state.read_text())["original_path"], "/mnt/fw/image")

    def test_api2_candidate_remains_visible_and_blocks(self):
        import qualification
        (self.variant / "firmware-2.bin").write_bytes(b"opaque")
        stage = self.stage()
        result = qualification.predict(self.root, "test", "/" + str(stage.relative_to(self.root)),
                                       "base", "B", self.manifest)
        self.assertFalse(result["prediction_clear"])
        self.assertIn("firmware-2.bin: alternate API present", result["blockers"])

    def test_writable_baseline_refused(self):
        # tempfile tree is writable; real baseline must be read-only.
        with self.assertRaisesRegex(ValueError, "read-only"):
            self.adapter.prepare_stage(self.inputs, self.manifest, "B", "/mnt/fw/image")
        self.assertIsNone(self.adapter.work)

    def test_retained_journal_real_adapter(self):
        from unittest.mock import patch
        class ReadOnly:
            f_flag = m.os.ST_RDONLY
        stage = self.stage()
        other = m.LinuxMaintenance("wlan0", "eth0", root=self.root)
        with patch.object(m.os, "statvfs", return_value=ReadOnly()):
            custom, original = other.attach_retained(stage.parent.name)
            self.assertEqual(original, "/mnt/fw/image")
            self.assertEqual(custom, "/" + str(stage.relative_to(self.root)))
            self.source.rename(self.source.with_name("old_image"))
            self.source.mkdir()
            with self.assertRaisesRegex(ValueError, "baseline tree changed"):
                other.verify_baseline(original)

    def test_retained_journal_mismatch(self):
        import json
        from unittest.mock import patch
        class ReadOnly:
            f_flag = m.os.ST_RDONLY
        stage = self.stage()
        record = stage.parent / "state.json"
        data = json.loads(record.read_text())
        data["original_path"] = "/not-the-documented-baseline"
        record.write_text(json.dumps(data))
        other = m.LinuxMaintenance("wlan0", "eth0", root=self.root)
        with patch.object(m.os, "statvfs", return_value=ReadOnly()):
            with self.assertRaisesRegex(ValueError, "unexpected firmware path"):
                other.attach_retained(stage.parent.name)
