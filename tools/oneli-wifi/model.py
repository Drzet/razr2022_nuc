#!/usr/bin/env python3
"""Synthetic transaction/evidence fixtures. Not a runtime Wi-Fi or firmware controller.

Only an in-memory mock and fake time are used; no adapter to shell, sysfs, devices,
NetworkManager, Bluetooth, or network services is present.
"""
import argparse
import copy
import json

import kit

SCENARIOS = ("success", "missing", "fallback", "early activation", "SBL stall",
             "RDDM", "timeout", "interruption", "restoration failure")


def scenario(profile, outcome, optional=False):
    kit.need(profile in kit.VERSIONS and outcome in SCENARIOS, "invalid fixture")
    before = {"profile": None, "wireless_managed": True, "wireless_active": False,
              "wired_online": True}
    state = copy.deepcopy(before)
    events = []
    now = 0
    actions = []
    stopped = False
    def event(phase, status, delay=0, reason=None, identity=None):
        nonlocal now
        now += delay
        item = {"phase": phase, "status": status, "elapsed": now}
        if reason is not None:
            item["reason"] = reason
        if identity is not None:
            item["identity"] = identity
        events.append(item)
    def fail(phase, reason, delay=0):
        event(phase, "failure", delay, reason)
        raise RuntimeError("mock stop")
    try:
        if outcome == "missing":
            fail("preflight", "missing firmware")
        if outcome == "fallback":
            fail("preflight", "selection ambiguous")
        state["wireless_managed"] = False
        state["profile"] = profile
        actions.append("mock isolation")
        event("preflight", "pass")
        event("PCIe", "pass", 1)
        if outcome == "SBL stall":
            fail("MHI", "SBL stall", 40)
        if outcome == "timeout":
            fail("MHI", "timeout", 40)
        event("MHI", "pass", 1)
        event("QMI", "pass", 1)
        event("firmware ready", "pass", 1, identity=kit.VERSIONS[profile])
        if outcome == "early activation":
            state["wireless_active"] = True
            fail("idle", "early activation", 1)
        if outcome == "interruption":
            raise KeyboardInterrupt
        event("idle", "pass", 60)
        state["wireless_active"] = True
        actions.append("mock normal activation")
        if outcome == "RDDM":
            fail("interface up", "RDDM", 0.7)
        event("interface up", "pass", 10)
        for phase in ("scan", "association", "traffic", "coexistence"):
            event(phase, "pass" if optional else "skipped", 1 if optional else 0)
            if optional:
                actions.append("mock " + phase)
    except RuntimeError:
        stopped = True
    except KeyboardInterrupt:
        stopped = True
        event("idle", "failure", reason="operator stopped")
    finally:
        if outcome == "restoration failure":
            event("cleanup", "failure", 1, "restoration failed")
        else:
            state.update(before)
            actions.append("mock restoration")
            event("cleanup", "pass", 1)
    return {"synthetic": True, "events": events, "stopped": stopped,
            "actions": actions, "restored": state == before,
            "wired_preserved": state["wired_online"] and before["wired_online"],
            "evaluation": kit.evaluate(profile, events)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile", choices=kit.VERSIONS)
    p.add_argument("scenario", choices=SCENARIOS)
    p.add_argument("--optional", action="store_true", help="model optional stages only")
    a = p.parse_args()
    print(json.dumps(scenario(a.profile, a.scenario, a.optional), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
