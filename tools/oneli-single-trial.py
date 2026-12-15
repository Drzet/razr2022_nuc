#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Owner-only, one RAM boot; local journal and monotonic evidence.

No reboot, flash, slot change, ADB action or retry. USB return is a candidate,
not stock Android verification. All logs are local, potentially sensitive.
The release gate is deliberately closed pending the reviewed ramoops producer.
"""
import argparse
from dataclasses import dataclass
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess as sp
import sys
import time

RUN_RELEASE = None
OLD_IMAGE = "0a8779401d1dd2e0b52e9cfc51b0ec6653f90fc11f8a8faa6bf1c713d82e317f"
RACE = object()
POLL = 0.2
TAIL = 1.0

class Hold(Exception):
    pass

def need(ok, reason):
    if not ok:
        raise Hold(reason)

@dataclass(frozen=True)
class Generation:
    ident: str
    bus: int
    address: int
    inode: int

def load_observer():
    path = Path(__file__).with_name("oneli-indicator-private-observer.py")
    spec = importlib.util.spec_from_file_location("oneli_single_observer", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod

def load_policy(path):
    observer = load_observer()
    try:
        p = observer.load_preflight(path)
    except (observer.Stop, OSError, ValueError):
        raise Hold("observer_preflight_invalid") from None
    need(RUN_RELEASE is not None and p["release"] == RUN_RELEASE,
         "ramoops_release_not_qualified")
    need(p["image_sha256"] != OLD_IMAGE, "prior_image_prohibited")
    return p

def verify_fastboot_output(devices, serial, product, responses):
    rows = [x.split() for x in devices.splitlines() if x.strip()]
    need(rows == [[serial, "fastboot"]], "exact_one_fastboot_device")
    for key, expected in (("product", product), ("current-slot", "a"),
                          ("is-userspace", "no")):
        raw = responses[key]
        # Standard AOSP getvar output, either plain or bootloader-prefixed.
        values = re.findall(r"^(?:\(bootloader\)\s*)?" + re.escape(key)
                            + r":\s*(\S+)\s*$", raw, re.M)
        need(values == [expected], "fastboot_" + key)

def stage_image(src, dst, expected):
    # Snapshot the verified image into the fresh owner-only run directory.
    # Fastboot receives these exact bytes, not a re-opened source path.
    fd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f, dst.open("xb") as out:
        st = os.fstat(f.fileno())
        need(stat.S_ISREG(st.st_mode) and 0 < st.st_size <= 100663296,
             "image_regular_size")
        h = hashlib.sha256()
        total = 0
        while chunk := f.read(1024 * 1024):
            total += len(chunk)
            need(total <= st.st_size, "image_changed")
            h.update(chunk)
            out.write(chunk)
        need(total == st.st_size and h.hexdigest() == expected,
             "image_hash_mismatch")
    dst.chmod(0o400)

def journal_anchor(path, cursor, boot_id):
    """Require the original cursor to survive; detect rotation/reboot gaps."""
    try:
        with path.open("rb") as f:
            first = json.loads(f.readline())
            if first.get("__CURSOR") != cursor or first.get("_BOOT_ID") != boot_id:
                return False
            return all(json.loads(line).get("_BOOT_ID") == boot_id for line in f)
    except (OSError, ValueError, AttributeError):
        return False

def classify(sample, baseline, p):
    if sample is RACE:
        return "inventory_race"
    if sample is None:
        return "absent"
    if sample == baseline:
        return "initial_fastboot"
    if sample.ident == p["stock_id"]:
        return "stock_usb_candidate"
    if sample.ident == p["fastboot_id"]:
        return "fastboot_return_candidate"
    return "other_usb"

def run_trial(ops, p, baseline, image):
    """Core with injected clock/USB snapshot/process; no real tests call Linux."""
    start = ops.clock()
    proc = None
    transfer = "not_started"
    result = "timeout"
    previous = None
    previous_sample = RACE
    last_candidate = None
    first_candidate = None
    departed = False
    count = races = 0
    try:
        # Recheck only the selected generation immediately before dispatch.
        # A race here is a failed preflight, not permission to launch.
        need(ops.sample() == baseline, "prelaunch_generation_changed")
        ops.event("dispatch_attempt")
        proc = ops.launch(image)
        ops.event("dispatch_started")
        transfer = "running"
        deadline = start + p["transfer_seconds"] + p["observe_seconds"]
        while ops.clock() < deadline:
            now = ops.clock()
            if transfer == "running":
                rc = proc.poll()
                if rc is not None:
                    transfer = "success" if rc == 0 else "failed"
                    ops.event("fastboot_exit", rc=rc)
                elif now >= start + p["transfer_seconds"]:
                    ops.stop(proc)
                    transfer = "host_timeout"
                    ops.event("fastboot_host_timeout")
            current = ops.sample()
            kind = classify(current, baseline, p)
            if kind == "inventory_race":
                races += 1
                # Race breaks confirmation, never capture.
                last_candidate = None
                count = 0
            else:
                if kind != "initial_fastboot" and not departed:
                    departed = True
                    ops.event("departure_or_generation_change_candidate")
                if kind != previous or current != previous_sample:
                    ops.event("port_state", state=kind)
                    previous = kind
                previous_sample = current
                if departed and kind in ("stock_usb_candidate",
                                          "fastboot_return_candidate"):
                    if current == last_candidate:
                        count += 1
                    else:
                        last_candidate, count = current, 1
                    if count >= 2 and first_candidate is None:
                        first_candidate = kind
                        ops.event("return_candidate", state=kind)
                else:
                    last_candidate, count = None, 0
            # Secondary exit never gates the capture or dispatch.
            ops.secondary_status()
            if first_candidate and transfer != "running":
                result = first_candidate
                break
            ops.sleep(POLL)
    except KeyboardInterrupt:
        result = "operator_abort"
    except Hold as e:
        result = str(e)
    except (OSError, ValueError, sp.SubprocessError):
        result = "host_capture_error"
    finally:
        if proc is not None and transfer == "running":
            try:
                ops.stop(proc)
                transfer = "host_stopped"
            except (OSError, sp.SubprocessError):
                transfer = "host_stop_failed"
        ops.event("capture_end", reason=result, transfer=transfer,
                  inventory_races=races)
    return dict(outcome=result, transfer=transfer, inventory_races=races,
                stock_verified=False, native_boot_verified=False,
                departure_candidate=departed, automatic_retry=False)

class Live:
    def __init__(self, p, args, out):
        self.p, self.args, self.out = p, args, out
        self.t0 = time.monotonic_ns()
        self.secondary = None
        self.secondary_rc = None
        self.secondary_files = []
        self.cursor = None
        self.fastboot_files = []
        self.fastboot = shutil.which("fastboot")
        self.journalctl = shutil.which("journalctl")
        need(self.fastboot and self.journalctl, "host_tools_missing")
        self.root = Path(p["root_hub"])
        self.port = Path("/sys/bus/usb/devices") / (
            self.root.name.removeprefix("usb") + "-" + p["port_chain"])
        self.events = (out / "events.jsonl").open("x", buffering=1)

    def clock(self):
        return time.monotonic()

    def sleep(self, seconds):
        time.sleep(seconds)

    def event(self, label, **fields):
        t = time.monotonic_ns()
        self.events.write(json.dumps(dict(event=label, monotonic_ns=t,
            elapsed_ms=(t-self.t0)//1000000, **fields), sort_keys=True)+"\n")

    def sample(self):
        # Read just the reviewed port, not a globally consistent inventory.
        # A transient missing attribute is not a USB departure.
        try:
            target = self.port.resolve(strict=True)
            if not target.is_relative_to(self.root):
                return RACE
            st = target.stat()
        except FileNotFoundError:
            return None
        except OSError:
            return RACE
        try:
            def attr(name):
                return (target/name).read_text(encoding="ascii").strip()
            ident = attr("idVendor")+":"+attr("idProduct")
            bus, address = int(attr("busnum")), int(attr("devnum"))
            st2 = self.port.stat()
            if (self.port.resolve(strict=True) != target or
                    (st.st_dev, st.st_ino) != (st2.st_dev, st2.st_ino) or
                    attr("devpath") != self.p["port_chain"]):
                return RACE
            if (not re.fullmatch("[0-9a-f]{4}:[0-9a-f]{4}", ident) or
                    not 1 <= bus <= 999 or not 1 <= address <= 127):
                return RACE
            return Generation(ident, bus, address, st.st_ino)
        except (OSError, ValueError):
            return RACE

    def journal_start(self):
        # A cursor before Fastboot preflight eliminates follow-start races.
        # Replay after the cursor includes already-recorded short events.
        cmd = [self.journalctl, "-k", "-b", "-n", "1", "-o", "json", "--no-pager"]
        raw = sp.check_output(cmd, timeout=10)
        rows = raw.splitlines()
        need(len(rows) == 1, "journal_baseline_missing")
        row = json.loads(rows[0])
        cursor = row.get("__CURSOR")
        need(isinstance(cursor, str) and 0 < len(cursor) < 4096,
             "journal_cursor_missing")
        self.cursor = cursor
        self.boot_id = row.get("_BOOT_ID")
        need(isinstance(self.boot_id, str) and bool(self.boot_id), "journal_boot_id_missing")
        (self.out/"journal-baseline.json").write_bytes(raw)
        self.event("journal_cursor_saved")

    def journal_finish(self):
        if self.cursor is None:
            return False
        # Host journal is the primary event record; never infer missing
        # events from sysfs polling. Do not clear it or restart services.
        try:
            with (self.out/"kernel-journal.jsonl").open("xb") as out, \
                 (self.out/"journal.stderr").open("xb") as err:
                rc = sp.run([self.journalctl, "-k", "-b", "--no-pager", "-o", "json",
                         "--cursor="+self.cursor], stdout=out, stderr=err,
                         timeout=15, check=False).returncode
            valid = rc == 0 and journal_anchor(self.out/"kernel-journal.jsonl",
                                                  self.cursor, self.boot_id)
            self.event("journal_saved", rc=rc, anchor_verified=valid)
            return valid
        except (OSError, sp.SubprocessError):
            self.event("journal_capture_failed")
            return False

    def command(self, args, label):
        q = sp.run([self.fastboot, *args], capture_output=True,
                   timeout=10, check=False)
        (self.out/(label+".stdout")).write_bytes(q.stdout)
        (self.out/(label+".stderr")).write_bytes(q.stderr)
        need(q.returncode == 0, "fastboot_preflight_failed")
        return (q.stdout+q.stderr).decode("utf-8", errors="replace")

    def verify(self):
        baseline = self.sample()
        need(isinstance(baseline, Generation) and
             baseline.ident == self.p["fastboot_id"], "fastboot_port")
        # Confirm CLI target is the same device as the reviewed USB port.
        serial = (self.port/"serial").read_text(encoding="ascii").strip()
        need(serial == self.args.serial, "fastboot_serial_port")
        devices = self.command(["devices"], "devices")
        responses = {key:self.command(["-s",serial,"getvar",key],key)
                     for key in ("product","current-slot","is-userspace")}
        verify_fastboot_output(devices, serial, self.args.product, responses)
        need(self.sample() == baseline, "fastboot_generation_changed")
        self.event("fastboot_preflight_pass")
        return baseline

    def secondary_start(self):
        if not self.args.secondary:
            self.event("secondary_not_requested")
            return
        # Internal readiness is a bounded best-effort handshake, never a
        # second operator prompt or dispatch authority. Default is passive.
        try:
            for name in ("secondary.stdout","secondary.stderr"):
                self.secondary_files.append((self.out/name).open("xb"))
            self.secondary = sp.Popen([sys.executable, str(Path(__file__).resolve()),
                "--secondary-child", str(self.args.preflight)],
                stdout=self.secondary_files[0], stderr=self.secondary_files[1],
                stdin=sp.DEVNULL)
            limit = self.clock()+3
            while self.clock()<limit:
                for line in (self.out/"secondary.stdout").read_bytes().splitlines():
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if row.get("ready") is True:
                        self.event("secondary_ready")
                        return
                if self.secondary.poll() is not None:
                    break
                self.sleep(0.05)
            self.stop(self.secondary)
            self.event("secondary_unavailable")
        except (OSError, ValueError, sp.SubprocessError):
            self.event("secondary_unavailable")
            if self.secondary is not None:
                try:
                    self.stop(self.secondary)
                except (OSError, sp.SubprocessError):
                    self.event("secondary_cleanup_failed")

    def secondary_status(self):
        if self.secondary is not None and self.secondary_rc is None:
            rc = self.secondary.poll()
            if rc is not None:
                self.secondary_rc = rc
                self.event("secondary_exit", rc=rc)

    def launch(self, image):
        # One fixed command; never shell, never caller-supplied extra args.
        for name in ("fastboot.stdout","fastboot.stderr"):
            self.fastboot_files.append((self.out/name).open("xb"))
        print("WATCH HANDSET NOW: dispatching the single reviewed RAM boot.",
              flush=True)
        return sp.Popen([self.fastboot, "-s", self.args.serial, "boot", str(image)],
            stdout=self.fastboot_files[0], stderr=self.fastboot_files[1],
            stdin=sp.DEVNULL)

    @staticmethod
    def stop(proc):
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except sp.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)

    def close(self):
        if self.secondary is not None:
            try:
                self.stop(self.secondary)
                self.secondary_status()
            except (OSError, sp.SubprocessError):
                self.event("secondary_cleanup_failed")
        for f in self.secondary_files+self.fastboot_files:
            f.close()
        self.events.close()

def secondary_child(path):
    # Internal child is only started by the owner's explicit --secondary.
    # Reuse strict observer unchanged, no second READY prompt.
    o = load_observer()
    try:
        p = load_policy(path)
        result = o.observe(p)
    except (o.Stop, Hold, OSError, ValueError):
        print(json.dumps({"secondary":"inconclusive"}), flush=True)
        return 1
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result.get("native_positive") else 1

def main():
    os.umask(0o077)
    if len(sys.argv)==3 and sys.argv[1]=="--secondary-child":
        return secondary_child(Path(sys.argv[2]))
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--preflight",type=Path,required=True)
    a.add_argument("--image",type=Path,required=True)
    a.add_argument("--out",type=Path,required=True)
    a.add_argument("--serial",required=True)
    a.add_argument("--product",required=True,help="independently verified Fastboot product")
    a.add_argument("--secondary",action="store_true")
    a.add_argument("--execute-once",action="store_true",required=True)
    args=a.parse_args()
    ops=None
    result={"outcome":"preflight_failed","stock_verified":False,
            "native_boot_verified":False,"automatic_retry":False}
    try:
        need(re.fullmatch("[A-Za-z0-9_.:-]{1,128}",args.serial) and
             re.fullmatch("[A-Za-z0-9_.-]{1,128}",args.product),"cli_identity")
        p=load_policy(args.preflight)
        args.out.mkdir(mode=0o700)
        image=args.out/"verified-image.tmp"
        ops=Live(p,args,args.out)
        ops.journal_start()
        stage_image(args.image,image,p["image_sha256"])
        baseline=ops.verify()
        ops.secondary_start()
        result=run_trial(ops,p,baseline,image)
    except KeyboardInterrupt:
        result["outcome"]="operator_abort"
    except (Hold,OSError,ValueError,sp.SubprocessError) as e:
        result["outcome"]=str(e) if isinstance(e,Hold) else "host_preflight_error"
    finally:
        if ops is not None:
            try:
                ops.sleep(TAIL)
                result["journal_saved"]=ops.journal_finish()
            finally:
                try:
                    ops.close()
                finally:
                    (args.out/"verified-image.tmp").unlink(missing_ok=True)
            (args.out/"summary.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True),flush=True)
    return 0 if (result["outcome"]=="stock_usb_candidate" and
                 result.get("transfer")=="success" and result.get("journal_saved")) else 1

if __name__=="__main__":
    raise SystemExit(main())
