#!/usr/bin/env python3
"""Read-only firmware lookup prediction and offline comparison of observed evidence.

This never writes kernel settings, changes module state, or operates a radio.
A filesystem candidate prediction is not evidence that a driver consumed bytes.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import kit

SUFFIXES = ("", ".zst", ".xz")
SELECTORS = ("base", "nfa765")


def roots_for(root, release, custom):
    kit.need(re.fullmatch(r"[A-Za-z0-9._+~-]+", release), "invalid release")
    base = root / "lib/firmware"
    roots = [("release updates", base / "updates" / release),
             ("updates", base / "updates"),
             ("release", base / release), ("base", base)]
    if custom:
        p = Path(custom)
        kit.need(p.is_absolute() and ".." not in p.parts, "invalid custom path")
        roots.insert(0, ("custom", root / str(p).lstrip("/")))
    return roots


def candidate(root, label, path, relative, suffix):
    result = {"root": label, "relative": str(relative), "compression": suffix or "raw",
              "state": "unreadable", "sha256": None}
    try:
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(root):
            result["state"] = "outside inspection root"
        elif resolved.is_file():
            if suffix:
                result["state"] = "compressed; unverified"
            elif resolved.stat().st_size == 0:
                result["state"] = "empty"
            else:
                result["sha256"] = kit.sha(resolved)
                result["state"] = "readable"
        else:
            result["state"] = "not regular"
    except (OSError, RuntimeError):
        pass
    return result


def inventory(root, roots, relative):
    # Pinned source: raw file search across all roots, then enabled compression passes.
    # Do not assume compressed support, or that an unusable candidate really wins.
    found = []
    for suffix in SUFFIXES:
        for label, directory in roots:
            rel = Path(str(relative) + suffix)
            path = directory / rel
            if path.exists() or path.is_symlink():
                found.append(candidate(root, label, path, rel, suffix))
    return found


def predict(root, release, custom, selector, profile, manifest):
    """Return conservative, sanitized prediction; never claim actual consumption."""
    root = root.resolve(strict=True)
    kit.need(selector in SELECTORS and profile in kit.VERSIONS, "invalid selector/profile")
    roots = roots_for(root, release, custom)
    variant = kit.DEST / selector if selector != "base" else kit.DEST
    paths = {n: (kit.DEST if n.startswith("board") else variant) / n
             for n in (*kit.NAMES, "firmware-2.bin", "board-2.bin")}
    files = {}
    blockers = []
    for name, relative in paths.items():
        matches = inventory(root, roots, relative)
        first = matches[0] if matches else None
        files[name] = {"candidates": matches, "first_candidate": first}
        if name in ("firmware-2.bin", "board-2.bin"):
            if matches:
                blockers.append(name + ": alternate API present")
            continue
        expected = manifest["profiles"][profile][name]["sha256"]
        files[name]["expected_sha256"] = expected
        if not first:
            blockers.append(name + ": missing")
        elif first["state"] != "readable" or first["sha256"] != expected:
            blockers.append(name + ": candidate not verified")
    return {"profile": profile, "selector_assumption": selector, "files": files,
            "prediction_clear": not blockers, "blockers": blockers,
            "synthetic_manifest": manifest.get("synthetic", "unknown"),
            "public_source": manifest.get("public_source", "checkout"),
            "loaded_identity_proven": False,
            "limitations": ["firmware selector is caller-provided, not live device-tree evidence",
                            "actual loader config, built-in/cache/platform fallback and runtime state unverified",
                            "compressed-only and API2 candidates are deliberately inconclusive"]}


def compare(a, b):
    """Compare activation only when both baselines and preceding evidence qualify."""
    def events(profile, value):
        if isinstance(value, dict):
            kit.need(value.get("profile") == profile and isinstance(value.get("events"), list),
                     "report profile or event array invalid")
            return value["events"]
        return value
    aa, bb = kit.evaluate("A", events("A", a)), kit.evaluate("B", events("B", b))
    def stable(r):
        return r["phases"]["interface up"]["status"] == "pass"
    def invalid(r):
        phases = r["phases"]
        return (phases["preflight"]["status"] != "pass" or
                phases["cleanup"]["status"] != "pass" or
                any(x.get("reason") in ("identity mismatch", "selection ambiguous",
                                       "early activation") for x in phases.values()))
    def activation_ready(r):
        phases = r["phases"]
        if (r["firmware_identity"] != kit.VERSIONS[r["profile"]] or
                not all(phases[name]["status"] == "pass" for name in kit.PHASES[:6])):
            return False
        # evaluate() enforces an affirmative boot chain and >=60s idle for a pass;
        # repeat the time check explicitly when comparing activation failures.
        ready, idle, activation = (phases[n] for n in ("firmware ready", "idle", "interface up"))
        return (idle["elapsed"] - ready["elapsed"] >= 60 and
                activation["status"] in ("pass", "failure") and
                activation["elapsed"] >= idle["elapsed"])
    def classify(r):
        if invalid(r) or not activation_ready(r):
            return "inconclusive"
        event = r["phases"]["interface up"]
        if event["status"] == "pass":
            return "stable activation observed"
        return ("activation failure; RDDM reported" if event.get("reason") == "RDDM"
                else "activation failure; RDDM unverified")
    ready_a, ready_b = activation_ready(aa), activation_ready(bb)
    if invalid(aa) or invalid(bb):
        verdict = "inconclusive: baseline, identity, or restoration unverified"
    elif not (ready_a and ready_b):
        if ready_a and bb["first_failed_phase"] in kit.PHASES[1:6]:
            verdict = "inconclusive: different failure phases; alternate activation readiness unverified"
        else:
            verdict = "inconclusive: preceding phase, identity, idle interval, or activation outcome unverified"
    elif stable(aa):
        verdict = "control stable: historical outcome not established for this session"
    elif stable(bb):
        verdict = "different observed activation outcome; cause not established"
    else:
        verdict = "both failed at activation; pair change alone did not establish stable activation"
    return {"A": aa, "B": bb, "verdict": verdict,
            "activation_evidence": {"A": classify(aa), "B": classify(bb)},
            "cannot_prove": ["matching M3 consumption", "board/regulatory consumption", "root cause"]}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("predict")
    q.add_argument("tree", type=Path, help="read-only root or synthetic filesystem")
    q.add_argument("release")
    q.add_argument("inputs", type=Path)
    q.add_argument("manifest", type=Path)
    q.add_argument("profile", choices=kit.VERSIONS)
    q.add_argument("--selector", choices=SELECTORS, required=True)
    q.add_argument("--custom-path")
    q.add_argument("--synthetic", action="store_true")
    q = sub.add_parser("compare")
    q.add_argument("a", type=Path)
    q.add_argument("b", type=Path)
    args = p.parse_args()
    try:
        if args.cmd == "predict":
            m = kit.validate(args.inputs, json.loads(args.manifest.read_text()), args.synthetic)
            configured_path = args.tree / "sys/module/firmware_class/parameters/path"
            configured = configured_path.read_text().strip() if configured_path.is_file() else None
            kit.need(args.custom_path is None or configured is None or
                     args.custom_path == configured, "custom path conflicts with inspected value")
            out = predict(args.tree, args.release, args.custom_path or configured,
                          args.selector, args.profile, m)
        else:
            out = compare(json.loads(args.a.read_text()), json.loads(args.b.read_text()))
        print(json.dumps(out, sort_keys=True, indent=2))
        return 0
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, subprocess.SubprocessError):
        # No local path, exception details, or log data released.
        print("FAILED: invalid or incomplete inspection inputs", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
