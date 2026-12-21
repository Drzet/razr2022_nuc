# Oneli video userspace · offline candidate · 21 Dec 2026

Coordination pin 6eeaafbe423a302c176ed25b4f68e297a4dc7e03; development base
4e3f699b00348aa0357b84bcd2067dffb0230156. Claude head rechecked unchanged;
main ffad8f70ee368bf021071ad377225b9bd6dd4c69 has no overlap in owned paths.

Delivered [userspace kit](../../tools/oneli-video/README.md), pinned Diting
e6dca265/Sky1 6447ebb, two existing MIT patches plus Iris discovery,
8-bit profile limits and successful CAPTURE logging. No kernel edits,
firmware, global settings or deployment. Scoped ARM64 build workflow is
included; completion requires a retained package and digest, not workflow
presence. Diting patch hashes: 0001 89338d61d96b91968d480f52d54c8a40e36152bc0e439d052764527231393bb6;
0002 4554879810f13f6d0f4d6d0e7271ca12a7c1605a28dd766fab31d7e6e93ff158;
0003 6b12a4889bc10f620d29569e3791a44ca424079e1b59564b043e0fee3ce4aec6.

Offline: all three patches applied, Python/shell syntax verified, actual
FFmpeg 7.1.6 CPU decode on Debian 13 x86_64 produced 60/60 hashed frames
for 1080p60 H.264 and 180p60 HEVC/VP9. Native ARM64 compile and desktop
browser execution are not locally verified (toolchain and headers absent).

Owner entry: `python3 tools/oneli-video/decode.py h264.mp4 h264-run` after
Iris binding and owner package installation. Stop on non-bit-exact frames,
missing driver evidence, incomplete drain, temperature guard or timeout.
Separate browser command compares rendered samples and backend logs; later
Moonlight requires the paired host and runtime statistics. No hardware
results and no claim that smooth playback establishes decode acceleration.
