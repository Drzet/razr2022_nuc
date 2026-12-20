"""Controlled Oneli local driver registration and passive readiness qualification.

The default is local driver registration and a down-state observation.
Explicit normal health checks are delegated to the scoped health module.
"""
import re
import subprocess
import time
from pathlib import Path

import kit
import timeline

DRIVERS = ("ath11k", "ath11k_pci")
MODULE_FILE = re.compile(r"([A-Za-z0-9_-]+)\.ko(?:\.(?:xz|zst|gz))?\Z")


def parse_dependency_plan(raw):
    """Reject unknown commands or installation overrides, do not execute text."""
    names = []
    for line in raw.decode("utf-8").splitlines():
        bits = line.split()
        if not bits:
            continue
        kit.need(bits[0] == "insmod" and len(bits) >= 2, "unexpected module dependency plan")
        match = MODULE_FILE.fullmatch(Path(bits[1]).name)
        kit.need(match is not None and Path(bits[1]).is_absolute(), "invalid module dependency path")
        names.append(match.group(1).replace("-", "_"))
    kit.need(names and names[-1] == "ath11k_pci" and "ath11k" in names, "incomplete driver dependency plan")
    kit.need(len(names) == len(set(names)), "duplicate dependency plan")
    return names


class LocalDriver:
    """Fixed module operations on the already-guarded Oneli maintenance backend."""
    def __init__(self, backend):
        self.backend = backend
        self.baseline = None
        self.attempted = False
        self.uncertain = False

    def inventory(self):
        names = set()
        for line in self.backend.path("/proc/modules").read_text().splitlines():
            fields = line.split()
            kit.need(len(fields) >= 6 and re.fullmatch(r"[A-Za-z0-9_]+", fields[0]),
                     "invalid module inventory")
            names.add(fields[0])
        return names

    def preflight(self):
        baseline = self.inventory()
        kit.need(not set(DRIVERS) & baseline and not self.backend.driver_present(), "driver already present")
        plan = parse_dependency_plan(self.backend.command(["modprobe", "--show-depends", "ath11k_pci"]))
        kit.need(set(plan) - set(DRIVERS) <= baseline,
                 "module prerequisites not already loaded")
        # QRTR/MHI transport was explicitly required by the documented baseline.
        # Built-in or absent support is not guessed; require live module evidence.
        kit.need(self.backend.path("/sys/module/qrtr_mhi").is_dir(), "QRTR MHI readiness unverified")
        self.baseline = baseline

    def load_once(self):
        kit.need(self.baseline is not None and not self.attempted, "single load precondition")
        kit.need(self.inventory() == self.baseline and not self.backend.driver_present(),
                 "module inventory changed before load")
        self.attempted = True
        try:
            self.backend.command(["modprobe", "--first-time", "ath11k_pci"], timeout=30)
        except (OSError, subprocess.SubprocessError, KeyboardInterrupt):
            # Module insertion can complete after an interrupted caller.
            self.uncertain = True
            raise

    def interface_bound(self):
        interface = self.backend.path("/sys/class/net") / self.backend.wifi
        device = interface / "device"
        if not device.is_symlink():
            return False
        try:
            pci = device.resolve(strict=True)
            return ((pci / "vendor").read_text().strip() == "0x17cb" and
                    (pci / "device").read_text().strip() == "0x1103" and
                    (pci / "driver").is_symlink() and
                    (pci / "driver").resolve(strict=True).name == "ath11k_pci")
        except (OSError, RuntimeError):
            return False

    def snapshot(self):
        return self.backend.observer.snapshot()

    def markers(self, since):
        return self.backend.observer.markers(since)

    def trace_evidence(self, since, origin, end):
        """Read bounded existing journal entries; no driver settings are changed."""
        try:
            pci = []
            for d in self.backend.path("/sys/bus/pci/devices").iterdir():
                if ((d / "vendor").read_text().strip() == "0x17cb" and
                        (d / "device").read_text().strip() == "0x1103"):
                    pci.append(d.name)
            if len(pci) != 1:
                return {"available": False}
            data = self.backend.command(["journalctl", "--dmesg", "--boot", "--since",
                                         "@" + str(int(since)), "--lines=512", "--no-pager",
                                         "--output=json"], timeout=5)
            return timeline.parse_journal(data, pci[0], origin, end)
        except (OSError, ValueError, TypeError, subprocess.SubprocessError):
            return {"available": False}

    def ordinary_evidence(self):
        """Read-only link and local activity predicates; no packets or discovery."""
        associated = None
        bluetooth_connected = None
        scan_cache_count = None
        try:
            raw = self.backend.command(["iw", "dev", self.backend.wifi, "link"], timeout=3)
            first = raw.decode("utf-8", "replace").splitlines()
            if first and first[0].startswith("Connected to "):
                associated = True
            elif first and first[0].strip() == "Not connected.":
                associated = False
        except (OSError, subprocess.SubprocessError):
            pass
        try:
            raw = self.backend.command(["bluetoothctl", "--timeout", "3", "devices", "Connected"], timeout=4)
            lines = raw.decode("utf-8", "replace").splitlines()
            if any(re.match(r"^Device (?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}(?: |$)", line)
                   for line in lines):
                bluetooth_connected = True
        except (OSError, subprocess.SubprocessError):
            pass
        try:
            # NL80211_CMD_GET_SCAN: existing cache only, never a scan trigger.
            raw = self.backend.command(["iw", "dev", self.backend.wifi, "scan", "dump"], timeout=3)
            scan_cache_count = sum(bool(re.match(r"^BSS (?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}(?:[ (]|$)", line))
                                   for line in raw.decode("utf-8", "replace").splitlines())
        except (OSError, subprocess.SubprocessError):
            pass
        counters = {}
        for field in ("rx_bytes", "tx_bytes"):
            try:
                value = int((self.backend.path("/sys/class/net") / self.backend.wifi /
                             "statistics" / field).read_text().strip())
                if value >= 0:
                    counters[field] = value
            except (OSError, ValueError):
                pass
        return {"associated": associated, "bluetooth_connected": bluetooth_connected,
                "scan_cache_count": scan_cache_count, "counters": counters}

    def cleanup(self):
        """Remove only the two originally absent local driver modules, no force."""
        if not self.attempted:
            return True
        if self.uncertain or self.baseline is None:
            return False
        current = self.inventory()
        if current - self.baseline - set(DRIVERS) or self.baseline - current:
            return False
        for name in reversed(DRIVERS):
            if name in self.inventory():
                self.backend.command(["rmmod", name], timeout=15)
                if name in self.inventory():
                    return False
        return self.inventory() == self.baseline and not self.backend.driver_present()


def observe_registration(driver, profile, ready_seconds=90, idle_seconds=60, *, owner_seconds=0, preflight_done=False,
                         monotonic=time.monotonic, sleep=time.sleep, epoch=time.time, notify=None, guard=None, timeline_origin=None, health_check=None):
    """One bounded normal registration, optionally followed by normal health checks."""
    kit.need(profile in kit.VERSIONS, "invalid profile")
    kit.need(type(ready_seconds) is int and 1 <= ready_seconds <= 120 and
             type(idle_seconds) is int and 1 <= idle_seconds <= 60 and
             type(owner_seconds) is int and (owner_seconds == 0 or 10 <= owner_seconds <= 120), "invalid observation bound")
    report = {"status": "registration not started", "driver_registration_observed": False,
              "network_isolation_effective": False, "idle_seconds_observed": 0,
              "expected_identity_marker_observed": False, "loaded_identity_proven": False,
              "owner_activity_initiated_by_tool": False, "carrier_observed": False,
              "phase_evidence": {"PCIe": "unknown", "MHI": "unknown", "QMI": "unknown",
                                 "firmware ready": "unknown", "idle": "unknown",
                                 "interface up": "skipped", "scan": "skipped",
                                 "association": "skipped", "traffic": "skipped", "coexistence": "skipped"}}
    since = epoch()
    start = monotonic()
    origin = start if timeline_origin is None else timeline_origin
    report["observation_times"] = {}
    idle_start = None
    diagnostics = {"available": False}
    last_diagnostics = None
    if not preflight_done:
        driver.preflight()
    if guard is not None:
        guard()
    driver.load_once()
    for _ in range(ready_seconds + idle_seconds + 2):
        if guard is not None:
            guard()
        sample = driver.snapshot()
        now = monotonic()
        if sample["wired"]["carrier"] is not True or sample["wired"]["admin"] != "up" or sample["networkmanager"]["wired"] not in ("connected", "connected (externally)"):
            report["status"] = "wired state changed"
            break
        if last_diagnostics is None or now - last_diagnostics >= 10:
            diagnostics = driver.markers(since)
            last_diagnostics = now
            if diagnostics.get("available"):
                ids = diagnostics.get("expected_identity_line_counts", {})
                other = "B" if profile == "A" else "A"
                report["expected_identity_marker_observed"] = (report["expected_identity_marker_observed"] or ids.get(profile, 0) > 0) and ids.get(other, 0) == 0
                marker_counts = diagnostics.get("marker_line_counts", {})
                if ids.get(other, 0) > 0:
                    report["status"] = "alternate identity marker; review required"
                    break
                if marker_counts.get("RDDM", 0) or marker_counts.get("firmware assertion", 0):
                    report["status"] = "diagnostic marker; review required"
                    break
        admin = sample["wifi"]["admin"]
        if admin == "up":
            report["status"] = "unexpected early activation"
            break
        bound = driver.interface_bound()
        if bound:
            report["driver_registration_observed"] = True
            report["phase_evidence"]["PCIe"] = "pass"
            if admin != "down" or sample["networkmanager"]["wifi"] != "unmanaged":
                report["status"] = "wireless isolation unverified"
                break
            report["network_isolation_effective"] = True
            if idle_start is None and report["expected_identity_marker_observed"]:
                idle_start = now
                report["observation_times"]["idle_start"] = now - origin
            if idle_start is None:
                if now - start >= ready_seconds:
                    report["status"] = "identity marker unverified"
                    break
            else:
                report["idle_seconds_observed"] = round(max(0, now - idle_start), 3)
            if idle_start is not None and now - idle_start >= idle_seconds:
                report["phase_evidence"]["idle"] = "pass"
                report["observation_times"]["idle_end"] = now - origin
                report["status"] = "down-state observation complete"
                break
        elif idle_start is not None:
            report["status"] = "registered interface disappeared"
            break
        elif now - start >= ready_seconds:
            report["status"] = "registration timeout"
            break
        sleep(1.0)
    if report["status"] == "registration not started":
        report["status"] = "sampling bound reached"
    diagnostics = driver.markers(since)
    report["diagnostics"] = diagnostics
    if diagnostics.get("available"):
        ids = diagnostics.get("expected_identity_line_counts", {})
        other = "B" if profile == "A" else "A"
        report["expected_identity_marker_observed"] = (report["expected_identity_marker_observed"] or ids.get(profile, 0) > 0) and ids.get(other, 0) == 0
        # A reported identity alone is not proof of all driver boot phases or
        # consumed AMSS/M3/board data. Marker presence isn't a confirmed fault.
        if ids.get(other, 0) > 0 and report["status"] == "down-state observation complete":
            report["status"] = "alternate identity marker; review required"
        elif report["status"] == "down-state observation complete" and (diagnostics.get("marker_line_counts", {}).get("RDDM", 0) or diagnostics.get("marker_line_counts", {}).get("firmware assertion", 0)):
            report["status"] = "diagnostic marker; review required"
        elif report["status"] == "down-state observation complete" and not report["expected_identity_marker_observed"]:
            report["status"] = "identity marker unverified"
    if health_check is not None and report["status"] == "down-state observation complete":
        health_check.run(driver, profile, since, report, monotonic=monotonic, sleep=sleep,
                         origin=origin, guard=guard)
    elif owner_seconds and report["status"] == "down-state observation complete":
        if notify is not None:
            notify("Passive ordinary-use observation window open (" + str(owner_seconds) + " seconds). The toolkit does not initiate radio activity.")
        observe_owner_use(driver, profile, since, owner_seconds, report,
                          monotonic=monotonic, sleep=sleep, guard=guard, origin=origin)
    report["trace_evidence"] = driver.trace_evidence(since, origin, monotonic())
    return report

def observe_owner_use(driver, profile, since, duration, report, *, monotonic, sleep, guard=None, origin=None):
    """Observe independently initiated ordinary activity; never initiate it."""
    start = monotonic()
    origin = start if origin is None else origin
    report.setdefault("observation_times", {})
    up_since = None
    evidence_start = None
    report["status"] = "ordinary use not observed"
    for _ in range(duration + 1):
        if guard is not None:
            guard()
        sample = driver.snapshot()
        now = monotonic()
        if sample["wired"]["carrier"] is not True or sample["wired"]["admin"] != "up" or sample["networkmanager"]["wired"] not in ("connected", "connected (externally)"):
            report["status"] = "wired state changed"
            break
        if not driver.interface_bound() or sample["networkmanager"]["wifi"] != "unmanaged":
            report["status"] = "wireless state changed"
            break
        diagnostics = driver.markers(since)
        report["diagnostics"] = diagnostics
        if diagnostics.get("available"):
            counts = diagnostics.get("marker_line_counts", {})
            ids = diagnostics.get("expected_identity_line_counts", {})
            if ids.get("B" if profile == "A" else "A", 0):
                report["status"] = "alternate identity marker; review required"
                break
            if counts.get("RDDM", 0) or counts.get("firmware assertion", 0):
                report["status"] = "diagnostic marker; review required"
                report["phase_evidence"]["interface up"] = "unknown"
                break
        admin = sample["wifi"]["admin"]
        if admin == "up":
            if up_since is None:
                up_since = now
                report["observation_times"]["up_start"] = now - origin
                evidence_start = driver.ordinary_evidence()
            if sample["wifi"]["carrier"] is True:
                report["carrier_observed"] = True
            if now - up_since >= 10:
                report["phase_evidence"]["interface up"] = "pass"
                report["observation_times"]["up_end"] = now - origin
                evidence_end = driver.ordinary_evidence()
                start_counts = (evidence_start or {}).get("counters", {})
                end_counts = evidence_end.get("counters", {})
                changed = (all(k in start_counts and k in end_counts for k in ("rx_bytes", "tx_bytes")) and
                           all(end_counts[k] > start_counts[k] for k in ("rx_bytes", "tx_bytes")))
                report["ordinary_evidence"] = {
                    "association_observed": evidence_end["associated"],
                    "scan_cache_entries": evidence_end.get("scan_cache_count"),
                    "fresh_scan_proven": False,
                    "bidirectional_counter_increase": bool(changed),
                    "bluetooth_connection_observed": evidence_end["bluetooth_connected"],
                    "simultaneous_wifi_bt_observed": evidence_end["associated"] is True and evidence_end["bluetooth_connected"] is True,
                    "connectivity_proven": False,
                    "bluetooth_coexistence_proven": False,
                }
                # Existing association is an observation only; no new network
                # was selected or joined and no traffic was generated.
                report["phase_evidence"]["association"] = ("pass" if evidence_end["associated"] is True else "unknown")
                report["phase_evidence"]["traffic"] = "unknown"
                report["phase_evidence"]["coexistence"] = "unknown"
                report["status"] = "ordinary-use observation complete"
                break
        elif admin == "down" and up_since is not None:
            report["phase_evidence"]["interface up"] = "unknown"
            report["status"] = "ordinary-use state did not remain up"
            break
        elif admin == "unknown":
            report["status"] = "wireless state unverified"
            break
        if now - start >= duration:
            break
        sleep(1.0)
    report["observation_times"]["owner_end"] = monotonic() - origin
    return report
