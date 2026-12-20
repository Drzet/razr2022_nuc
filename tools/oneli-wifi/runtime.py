#!/usr/bin/env python3
"""Owner-run passive runtime observation; deliberately no radio or firmware control.

Validate a supplied profile and predict candidate lookup; sample interface status,
NetworkManager's read-only status and recent kernel diagnostic markers. It does
not change configuration, bring interfaces up, scan, associate, or reproduce a
fault. No raw identifiers or log lines appear in its report.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import sys
import time

import kit
import qualification
import summarize

IFNAME = re.compile(r"[A-Za-z0-9_.-]{1,15}\Z")
NM_STATES = {"connected", "connected (externally)", "disconnected", "connecting",
             "unavailable", "unmanaged", "deactivating"}


def valid_ifname(name):
    return isinstance(name, str) and IFNAME.fullmatch(name) and name not in {".", ".."}


class LocalObservation:
    """Only reads; command argument lists are fixed to supported status queries."""
    def __init__(self, wifi, wired, root=Path("/"), run=subprocess.run):
        kit.need(valid_ifname(wifi) and valid_ifname(wired) and wifi != wired,
                 "invalid interface selection")
        self.wifi, self.wired = wifi, wired
        self.root, self.run = root, run

    def scalar(self, iface, field):
        try:
            return (self.root / "sys/class/net" / iface / field).read_text().strip()
        except OSError:
            return None

    def status(self, iface):
        flag = self.scalar(iface, "flags")
        try:
            admin = "up" if int(flag, 16) & 1 else "down"
        except (TypeError, ValueError):
            admin = "unknown"
        carrier = self.scalar(iface, "carrier")
        return {"admin": admin, "carrier": carrier == "1" if carrier in ("0", "1") else None}

    def command(self, args, timeout):
        try:
            result = self.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              check=True, timeout=timeout,
                              env={**os.environ, "LC_ALL": "C"})
            return result.stdout if isinstance(result.stdout, bytes) else None
        except (OSError, subprocess.SubprocessError):
            return None

    def manager_states(self):
        raw = self.command(["nmcli", "--terse", "--fields", "DEVICE,TYPE,STATE",
                            "device", "status"], 3)
        result = {"wifi": "unknown", "wired": "unknown"}
        if raw is None:
            return result
        for line in raw.decode("utf-8", "replace").splitlines():
            parts = line.split(":")
            if len(parts) != 3:
                continue
            name, kind, status = parts
            if status not in NM_STATES:
                continue
            if name == self.wifi and kind == "wifi":
                result["wifi"] = status
            if name == self.wired and kind == "ethernet":
                result["wired"] = status
        return result

    def snapshot(self):
        return {"wifi": self.status(self.wifi), "wired": self.status(self.wired),
                "networkmanager": self.manager_states()}

    def markers(self, since_epoch):
        # Bound line count and command time. This cannot establish that a marker
        # is a new firmware failure: historical/negative context may be present.
        raw = self.command(["journalctl", "--dmesg", "--boot", "--since",
                            "@" + str(int(since_epoch)), "--lines=256",
                            "--no-pager", "--output=cat"], 5)
        if raw is None or len(raw) > summarize.LIMIT:
            return {"available": False}
        result = summarize.summarize(raw)
        return {"available": True, **result}

    def close(self):
        # subprocess.run has already waited and closed pipes. No driver or
        # network state was owned or modified; there is nothing to restore.
        pass


def inspect(root, release, selector, profile, manifest):
    path = root / "sys/module/firmware_class/parameters/path"
    try:
        custom = path.read_text().strip() if path.is_file() else ""
    except OSError:
        return {"prediction_clear": False, "blockers": ["custom path unreadable"],
                "loaded_identity_proven": False}
    prediction = qualification.predict(root, release, custom, selector, profile, manifest)
    # Do not emit hash inventories or filesystem locators in the observation report.
    return {"prediction_clear": prediction["prediction_clear"],
            "blockers": prediction["blockers"], "loaded_identity_proven": False}


def observe(backend, prediction, seconds, *, monotonic=time.monotonic,
            sleep=time.sleep, epoch=time.time):
    """Run a bounded, passive sampling session. No mutation methods are used."""
    kit.need(type(seconds) is int and 1 <= seconds <= 120, "duration outside bounds")
    result = {"prediction": prediction, "samples": [], "status": "not started",
              "diagnostics": {"available": False}, "state_modified_by_observer": False,
              "hardware_restoration_verified": False,
              "observer_resources_released": False}
    start = monotonic()
    since = epoch()
    baseline = None
    try:
        if not prediction.get("prediction_clear"):
            result["status"] = "selection ambiguous"
            return result
        for _ in range(seconds + 1):
            # Number of iterations is bounded as well as wall time, even under a fake clock.
            sample = backend.snapshot()
            elapsed = max(0, monotonic() - start)
            result["samples"].append({"elapsed": round(elapsed, 3), **sample})
            if baseline is None:
                baseline = sample
                if sample["wired"]["carrier"] is not True or sample["wired"]["admin"] != "up":
                    result["status"] = "wired link unverified"
                    break
                if sample["wifi"]["admin"] != "down":
                    result["status"] = "initial wireless state not down"
                    break
                if sample["networkmanager"]["wifi"] != "unmanaged":
                    result["status"] = "wireless manager isolation unverified"
                    break
            if (sample["wired"]["carrier"] is not True or sample["wired"]["admin"] != baseline["wired"]["admin"] or
                    sample["networkmanager"]["wired"] != baseline["networkmanager"]["wired"]):
                result["status"] = "wired link changed"
                break
            if sample["networkmanager"]["wifi"] != baseline["networkmanager"]["wifi"]:
                result["status"] = "wireless manager state changed"
                break
            if sample["wifi"]["admin"] != baseline["wifi"]["admin"]:
                result["status"] = "wireless administrative state changed"
                break
            if elapsed >= seconds:
                result["status"] = "observation complete"
                break
            sleep(min(1, max(0, seconds - elapsed)))
        if result["status"] == "not started":
            result["status"] = "sampling bound reached"
        result["diagnostics"] = backend.markers(since)
    except KeyboardInterrupt:
        result["status"] = "interrupted"
    except (OSError, ValueError, subprocess.SubprocessError):
        result["status"] = "observation unavailable"
    finally:
        try:
            backend.close()
            result["observer_resources_released"] = True
        except (OSError, RuntimeError):
            result["observer_resources_released"] = False
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("profile", choices=kit.VERSIONS)
    p.add_argument("--selector", choices=qualification.SELECTORS, required=True)
    p.add_argument("--wireless", required=True)
    p.add_argument("--wired", required=True)
    p.add_argument("--seconds", type=int, default=60)
    a = p.parse_args()
    def interrupted(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    try:
        m = kit.validate(a.inputs, json.loads(a.manifest.read_text()))
        prediction = inspect(Path("/"), platform.release(), a.selector, a.profile, m)
        backend = LocalObservation(a.wireless, a.wired)
        out = observe(backend, prediction, a.seconds)
        out["profile"] = a.profile
        out["public_source"] = m.get("public_source", "checkout")
        print(json.dumps(out, indent=2, sort_keys=True))
        return 0 if out["status"] == "observation complete" and out["observer_resources_released"] else 2
    except KeyboardInterrupt:
        print("Interrupted before observation", file=sys.stderr)
        return 130
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError):
        print("FAILED: invalid or unavailable observation inputs", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
