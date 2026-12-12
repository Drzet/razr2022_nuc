"""Host-only fixtures: fake configfs/UDC/module operations, real shell control flow."""
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
SCRIPT = SCRIPTS / "oneli-usb-acm.sh"
spec = importlib.util.spec_from_file_location("stage", SCRIPTS / "stage-oneli-usb-acm.py")
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)

FAKE = '''#!/bin/sh
case "$1" in
 uname) echo fixture-release ;;
 sleep) : ;;
 mount) mkdir -p "$5/usb_gadget" ;;
 mkdir)
    shift; mkdir "$@" || exit
    case "$1" in
      */oneli_diag) mkdir "$1/strings" "$1/configs" "$1/functions"
         if [ "${FAIL_BIND:-0}" = 1 ]; then mkdir "$1/UDC"; else : > "$1/UDC"; fi ;;
      */acm.diag) echo 7 > "$1/port_num" ;;
    esac ;;
 insmod) echo "$2" >> "$ONELI_ROOT/loads" ;;
 timeout) printf '%s\\n' "$*" >> "$ONELI_ROOT/sessions"; exit 1 ;;
 stty) : ;;
 *) exec "$@" ;;
esac
'''


class Runtime(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in ("etc", "sys/class/udc", "sys/module", "sys/kernel", "dev", "proc", "lib/modules/fixture-release"):
            (self.root / name).mkdir(parents=True, exist_ok=True)
        (self.root / "etc/oneli-acm.release").write_text("fixture-release\n")
        (self.root / "etc/oneli-acm.modules").write_text("gadget.ko\n")
        (self.root / "lib/modules/fixture-release/gadget.ko").touch()
        (self.root / "dev/ttyGS7").touch()
        fake = self.root / "bb"
        fake.write_text(FAKE)
        fake.chmod(0o755)
        self.env = dict(os.environ, BB=str(fake), ONELI_ROOT=str(self.root), ONELI_SELF=str(SCRIPT))
        self.options = 'options "razr.usb_diag=1 razr.usb_vid=0x1111 razr.usb_pid=0x2222"; '

    def udc(self, name):
        node = self.root / "sys/class/udc" / name
        node.mkdir()
        (node / "state").write_text("configured\n")
        return node / "state"

    def call(self, commands, env=None):
        return subprocess.run(["sh", "-c", '. "$1"; ' + commands, "fixture", str(SCRIPT)],
                              env=env or self.env, text=True, capture_output=True, timeout=5)

    def test_setup(self):
        self.udc("fixture-controller")
        result = self.call(self.options + "setup")
        self.assertEqual(result.returncode, 0, result.stderr)
        g = self.root / "sys/kernel/config/usb_gadget/oneli_diag"
        self.assertEqual((g / "UDC").read_text().strip(), "fixture-controller")
        self.assertEqual((g / "idVendor").read_text().strip(), "0x1111")
        self.assertEqual((g / "idProduct").read_text().strip(), "0x2222")
        self.assertEqual((g / "configs/c.1/acm.diag").resolve(), g / "functions/acm.diag")
        self.assertIn("tty=ttyGS7", result.stdout)
        self.assertIn("gadget.ko", (self.root / "loads").read_text())

    def test_absent(self):
        result = self.call(self.options + "setup")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("UDC_ABSENT", result.stdout)

    def test_ambiguous(self):
        self.udc("one"); self.udc("two")
        result = self.call(self.options + "setup")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("UDC_AMBIGUOUS", result.stdout)

    def test_explicit_selection(self):
        self.udc("one"); self.udc("two")
        result = self.call(self.options + "requested=two; setup")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("BOUND=two", result.stdout)

    def test_missing_module(self):
        self.udc("one")
        (self.root / "lib/modules/fixture-release/gadget.ko").unlink()
        result = self.call(self.options + "setup")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("MODULES_FAILED", result.stdout)

    def test_bind_failure(self):
        self.udc("one")
        result = self.call(self.options + "setup", dict(self.env, FAIL_BIND="1"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("BIND_FAILED", result.stdout)
        self.assertNotIn("BOUND=", result.stdout)

    def test_disconnect_reconnect(self):
        self.udc("one")
        result = self.call(self.options + 'setup || exit; cycle; printf "not-attached\\n" > "$ROOT/sys/class/udc/one/state"; cycle; printf "configured\\n" > "$ROOT/sys/class/udc/one/state"; cycle')
        self.assertEqual(result.returncode, 0, result.stderr)
        sessions = (self.root / "sessions").read_text().splitlines()
        self.assertEqual(len(sessions), 2)
        self.assertTrue(all(line.endswith("ttyGS7 0") for line in sessions))

    def test_default_disabled(self):
        (self.root / "proc/cmdline").write_text("razr.usb_diag_shell=1\n")
        result = self.call("run")
        self.assertEqual(result.returncode, 0)
        self.assertFalse((self.root / "loads").exists())

    def test_missing_identity(self):
        result = self.call('options "razr.usb_diag=1"; setup')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("IDENTITY_REQUIRED", result.stdout)

    def test_log_session(self):
        (self.root / "dev/kmsg").write_text("fixture buffered kernel message\nfixture continuing message\n")
        result = subprocess.run(["sh", str(SCRIPT), "session", str(self.root / "dev/ttyGS7"), "0"],
                                env=self.env, capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = (self.root / "dev/ttyGS7").read_text()
        for marker in ("RAZR_USB_ACM_READY_V1", "RAZR_USB_ACM_RELEASE=fixture-release", "RAZR_USB_ACM_KMSG_BEGIN", "fixture buffered kernel message", "fixture continuing message"):
            self.assertIn(marker, data)
        self.assertNotIn("ROOT_SHELL", data)


class Closure(unittest.TestCase):
    def test_module_dependency_order_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = [f"CONFIG_{name}=y" for name in stage.REQUIRED]
            config += ["CONFIG_USB_CONFIGFS=m", "CONFIG_MODULES=y"]
            config += [symbol + "=m" for symbol in stage.MODULES]
            names = [name + ".ko" for name in stage.MODULES.values()]
            for name in names:
                (root / name).touch()
            (root / "modules.dep").write_text("\n".join(name + ": " + ("u_serial.ko libcomposite.ko" if name == "usb_f_acm.ko" else "") for name in names))
            order = stage.closure("\n".join(config), root)
            self.assertEqual(set(order), set(names))
            self.assertLess(order.index("u_serial.ko"), order.index("usb_f_acm.ko"))
            (root / "u_serial.ko").unlink()
            with self.assertRaisesRegex(ValueError, "dependency"):
                stage.closure("\n".join(config), root)

    def test_builtin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "modules.dep").touch()
            config = [f"CONFIG_{name}=y" for name in stage.REQUIRED]
            config += ["CONFIG_USB_CONFIGFS=y"] + [symbol + "=y" for symbol in stage.MODULES]
            self.assertEqual(stage.closure("\n".join(config), root), [])


if __name__ == "__main__":
    unittest.main()
