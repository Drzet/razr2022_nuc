#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Runs raw and video of the real helper against simulated media-ctl, v4l2-ctl
# and cam. Each case breaks one thing; the helper must notice every one.
set -uo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
mkdir "$t/bin" "$t/dev"; bad=0
sed "s|/dev/media\*|$t/dev/media*|" "$here/oneli-camera" > "$t/oneli-camera"; chmod +x "$t/oneli-camera"; cp "$here/camcheck.py" "$here/rawview.py" "$t/"; touch "$t/dev/media0"
export SIZE_FILE=$t/size
cat > "$t/bin/media-ctl" <<'P'
#!/bin/bash
case "$*" in
 *" -p") printf 'driver          qcom-camss\n'; n=1; for i in "hi1336 20-0020" "ov32c4c 18-0010" "ov50a 19-0010" "dw9800k 20-000c" "ak7375 19-000c"; do
   [[ " ${GONE:-} " == *" ${i% *} "* ]] || printf -- '- entity %s: %s (1 pad)\n' $((n++)) "$i"; done; for i in {1..60}; do echo "- entity 9$i: msm_vfe${i}_rdi0 (2 pads, 2 links)"; done;;
 *--get-v4l2*) s=$(cat "$SIZE_FILE" 2>/dev/null || echo 2104x1560); b=SGBRG; [[ $* != *ov50a* ]] || b=SBGGR; [[ $* != *--get-v4l2*:0* ]] || [[ $* != *hi1336*  && $* != *ov*  ]] || echo $b > "$SIZE_FILE.b"; b=$(cat "$SIZE_FILE.b"); [ "$CASE" != pad ] || [[ $* != *csid0*:1* ]] || s=2104x1558
   printf '\t\t[fmt:%s10_1X10/%s@1/30 field:none colorspace:raw]\n' $b $s;;
 *" -V "*) [ "$CASE" != refuse ] && sed 's/.*10_1X10.\([0-9x]*\).*/\1/' <<< "$*" > "$SIZE_FILE";;
 *" -e "*) echo /dev/x;;
esac
P
cat > "$t/bin/v4l2-ctl" <<'P'
#!/usr/bin/env python3
import os, sys, time
import numpy as np
c, a = os.environ["CASE"], " ".join(sys.argv[1:])
W, H = map(int, open(os.environ["SIZE_FILE"]).read().split("x"))
S = (W * 10 // 8 + 15) // 16 * 16
if "--get-fmt-video" in a:
    print(f"Format Video Capture Multiplanar:\n\tWidth/Height      : {W}/{H if c != 'node' else H - 2}\n\tPixel Format      : '{('pBAA' if 'SBGGR' in open(os.environ['SIZE_FILE'] + '.b').read() else 'pGAA') if c != 'fourcc' else 'pRAA'}' (10-bit Bayer)")
    print(f"\tField             : None\n\tNumber of planes  : 1\n\tPlane 0           :\n\t   Bytes per Line : {S}\n\t   Size Image     : {S * H if c != 'size' else S * H - 1}")
elif "--stream-to" in a:
    n = int(a.split("--stream-count=")[1].split()[0]); r = np.random.default_rng(1)
    if c == "hang": time.sleep(99)
    prev = []
    with open(a.split("--stream-to=")[1].split()[0], "wb") as f:
        for i in range(n):
            if c == "timeout" and i == 4: print("select timeout", file=sys.stderr); break
            b = r.integers(16, 60, (H, S), np.uint8)
            if c == "short" and i == 2: b[900:] = 0
            if c == "stale" and i == 6: b[768:] = prev[i - 4][768:]
            if c == "flat": b[:] = 16; b[:, 0] = i + 1; b[:, 5] = np.arange(H) % 7
            prev.append(b); d = b.tobytes()
            f.write(d[:-100] if c == "cut" and i == n - 1 else d)
            q = i + (3 if c == "gap" and i > 4 else 0)
            fl = "ts-monotonic, ts-src-eof" + (", error" if c == "flag" and i == 3 else "")
            print(f"cap dqbuf: {i % 4} seq: {q:6d} bytesused: {S * H} ts: {i / 30:.6f} field: None ({fl})", file=sys.stderr)
    sys.exit(1 if c == "exit" else 0)
P
cat > "$t/bin/cam" <<'P'
#!/usr/bin/env python3
import os, sys, time
import numpy as np
c, a = os.environ["CASE"], sys.argv[1:]
if "-l" in a: print("Available cameras:" + ("" if c == "nocam" else "".join(f"\n{i}: x camera (/base/soc@0/{p})" for i, p in enumerate(("cci@ac15000/i2c-bus@0/camera@10", "cci@ac15000/i2c-bus@1/camera@10", "cci@ac16000/i2c-bus@1/camera@20"), 1)))); sys.exit()
assert "--strict-formats" in a and a[a.index("-c") + 1].startswith("/base/")
if c == "adjust": print("Adjusting camera configuration disallowed by --strict-formats argument"); sys.exit(1)
if "ac15000/i2c-bus@1" in " ".join(a): print("\x1b[1;32m[0:04:00.5]\x1b[0m [1]\x1b[1;33m  WARN \x1b[1;37mIPASoft \x1b[1;34msoft_simple.cpp:96 \x1b[0mIPASoft: Failed to create camera sensor helper for ov50a")
n = int([x for x in a if x.startswith("-C")][0][2:]); out = [x for x in a if x.startswith("--file=")]
w, h = (int(" ".join(a).split(k)[1].split(",")[0]) for k in ("width=", "height=")); size = w * h * 4; r = np.random.default_rng(2); fps = 21 if c == "slow" else 30; t0 = time.time()
for i in range(n):
    if c == "lost" and i > n - 9: break
    if c == "vhang" and not out and i > 40: time.sleep(99)
    if out: (np.full(size, 9, np.uint8) if c == "black" or i < 2 and "ac15000/i2c-bus@1" in " ".join(a) else r.integers(0, 255, size, np.uint8)).tofile(out[0][7:].replace("#", f"cam0-stream0-{i:06d}"))
    else: time.sleep(max(0, t0 + i / 40 - time.time()))
    q = i + (1 if c == "vgap" and i > 100 else 0)
    print(f"{1000 + q / fps:.6f} ({fps:.2f} fps) cam0-stream0 seq: {q:06d} bytesused: {size if c != 'bytes' else size - 4}", flush=True)
if c == "err": print("[1:02] [77] ERROR V4L2 v4l2_videodevice.cpp:1 Failed to queue buffer")
sys.exit(3 if c == "vexit" else 0)
P
printf '#!/bin/bash\necho boot; [ "$CASE" != klog ] || [ ! -e %s ] || echo "qcom-camss: VFE violation error"; touch %s\n' "$t/k" "$t/k" > "$t/bin/dmesg"
chmod +x "$t"/bin/*
try() { # expected status, needle, case, command...
  local want=$1 text=$2 out rc; export CASE=$3; shift 3; rm -f "$t/k" "$t/o.raw"
  out=$(PATH="$t/bin:$PATH" "$t/oneli-camera" "$@" 2>&1); rc=$?
  if [ $rc = "$want" ] && grep -q -- "$text" <<< "$out" && { [ "$rc" = 0 ] || [ ! -e "$t/o.raw" ]; } && [ -z "$(ls -d "$t"/.cam.* 2>/dev/null)" ]; then printf 'ok    %-8s %s\n' "$CASE" "$(grep -m1 -E 'PASS|REJECT|STOP' <<< "$out" | cut -c1-110)"
  else bad=1; printf 'WRONG %-8s status %s\n%s\n' "$CASE" $rc "$out"; fi
}
R=(raw binned 8 "$t/o.raw")
try 0 PASS good "${R[@]}"
for m in inner main main-full main-bars; do try 0 PASS good raw $m 6 "$t/o.raw"; done
try 1 "negotiated" pad "${R[@]}"; try 1 refused refuse "${R[@]}"; try 1 "video node negotiated" node "${R[@]}"; try 1 "video node negotiated" fourcc "${R[@]}"
try 1 "does not match" size "${R[@]}"; try 1 "never written, from row 900" short "${R[@]}"; try 1 "identical to frame 2, from row 768" stale "${R[@]}"
try 1 "complete frames need" cut "${R[@]}"; try 1 "sequence jumps" gap "${R[@]}"; try 1 "flagged" flag "${R[@]}"; try 1 "8 requested" timeout "${R[@]}"
try 1 "status 1" exit "${R[@]}"; try 1 "kernel log" klog "${R[@]}"; try 1 "within 23 s" hang "${R[@]}"; try 1 "cannot show stale" good raw binned 3 "$t/o.raw"
V=(video 1280x720 16)
try 0 "PASS: 480" good "${V[@]}"; try 0 "PASS: 480" good "${V[@]}" main; try 1 "camera: ultrawide inner main" good "${V[@]}" side; try 1 "does not list" nocam "${V[@]}"; try 1 "status 1" adjust "${V[@]}"; try 1 "only 4 picture files" lost "${V[@]}"; try 1 uniform black "${V[@]}"
try 1 "frame sizes" bytes "${V[@]}"; try 1 "below 29" slow "${V[@]}"; try 1 "sequence jumps" vgap "${V[@]}"; try 1 "status 3" vexit "${V[@]}"
try 1 "libcamera reported" err "${V[@]}"; try 1 "time limit" vhang "${V[@]}"; try 1 "kernel log" klog "${V[@]}"
[ $bad = 0 ] && echo "ALL CAPTURE CASES AS EXPECTED"; exit $bad
