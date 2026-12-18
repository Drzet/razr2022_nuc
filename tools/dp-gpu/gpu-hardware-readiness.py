#!/usr/bin/env python3
"""Read-only Oneli GPU gate and controlled Mesa EGL hardware/software pair.

No writes to GPU nodes, firmware, flash or DRM modes. stdout is one JSON object.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

RELEASE = "7.3.0-rc6-dpdiag-g2edad5b0429f"
FIRMWARE = {
    "sqe": ("qcom/a730_sqe.fw", "a730_sqe.fw"),
    "gmu": ("qcom/gmu_gen70000.bin", "gmu_gen70000.bin"),
    "zap_mdt": ("qcom/oneli/a730_zap.mdt",),
    "zap_b01": ("qcom/oneli/a730_zap.b01",),
}
SOFTWARE = ("llvmpipe", "softpipe", "swrast", "lavapipe", "swiftshader",
            "software rasterizer", "kms_swrast")

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for data in iter(lambda: f.read(1048576), b""):
            h.update(data)
    return h.hexdigest()

def firmware(root, hashes):
    result, missing = {}, []
    for role, paths in FIRMWARE.items():
        found = [root / path for path in paths if (root / path).is_file()]
        if not found:
            missing.append(role)
            continue
        path = found[0]
        actual = digest(path)
        result[role] = {"path": str(path), "bytes": path.stat().st_size,
                        "sha256": actual, "digest_ok": hashes.get(role) == actual if role in hashes else None,
                        "alternate_paths_present": [str(x) for x in found[1:]]}
    return result, missing

def render_nodes(root=Path("/dev/dri")):
    found = []
    try:
        for node in sorted(root.glob("renderD*")):
            if not stat.S_ISCHR(node.stat().st_mode):
                continue
            driver = Path("/sys/class/drm") / node.name / "device" / "driver"
            found.append({"node": str(node),
                          "driver": driver.resolve().name if driver.exists() else None})
    except OSError:
        pass
    return found

def classify(hwrc, hw, swrc, sw):
    renderer = str(hw.get("renderer", ""))
    sr = str(sw.get("renderer", ""))
    if (hwrc != 0 or not re.search(r"(?i)(adreno|\bfd730\b)", renderer)
            or any(x in renderer.lower() for x in SOFTWARE)
            or hw.get("frames_verified") != hw.get("frames_requested")):
        return "hardware_not_verified"
    if (swrc != 2 or not any(x in sr.lower() for x in SOFTWARE)
            or sw.get("frames_verified") != sw.get("frames_requested")):
        return "software_control_not_verified"
    return "paired_hardware_candidate"

def egl(script, frames, force_software):
    env = os.environ.copy()
    for key in ("LIBGL_ALWAYS_SOFTWARE", "GALLIUM_DRIVER", "MESA_LOADER_DRIVER_OVERRIDE"):
        env.pop(key, None)
    env["EGL_PLATFORM"] = "surfaceless"
    if force_software:
        env["LIBGL_ALWAYS_SOFTWARE"] = "1"
        env["GALLIUM_DRIVER"] = "llvmpipe"
    try:
        p = subprocess.run([sys.executable, str(script), "--frames", str(frames)],
                           env=env, text=True, capture_output=True, timeout=180, check=False)
        lines = [x for x in p.stdout.splitlines() if x.strip()]
        data = json.loads(lines[-1]) if lines else {"error": "missing_stdout_json"}
        return p.returncode, data, p.stderr[-2000:]
    except (OSError, subprocess.TimeoutExpired, ValueError) as error:
        return 3, {"error": repr(error)}, ""

def selftest():
    assert classify(0, {"renderer": "Adreno (TM) 730", "frames_verified": 10,
                        "frames_requested": 10}, 2,
                    {"renderer": "llvmpipe", "frames_verified": 10,
                     "frames_requested": 10}) == "paired_hardware_candidate"
    assert classify(0, {"renderer": "llvmpipe"}, 2, {"renderer": "llvmpipe"}) == "hardware_not_verified"
    assert classify(0, {"renderer": "Adreno (TM) 730", "frames_requested": 10, "frames_verified": 10}, 0, {}) == "software_control_not_verified"
    assert len(firmware(Path("/nonexistent/oneli"), {})[1]) == 4
    print("GPU_ACCEL_READINESS_SELFTEST_PASS")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--firmware-root", type=Path, default=Path("/lib/firmware"))
    parser.add_argument("--digest-manifest", type=Path, help="private JSON mapping roles to expected SHA256")
    parser.add_argument("--expected-release", default=RELEASE)
    parser.add_argument("--run", action="store_true", help="run hardware EGL and forced Mesa llvmpipe control")
    parser.add_argument("--frames", type=int, default=600)
    parser.add_argument("--egl-script", type=Path, default=Path(__file__).with_name("gpu-egl-smoke.py"))
    args = parser.parse_args()
    if args.selftest:
        selftest()
        return 0
    if not 1 <= args.frames <= 100000:
        parser.error("frames outside 1..100000")
    hashes = json.loads(args.digest_manifest.read_text()) if args.digest_manifest else {}
    if not isinstance(hashes, dict) or any(
        key not in FIRMWARE or not isinstance(value, str) or
        not re.fullmatch(r"[0-9a-fA-F]{64}", value) for key, value in hashes.items()):
        parser.error("invalid private SHA256 manifest")
    fw, missing = firmware(args.firmware_root, hashes)
    report = {"running_release": os.uname().release,
              "expected_release": args.expected_release,
              "release_ok": os.uname().release == args.expected_release,
              "firmware": fw, "missing_firmware": missing,
              "render_nodes": render_nodes(),
              "secure_zap_authentication": "requires_device_kernel_evidence",
              "gmu_hfi_ready": "requires_device_kernel_evidence",
              "visible_dp_output": "separate_physical_observation_required"}
    if not args.run:
        report["status"] = "preflight_only"
        print(json.dumps(report, sort_keys=True))
        return 0
    if not report["release_ok"] or missing or any(
            item["digest_ok"] is False for item in fw.values()):
        report["status"] = "preflight_failed"
        print(json.dumps(report, sort_keys=True))
        return 6
    if not report["render_nodes"]:
        report["status"] = "no_render_node"
        print(json.dumps(report, sort_keys=True))
        return 4
    hrc, hw, he = egl(args.egl_script, args.frames, False)
    src, sw, se = egl(args.egl_script, args.frames, True)
    report["hardware_trial"] = {"code": hrc, "result": hw, "stderr": he}
    report["forced_software_control"] = {"code": src, "result": sw, "stderr": se}
    report["status"] = classify(hrc, hw, src, sw)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "paired_hardware_candidate" else 7

if __name__ == "__main__":
    sys.exit(main())
