"""Passive ordered evidence from the assigned driver's pinned log messages.

No system operations or radio triggers. Journal input is filtered locally by the
nominated PCI function and observation interval; raw logs/identifiers are never
returned. Missing debug messages are not inferred from mere marker counts.
"""
import json
import re
import kit

# Pinned mhi.c ath11k_mhi_op_status_cb and qmi.c target-capability/FW_READY
# handlers, Drzet/linux 6ae444199945. Match complete driver messages only.
MISSION = "notify status reason MHI_CB_EE_MISSION_MODE"
READY = "firmware ready"
RDDM = "firmware crashed: MHI_CB_EE_RDDM"
VERSION = re.compile(r"fw_version 0x[0-9a-fA-F]+ fw_build_timestamp .+ fw_build_id (\S+)\Z")
BDF = re.compile(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7]\Z")
LIMIT = 32 * 1024 * 1024


def parse_journal(raw, bdf, origin, end):
    """Return only scoped positive milestone times and recognized identities."""
    kit.need(isinstance(raw, bytes) and len(raw) <= LIMIT and BDF.fullmatch(bdf),
             "invalid scoped journal input")
    prefix = "ath11k_pci " + bdf + ": "
    result = {"available": True, "MHI": None, "QMI": None, "firmware ready": None,
              "identity": "unknown", "identity_ambiguous": False, "RDDM": []}
    rows = []
    for line in raw.splitlines():
        try:
            item = json.loads(line)
            message = item["MESSAGE"]
            stamp = int(item["__MONOTONIC_TIMESTAMP"]) / 1_000_000
            if not isinstance(message, str) or not message.startswith(prefix) or not origin <= stamp <= end:
                continue
            rows.append((stamp - origin, message[len(prefix):].strip()))
        except (ValueError, TypeError, KeyError, UnicodeError):
            continue
    rows.sort(key=lambda x: x[0])
    identities = set()
    for elapsed, message in rows:
        if message == MISSION:
            if result["MHI"] is None:
                result["MHI"] = elapsed
        elif message == READY:
            if result["firmware ready"] is None:
                result["firmware ready"] = elapsed
        elif message == RDDM:
            result["RDDM"].append(elapsed)
        else:
            match = VERSION.fullmatch(message)
            if match:
                identity = match.group(1)
                identities.add(identity if identity in kit.VERSIONS.values() else "unknown")
                if result["QMI"] is None:
                    result["QMI"] = elapsed
    if len(identities) == 1:
        result["identity"] = next(iter(identities))
    elif len(identities) > 1:
        result["identity_ambiguous"] = True
    return result


def build(profile, registration, cleanup_ok, cleanup_elapsed, preflight_ok):
    """Build the comparator's ordered event format without promoting unknowns."""
    report = registration or {}
    trace = report.get("trace_evidence") or {}
    times = report.get("observation_times") or {}
    events = []
    prior = 0.0
    def add(phase, status, elapsed=None, reason=None, identity=None):
        nonlocal prior
        t = prior if elapsed is None else max(prior, elapsed)
        e = {"phase": phase, "status": status, "elapsed": t}
        if reason:
            e["reason"] = reason
        if identity is not None:
            e["identity"] = identity
        events.append(e)
        prior = t

    add("preflight", "pass" if preflight_ok else "unknown", 0.0)
    pcie = preflight_ok and report.get("driver_registration_observed") is True
    add("PCIe", "pass" if pcie else "unknown")
    mhi = trace.get("MHI")
    qmi = trace.get("QMI")
    ready = trace.get("firmware ready")
    identity = trace.get("identity", "unknown")
    if identity not in (*kit.VERSIONS.values(), "unknown"):
        identity = "unknown"
    if trace.get("identity_ambiguous"):
        identity = "unknown"
    mhi_ok = pcie and isinstance(mhi, (int, float)) and mhi >= 0
    qmi_ok = mhi_ok and isinstance(qmi, (int, float)) and qmi >= mhi and identity != "unknown"
    ready_ok = qmi_ok and isinstance(ready, (int, float)) and ready >= qmi and identity == kit.VERSIONS[profile]
    add("MHI", "pass" if mhi_ok else "unknown", mhi if mhi_ok else None)
    add("QMI", "pass" if qmi_ok else "unknown", qmi if qmi_ok else None)
    if qmi_ok and identity != kit.VERSIONS[profile]:
        add("firmware ready", "failure", qmi, "identity mismatch", identity)
    else:
        add("firmware ready", "pass" if ready_ok else "unknown",
            ready if ready_ok else None, identity=identity)
        start, end = times.get("idle_start"), times.get("idle_end")
        idle_ok = (ready_ok and isinstance(start, (int,float)) and isinstance(end, (int,float)) and
                   start >= ready and end - start >= 60 and report.get("phase_evidence",{}).get("idle") == "pass")
        if report.get("status") == "unexpected early activation":
            add("idle", "failure", reason="early activation")
        else:
            add("idle", "pass" if idle_ok else "unknown", end if idle_ok else None)
            up, up_end = times.get("up_start"), times.get("up_end")
            activation_observed = idle_ok and isinstance(up, (int,float)) and up >= end
            owner_end = times.get("owner_end")
            rddm = (next((t for t in trace.get("RDDM", []) if up <= t <= owner_end and
                          (up_end is None or t <= up_end)), None)
                    if activation_observed and isinstance(owner_end, (int,float)) else None)
            if rddm is not None:
                add("interface up", "failure", rddm, "RDDM")
            else:
                stable = (activation_observed and isinstance(up_end, (int,float)) and up_end-up >= 10 and
                          report.get("phase_evidence",{}).get("interface up") == "pass")
                health = report.get("health_checks")
                attempted = (health or {}).get("interface up", {})
                # Generic failed normal activation is distinct from a scoped RDDM.
                if activation_observed and attempted.get("status") == "failure":
                    add("interface up", "failure", attempted.get("elapsed"),
                        attempted.get("reason"))
                else:
                    add("interface up", "pass" if stable else "unknown" if up is not None else "skipped",
                        up_end if stable else None)
                    if health is not None:
                        for name in ("scan", "association", "traffic", "coexistence"):
                            event = health.get(name, {})
                            status = event.get("status", "skipped")
                            if not stable and status in ("pass", "failure"):
                                status = "unknown"
                            add(name, status, event.get("elapsed"),
                                event.get("reason") if status == "failure" else None)
                            if status == "failure":
                                break
                    else:
                        add("scan", "skipped")
                        add("association", "pass" if stable and report.get("ordinary_evidence",{}).get("association_observed") is True else "unknown")
                        add("traffic", "unknown")
                        add("coexistence", "unknown")
    add("cleanup", "pass" if cleanup_ok else "failure", cleanup_elapsed,
        None if cleanup_ok else "restoration failed")
    # Verify exported evidence follows the exact consumer's validation contract.
    kit.evaluate(profile, events)
    return events
