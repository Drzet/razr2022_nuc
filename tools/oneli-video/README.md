# Oneli video userspace

Debian 13 ARM64, stateful Iris V4L2, 8-bit NV12. No kernel/firmware changes,
services or desktop-wide flags. **Qualified on the handset on 22 December 2026**
for H.264 and HEVC Main at 1080p60. VP9 profile 0 works in a browser and is not
compared bit for bit. [Results and limits](https://github.com/Drzet/razr2022_nuc/blob/0ddc7bea11debfcbc19d8a4697075128ef4b45fd/docs/handoffs/oneli-iris.md).

## Reuse decision

Diting uses Sky1 `6447ebbdd0bbbb7dd29c25d10986470f087ac436` with patches 0001/0002
from [Diting e6dca265](https://github.com/royka1/diting-ubuntu/tree/e6dca265ed0dc253b1ff2880064ba22cd1194d77/ubuntu-diting/packages/libva-v4l2-stateful)
(MIT; original authors retained). The source is old/deprecated upstream but
Diting reports tested Firefox/Chromium on SM8475. Diting r38+ fixes premature EOS
in its kernel; this kit does not pretend to fix it in userspace.
[Radxa qcom-va-driver](https://github.com/radxa-pkg/qcom-va-driver) is a useful
alternative but advertises SC8280XP/X1E80100 and additional kernel patches, VPP
and encoding. Defer unless the Diting hardware path fails. Native V4L2 via
FFmpeg avoids VA translation and is the reference; mpv/GStreamer can be useful
later but do not replace frame verification. Turnip Vulkan is independent.

Patch 0003 finds Iris by QUERYCAP, compressed OUTPUT and NV12 CAPTURE, limits the
profiles to H.264/HEVC Main/VP9 profile 0 and logs decoded pictures. Patches 0004
to 0008 fix faults found on the phone; each is explained in the
[handoff](https://github.com/Drzet/razr2022_nuc/blob/0ddc7bea11debfcbc19d8a4697075128ef4b45fd/docs/handoffs/oneli-video-userspace.md). `V4L2VA_OWN_BUFFERS=0`
uses decoder-owned buffers, `V4L2VA_DUMP=<directory>` records decoder input and output.

## Build

On the phone, `phone-update --package-only` builds and installs the package.
On another Debian 13 ARM64 builder with network, prerequisites:
`build-essential git debhelper meson ninja-build pkgconf libva-dev libdrm-dev libgbm-dev`.
Run `bash tools/oneli-video/build-deb.sh /path/to/output`. The recipe checks out
the exact upstream source, checks/applies all eight patches, builds a binary
Debian package and writes SHA256SUMS. Inspect package contents for the
`v4l2_drv_video.so` and `msm_drv_video.so` symlink under the ARM64 multiarch dri
directory before installing. Installation is owner-controlled; this assignment
does not install or replace system libraries. If an existing MSM alias is
owned by another package, stop rather than overwrite it. Remove the package
through dpkg/apt to roll back; it creates no persistent browser settings.

## Test entry point

Use pre-generated owner-local clips no longer than eight seconds, starting
with 1920x1080 H.264 MP4 60 FPS yuv420p; include a second short GOP with B frames
to test reordering. Generate media on the build host, not the phone.
Tools: Python 3, FFmpeg/ffprobe, v4l-utils, vainfo. Run as desktop user, no root.
The owner checks the installed kernel/device state first. Battery guard requires
a readable battery temperature below 40 C at each stage; this is a deliberately
conservative project guard, not a calibrated phone safety policy.

`python3 tools/oneli-video/decode.py h264.mp4 h264-run`

Use `--direct-only` with a fresh output directory to check V4L2 before
installing the bridge. That result covers only the two direct runs.
The standard command also checks VA-API. Use a new directory each time.

Unique decoder discovery, software framehash, explicitly requested V4L2 decoder,
separate restart and VA-API forced hardware-frame output with NV12 download.
Compares ordered SHA-256 of every decoded frame after identical planar YUV
normalization; any missing or differing frame fails. CPU seconds and elapsed
FPS include hashing and readback, not pure hardware throughput. Explicit
decoder failure is not a software pass; direct logs must identify Iris node.
VA-API must log actual CAPTURE pictures. Short timeout and stop on first
failure. Inspect full logs for firmware initialization/EOS and compare to
kernel logs retained by owner independently. Do not proceed to other codecs
before H.264 passes. For VP9 use WebM, HEVC use MP4.

`python3 tools/oneli-video/browser.py h264.mp4 firefox-run --browser firefox`

`python3 tools/oneli-video/browser.py h264.mp4 vivaldi-run --browser vivaldi`

Each runs an isolated CPU and requested hardware profile, loopback-only test
page, frame callback RGB samples, dropped frames, media duration and bridge
log. Browser still runs with normal sandbox. Compare matched timestamps and
actual picture evidence; no automatic hardware success claim based on
advertised features or smooth playback. Browser build feature differences,
missing hardware logs, or unsupported contained codec are inconclusive/fail
rather than proof of acceleration. Separate profiles are discarded; installed
user data is not changed. See [Moonlight](moonlight.md).

Browser runs exit nonzero on a blocked stage, incomplete playback, missing
hardware trace, bridge activity in the CPU control or no paired samples.
A zero exit still requires visual/error review of the sampled frames.

## Other tools

| Tool | Use |
|---|---|
| `run-browser`, `compare-stills.py` | both browsers, chip against CPU, short result; where stills differ |
| `phone-update` | build and install the package, then repeat the FFmpeg and browser tests |
| `hevc-check` | HEVC Main, direct, reopened and VA-API, bit exact |
| `accept-iris2` | acceptance of the installed kernel: browser, Moonlight, no graphics faults |
| `kernel-warnings` | short count of kernel warnings and graphics faults since boot |
| `qualify-stream` | prepared streaming run, see [Moonlight](moonlight.md) |
| `followup-checks` | [three open questions](https://github.com/Drzet/razr2022_nuc/blob/0ddc7bea11debfcbc19d8a4697075128ef4b45fd/docs/notes/iris-followups-2026-12-22.md) |

## Offline checks

`python3 -m unittest tests.test_oneli_iris` tests the driver fixes, build checks
and report tools without a phone. Record of the first candidate, 21 December:


Debian 13 x86_64 host FFmpeg 7.1.6: raw Diting patches applied cleanly to the
connector-retrieved upstream files. Python syntax and shell syntax passed.
Actual software decode of generated one-second 1080p60 H.264 gave 60 hashes;
320x180 60 FPS HEVC and VP9 each gave 60 hashes. These are host-only CPU checks.
No usable Iris node, ARM64 toolchain, Meson or libva/libdrm/GBM headers in this
environment. ARM64 package compilation and browser end-to-end test are not
verified locally.
