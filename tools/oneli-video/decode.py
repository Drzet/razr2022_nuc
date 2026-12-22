#!/usr/bin/env python3
"""Bounded, owner-run decoder test. No install, privileges, or configuration changes."""
import argparse
import json
import os
from pathlib import Path
import re
import resource
import shutil
import subprocess
import time

CODECS = {"h264": "h264_v4l2m2m", "hevc": "hevc_v4l2m2m", "vp9": "vp9_v4l2m2m"}
FOURCC = {"h264": "H264", "hevc": "HEVC", "vp9": "VP90"}

def run(cmd, dest, timeout=30, env=None):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic()
    with dest.open("wb") as log:
        try:
            rc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT,
                                timeout=timeout, env=env, check=False).returncode
        except subprocess.TimeoutExpired:
            rc = 124
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"command": cmd, "returncode": rc, "seconds": time.monotonic()-start,
            "cpu_seconds": after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime}

def hashes(path):
    if not path.is_file():
        return []
    return [line.split(",")[-1].strip() for line in path.read_text().splitlines()
            if line and not line.startswith("#")]

def discover(out, codec):
    if not shutil.which("v4l2-ctl"):
        return []
    found = []
    for name in sorted(Path("/sys/class/video4linux").glob("video*/name")):
        if name.read_text().strip() != "qcom-iris-decoder":
            continue
        node = "/dev/" + name.parent.name
        p = out / (Path(node).name+".txt")
        r = run(["v4l2-ctl", "-d", node, "-D", "--list-formats-out",
                 "--list-formats"], p, 5, dict(os.environ, LC_ALL="C"))
        t = p.read_text(errors="replace")
        if not r["returncode"] and "Iris Decoder" in t and "Memory-to-Memory" in t and FOURCC[codec] in t and re.search(r"NV12|NM12", t):
            found.append(node)
    return found

def battery():
    for p in Path("/sys/class/power_supply").glob("*/temp"):
        try:
            if (p.parent/"type").read_text().strip() == "Battery":
                return int(p.read_text())/10
        except (OSError, ValueError):
            pass
    return None

def frame_test(out, clip, codec, mode, render, nodes):
    if mode == "direct":
        inp = ["-hwaccel", "none", "-c:v", CODECS[codec]]
    elif mode == "vaapi":
        inp = ["-hwaccel", "vaapi", "-hwaccel_device", render,
               "-hwaccel_output_format", "vaapi", "-c:v", codec]
    else:
        inp = ["-hwaccel", "none", "-c:v", codec]
    env = os.environ.copy()
    if mode == "vaapi":
        env.update(LIBVA_DRIVER_NAME="msm", V4L2VA_LOG="1")
    base = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "verbose", "-xerror",
            *inp, "-i", str(clip), "-map", "0:v:0", "-an", "-sn", "-dn", "-fps_mode", "passthrough"]
    filter_args = ["-vf", "hwdownload,format=nv12,format=yuv420p"] if mode == "vaapi" else ["-vf", "format=yuv420p"]
    digest = out/(mode+".sha256frames")
    r = run(base+filter_args+["-f", "framehash", "-hash", "sha256", "-y", str(digest)],
            out/(mode+".log"), 20, env)
    log = (out/(mode+".log")).read_text(errors="replace")
    frames = hashes(digest)
    r["frames"] = len(frames)
    r["verified_device_log"] = False
    if mode == "direct":
        selected = re.findall(r"Using device (/dev/video[0-9]+)\s", log)
        r["verified_device_log"] = (selected == nodes and len(nodes) == 1 and
                                    "on card 'Iris Decoder'" in log)
    elif mode == "vaapi":
        r["bridge_pictures"] = log.count("Oneli: decoded CAPTURE picture")
        r["verified_device_log"] = (len(nodes) == 1 and
            f"Opened V4L2 device: {nodes[0]} (Iris Decoder)" in log and
            "Started CAPTURE streaming" in log and r["bridge_pictures"] > 0)
    r["framehash_fps_including_readback"] = len(frames)/r["seconds"]
    r["battery_after_c"] = battery()
    return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--render", help="Explicit MSM DRM render node, discovered below")
    phase = ap.add_mutually_exclusive_group()
    phase.add_argument("--software-only", action="store_true")
    phase.add_argument("--direct-only", action="store_true", help="Stop after two direct V4L2 runs")
    args = ap.parse_args()
    clip = args.clip.resolve(strict=True)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height,pix_fmt,avg_frame_rate:format=duration",
        "-of", "json", str(clip)], timeout=10)
    info = json.loads(raw)
    (out/"input.json").write_bytes(raw)
    s = info["streams"][0]
    codec = s["codec_name"]
    duration = float(info["format"]["duration"])
    if codec not in CODECS or s["pix_fmt"] not in ("yuv420p","yuvj420p") or not 0 < duration <= 8 or s["width"] > 1920 or s["height"] > 1080:
        raise SystemExit("Use a local, <=8 s, <=1080p, 8-bit 4:2:0 H.264/HEVC/VP9 clip")
    nodes = []
    render = args.render
    if not render:
        candidates = ["/dev/dri/"+p.name for p in Path("/sys/class/drm").glob("renderD*")
                      if "msm" in os.path.realpath(p/"device/driver").lower()]
        if len(candidates)==1:
            render = candidates[0]
    report = {"input": info, "kernel": os.uname().release, "decoder_nodes": nodes,
              "render_node": render, "hardware_results": "not run", "modes": {}}
    def save():
        (out/"report.json").write_text(json.dumps(report, indent=2)+"\n")
    def cool():
        t = battery()
        # Conservative project guard, not a device-specific certified threshold.
        return t is not None and t < 40
    if not args.software_only and not cool():
        report["blocker"] = "Battery temperature unavailable or >=40 C"
        save()
        return 2
    modes = report["modes"]
    modes["software"] = frame_test(out, clip, codec, "software", render, nodes)
    expected = hashes(out/"software.sha256frames")
    if not expected or modes["software"]["returncode"]:
        report["blocker"] = "CPU reference failed"
        save()
        return 2
    if args.software_only:
        save()
        return 0
    # Opening the V4L2 node may boot the firmware, even for QUERYCAP.
    if not cool():
        report["blocker"] = "Battery guard stopped discovery"
        save()
        return 2
    nodes = discover(out, codec)
    report["decoder_nodes"] = nodes
    if len(nodes)!=1:
        report["blocker"] = "No unique capability-qualified Iris decoder node"
        save()
        return 2
    stages = ["direct", "direct-restart"]
    if not args.direct_only:
        stages.append("vaapi")
    report["requested_hardware_stages"] = stages
    for mode in stages:
        if not cool():
            report["blocker"] = "Battery guard stopped remaining tests"
            break
        if mode == "vaapi" and not render:
            report["blocker"] = "MSM DRM render node unavailable"
            break
        if mode == "vaapi" and shutil.which("vainfo"):
            report["vainfo"] = run(["vainfo","--display","drm","--device",render], out/"vainfo.log", 5,
                                  dict(os.environ, LIBVA_DRIVER_NAME="msm"))
        # A separate process tests close/reopen/drain, not in-stream seek.
        actual_mode = "direct" if mode == "direct-restart" else mode
        target = out/mode
        target.mkdir()
        r = frame_test(target, clip, codec, actual_mode, render, nodes)
        actual = hashes(target/(actual_mode+".sha256frames"))
        r["bit_exact"] = actual == expected
        r["missing_frames"] = max(0,len(expected)-len(actual))
        r["pass"] = r["returncode"] == 0 and r["bit_exact"] and r["verified_device_log"]
        modes[mode] = r
        save()
        if not r["pass"]:
            report["blocker"] = "Failed "+mode+"; later stages not attempted"
            break
        time.sleep(3)
    report["hardware_results"] = "pass" if all(modes.get(m,{}).get("pass") for m in stages) else "incomplete"
    save()
    return 0 if report["hardware_results"] == "pass" else 2

if __name__ == "__main__":
    raise SystemExit(main())
