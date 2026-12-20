#!/usr/bin/env python3
"""Offline, local-only WCN6855 profile preparation and evidence comparison."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import sys
import tempfile

REV = "e477bd5942f436029cee23a9c4cfec2ea36e38c0"
DEST = Path("ath11k/WCN6855/hw2.1")
PUB = Path("ath11k/WCN6855/hw2.0/nfa765")
NAMES = ("amss.bin", "m3.bin", "board.bin", "regdb.bin")
PUBLIC_SOURCES = ("checkout", "local-files")
# Full blob IDs were independently checked against upstream introduction
# 71b945d2190cbaf6bebe8c1a8b0b41a71d65ec31; see the canonical handoff.
# Local-file provenance is not a claim that a Git checkout at REV was inspected.
LOCAL_PUBLIC = {
    "amss.bin": (5005312, "cac34489268cbb4735c445160c98583e5d741fd00c440331b9e0663bc2eafec4"),
    "m3.bin": (266684, "9be43a8d9dc9454a629d65368df7ccd532d8768a0ac1fd935f57bcd37cbefecd"),
    "Notice.txt": (152394, "770720d03de70ff503c6d9bb6f6932fc7833d078647fe8352c6d5d49d44bbc5f"),
}
PHASES = ("preflight", "PCIe", "MHI", "QMI", "firmware ready", "idle", "interface up",
          "scan", "association", "traffic", "coexistence", "cleanup")
VERSIONS = {"A": "WLAN.HSP.2.0.c10-00412-QCAHSPSWPL_V1_V2_SILICONZ-1.78809.5",
            "B": "WLAN.HSP.1.1-04685-QCAHSPSWPL_V1_V2_SILICONZ_IOE-1"}
HEX = re.compile(r"[a-f0-9]{64}\Z")

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def safe(root, rel):
    root = root.resolve(strict=True)
    p = Path(rel)
    need(not p.is_absolute() and ".." not in p.parts, "invalid relative path")
    candidate = root / p
    # Inputs may not be aliases, including symlinked intermediate components.
    for i in range(1, len(p.parts) + 1):
        need(not (root / Path(*p.parts[:i])).is_symlink(), "symlink input")
    need(candidate.is_file() and candidate.stat().st_size > 0, "missing or empty input: " + p.name)
    need(candidate.resolve().is_relative_to(root), "escaped input root")
    return candidate

def expected_paths(profile, public_source="checkout"):
    need(public_source in PUBLIC_SOURCES, "invalid public source")
    public_dir = Path("public") / PUB if public_source == "checkout" else Path("public")
    common = {"board.bin": "stock/bdwlang.elf.oneli.epa", "regdb.bin": "stock/regdb.bin"}
    pair = ({"amss.bin": "stock/amss20.bin", "m3.bin": "stock/m3.bin"} if profile == "A"
            else {n: str(public_dir / n) for n in NAMES[:2]})
    return pair | common

def git_bytes(root, args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30).stdout

def verify_public(root):
    repo = root / "public"
    need(repo.is_dir() and not repo.is_symlink(), "missing public checkout")
    need(git_bytes(repo, ["rev-parse", "HEAD"]).decode().strip() == REV, "wrong public revision")
    for name in (*NAMES[:2], "Notice.txt"):
        path = PUB / name
        actual = safe(repo, str(path))
        expected = git_bytes(repo, ["show", REV + ":" + str(path)])
        need(hashlib.sha256(expected).hexdigest() == sha(actual), "public file differs from pinned Git blob")
    return {"revision": REV, "source": "checkout", "files": {name: sha(safe(repo, str(PUB / name)))
                                      for name in (*NAMES[:2], "Notice.txt")},
            "licence_review_required": True}

def verify_local_public(root):
    files = {}
    for name, (expected_size, expected_hash) in LOCAL_PUBLIC.items():
        p = safe(root, str(Path("public") / name))
        need(p.stat().st_size == expected_size and sha(p) == expected_hash,
             "local public input differs from verified release: " + name)
        files[name] = expected_hash
    return {"revision": REV, "source": "local-files", "files": files,
            "licence_review_required": True,
            "upstream_introduction": "71b945d2190cbaf6bebe8c1a8b0b41a71d65ec31",
            "checkout_verified": False}

def verify_public_source(root, source):
    need(source in PUBLIC_SOURCES, "invalid public source")
    return verify_public(root) if source == "checkout" else verify_local_public(root)

def make_manifest(root, synthetic=False, public_source="checkout"):
    need(public_source in PUBLIC_SOURCES, "invalid public source")
    if not synthetic:
        verify_public_source(root, public_source)
    out = {"schema": 2, "synthetic": synthetic, "public_revision": REV,
           "public_source": public_source, "profiles": {}}
    for profile in VERSIONS:
        out["profiles"][profile] = {}
        for name, rel in expected_paths(profile, public_source).items():
            p = safe(root, rel)
            out["profiles"][profile][name] = {"path": rel, "sha256": sha(p), "size": p.stat().st_size}
    return out

def validate(root, manifest, allow_synthetic=False):
    need(isinstance(manifest, dict), "manifest schema")
    legacy = {"schema", "synthetic", "public_revision", "profiles"}
    schema = manifest.get("schema")
    need(type(schema) is int and ((schema == 1 and set(manifest) == legacy) or
         (schema == 2 and set(manifest) == legacy | {"public_source"})), "manifest schema")
    source = manifest.get("public_source", "checkout")
    need(source in PUBLIC_SOURCES and type(manifest["synthetic"]) is bool and manifest["public_revision"] == REV, "manifest identity")
    need(not manifest["synthetic"] or allow_synthetic, "synthetic fixture requires explicit permission")
    need(set(manifest["profiles"]) == set(VERSIONS), "incomplete profiles")
    if not manifest["synthetic"]:
        verify_public_source(root, source)
    for profile in VERSIONS:
        entries = manifest["profiles"][profile]
        need(set(entries) == set(NAMES), "incomplete or extra input")
        for name, rel in expected_paths(profile, source).items():
            e = entries[name]
            need(set(e) == {"path", "sha256", "size"} and e["path"] == rel, "mixed or unexpected source mapping")
            need(type(e["size"]) is int and e["size"] > 0 and isinstance(e["sha256"], str) and HEX.fullmatch(e["sha256"]), "invalid hash/size")
            p = safe(root, rel)
            need(p.stat().st_size == e["size"] and sha(p) == e["sha256"], "corrupt input: " + profile + "/" + name)
    for n in NAMES[2:]:
        need(manifest["profiles"]["A"][n] == manifest["profiles"]["B"][n], "board/reg changed")
    need(manifest["profiles"]["A"]["amss.bin"]["sha256"] != manifest["profiles"]["B"]["amss.bin"]["sha256"], "identical AMSS: no comparison")
    return manifest

def candidates(roots):
    # Deliberately conservative: any alternate candidate requires operator review.
    found = []
    for i, root in enumerate(roots):
        for basename in (*NAMES, "board-2.bin", "firmware-2.bin"):
            for stem in (DEST, DEST / "nfa765"):
                for ext in ("", ".xz", ".zst"):
                    p = root / stem / (basename + ext)
                    if p.exists() or p.is_symlink():
                        found.append({"root_index": i, "relative": str(stem / (basename + ext)),
                                      "symlink": p.is_symlink(), "resolved": p.is_file()})
    return found

def audit(root, release, custom=None):
    need(re.fullmatch(r"[A-Za-z0-9._+~-]+", release), "invalid release")
    base = root / "lib/firmware"
    roots = [base / "updates" / release, base / "updates", base / release, base]
    configured = root / "sys/module/firmware_class/parameters/path"
    if custom is None and configured.is_file():
        custom = configured.read_text().strip()
    if custom:
        need(Path(custom).is_absolute(), "custom path must be absolute")
        roots.insert(0, root / str(custom).lstrip("/"))
    matches = candidates(roots)
    loaded = (root / "sys/module/ath11k_pci").exists() or (root / "sys/module/ath11k").exists()
    # No assumption that absence proves no built-in driver or early activation.
    nm_runtime = (root / "run/NetworkManager").exists()
    return {"candidates": matches, "driver_module_present": loaded,
            "networkmanager_runtime_present": nm_runtime,
            "ambiguous": bool(matches or loaded or nm_runtime), "live_selection_proven": False}

def stage(root, manifest, profile, destination):
    need(not manifest["synthetic"], "synthetic data cannot be staged")
    destination = destination.absolute()
    need(not destination.exists() and not destination.is_symlink(), "destination must not exist")
    # Only a fresh caller-owned directory; no existing firmware or system path edits.
    need(destination.parent.is_dir() and not destination.parent.is_symlink(), "invalid staging parent")
    tmp = Path(tempfile.mkdtemp(prefix=".oneli-stage-", dir=destination.parent))
    try:
        for name, e in manifest["profiles"][profile].items():
            for folder in (DEST, DEST / "nfa765"):
                p = tmp / folder / name
                p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(safe(root, e["path"]), p)
                need(sha(p) == e["sha256"], "staged hash mismatch")
        need(not destination.exists(), "destination appeared during staging")
        os.rename(tmp, destination)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return {"staged": True, "profile": profile, "public_source": manifest.get("public_source", "checkout"), "loaded_identity_proven": False}

def evaluate(profile, events):
    """Evidence events are manually transcribed, allow-listed, and contain no raw logs."""
    need(profile in VERSIONS and isinstance(events, list), "invalid evidence")
    results = {n: {"status": "unknown"} for n in PHASES}
    prior = -1
    last_phase = -1
    seen = set()
    identity = "unknown"
    failed = None
    for e in events:
        need(isinstance(e, dict) and set(e) <= {"phase", "status", "elapsed", "reason", "identity"}, "unknown evidence field")
        phase, status, t = e.get("phase"), e.get("status"), e.get("elapsed")
        need(phase in PHASES and status in ("pass", "failure", "unknown", "skipped"), "invalid phase/status")
        need(type(t) in (int, float) and 0 <= t <= 86400 and t >= prior, "invalid elapsed time")
        idx = PHASES.index(phase)
        need(idx >= last_phase and phase not in seen, "out-of-order or duplicate phase")
        need(not failed or phase == "cleanup", "operation after failed phase")
        seen.add(phase)
        reason = e.get("reason", "none")
        need(reason in ("none", "SBL stall", "RDDM", "timeout", "early activation", "selection ambiguous", "identity mismatch", "operator stopped", "missing firmware", "restoration failed"), "unknown reason")
        if status == "pass":
            need(reason == "none", "pass with failure reason")
        if phase == "firmware ready":
            version = e.get("identity", "unknown")
            need(version in (*VERSIONS.values(), "unknown"), "unrecognised identity")
            identity = version
            if identity != VERSIONS[profile] and status == "pass":
                status, reason = "failure", "identity mismatch"
        else:
            need("identity" not in e, "identity only valid at firmware ready")
        if phase == "firmware ready" and status == "pass":
            need(all(results[n]["status"] == "pass" for n in PHASES[:4]), "missing preceding boot evidence")
        if phase == "idle" and status == "pass":
            need(results["firmware ready"]["status"] == "pass" and t - results["firmware ready"]["elapsed"] >= 60, "idle shorter than 60 seconds")
        if phase == "interface up" and status == "pass":
            need(results["idle"]["status"] == "pass" and t - results["idle"]["elapsed"] >= 10, "activation observation too short")
        if phase in ("scan", "association", "traffic", "coexistence") and status == "pass":
            need(results["interface up"]["status"] == "pass", "activity before stable activation")
        results[phase] = {"status": status, "elapsed": t, "reason": reason}
        if status == "failure":
            failed = failed or phase
        prior, last_phase = t, idx
    return {"profile": profile, "firmware_identity": identity, "first_failed_phase": failed, "phases": results}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd in ("manifest", "prepare"):
        q = sub.add_parser(cmd)
        q.add_argument("root", type=Path)
        q.add_argument("--synthetic", action="store_true")
        if cmd == "manifest":
            q.add_argument("--public-source", choices=PUBLIC_SOURCES, default="checkout")
        if cmd == "prepare":
            q.add_argument("manifest", type=Path)
            q.add_argument("profile", choices=VERSIONS)
            q.add_argument("--stage", type=Path, help="explicitly create a fresh local staging directory")
    q = sub.add_parser("provenance", help="verify pinned public pair and Notice.txt, report hashes")
    q.add_argument("root", type=Path)
    q.add_argument("--public-source", choices=PUBLIC_SOURCES, default="checkout")
    q = sub.add_parser("audit")
    q.add_argument("root", type=Path)
    q.add_argument("release")
    q.add_argument("--custom-path")
    q = sub.add_parser("evaluate")
    q.add_argument("profile", choices=VERSIONS)
    q.add_argument("events", type=Path)
    a = p.parse_args()
    # Translate normal termination into an exception so staging finally runs.
    def interrupted(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    try:
        if a.cmd == "manifest":
            out = make_manifest(a.root, a.synthetic, a.public_source)
        elif a.cmd == "prepare":
            m = validate(a.root, json.loads(a.manifest.read_text()), a.synthetic)
            out = stage(a.root, m, a.profile, a.stage) if a.stage else {
                "profile": a.profile, "validated": True, "dry_run": True, "public_source": m.get("public_source", "checkout"), "loaded_identity_proven": False}
        elif a.cmd == "provenance":
            out = verify_public_source(a.root, a.public_source)
        elif a.cmd == "audit":
            out = audit(a.root, a.release, a.custom_path)
        else:
            out = evaluate(a.profile, json.loads(a.events.read_text()))
        print(json.dumps(out, indent=2, sort_keys=True))
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        return 130
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as e:
        # Avoid publishing local paths, exception contents, or raw evidence.
        print("FAILED: " + (str(e) if isinstance(e, ValueError) and not isinstance(e, json.JSONDecodeError) else type(e).__name__), file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
