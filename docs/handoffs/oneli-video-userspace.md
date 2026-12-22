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
for 1080p60 H.264 and 180p60 HEVC/VP9. Native ARM64 compile subsequently passed in scoped CI (see below); desktop
browser execution remains unverified.

Owner entry: `python3 tools/oneli-video/decode.py h264.mp4 h264-run` after
Iris binding and owner package installation. Stop on non-bit-exact frames,
missing driver evidence, incomplete drain, temperature guard or timeout.
Separate browser command compares rendered samples and backend logs; later
Moonlight requires the paired host and runtime statistics. No hardware
results and no claim that smooth playback establishes decode acceleration.

## Verified ARM64 delivery

Build input commit `b7f81742272995e3bd9f631bc089127cd0d9753a`; [run 50885658535](https://github.com/Drzet/razr2022_nuc/actions/runs/50885658535), job 157068479931, success. Debian trixie ARM64 container; GCC 14, Meson/Ninja, libva/libdrm/GBM development headers. Compiled and installed into package staging, not the handset. Package inspection and manifest validation passed. Independent connector download and extraction verified:

- [Artifact 17474292435](https://github.com/Drzet/razr2022_nuc/actions/runs/50885658535/artifacts/17474292435), archive SHA-256 `8ae7dad261b8b61398a3ed51fa54cf29a43ef5bafaa3772ce2c461ceed82ef8c` (156790 bytes); retained Library copy `libfile_be94a9f0f0948191a19cbf65fccf0c5c`.
- `libva-v4l2-stateful_0.1.0+oneli1_arm64.deb` (27908 bytes): `eb83c65b2f89edf39d5f1e75a8ddb04fcc24c485872b1e57e2b2b86da75619f1`.
- dbgsym package (128528 bytes): `24bac4dd07c7305e36bbb4d5c116e2f23bfdf8d780048b42fb7a437c1eb55dca`.
- Extracted driver is AArch64 ELF shared object, build ID `7044f3f92e41e68221331a464c9ae735b27256f3`; exported `__vaDriverInit_1_0`; `msm_drv_video.so` points to `v4l2_drv_video.so`. Package runtime dependencies libc6 >=2.28 and libgbm1 >=10.2~0. No functional hardware claim. The remaining external blocker is a working Iris decoder on Oneli plus owner-run playback; Moonlight assessment also requires the owner stream host.

## Astra integration review · 21 December 2026

Accepted for offline integration with [Iris](oneli-iris.md). The [kernel delivery](https://github.com/Drzet/razr2022_nuc/commit/c0b69acd676a9a539f42e1732a295a35eb37cca8) and [userspace delivery](https://github.com/Drzet/razr2022_nuc/commit/f6f86ebe70a3b02f5bbb5ba8a57863209047a1ac) shared Claude's 4e3f699b0034 base and had no overlapping files. Apply the combined branch once. No changes to the default kernel, driver binary, package or global browser settings.

Astra independently verified the Actions ZIP and both package digests above, ELF architecture, dependencies, VA entry point, MSM symlink and logging markers. The kernel names the sysfs device qcom-iris-decoder and reports Iris Decoder via QUERYCAP. On the x86-64 host, FFmpeg 7.1.6 decoded 120 frames of 1080p60 H.264 with B frames. All 120 frame hashes matched a separate raw YUV pass. The updated harness checks temperature before opening a decoder, filters discovery by sysfs, checks the selected FFmpeg node and distinguishes incomplete browser evidence. Both scripts stopped on missing battery telemetry on the host. These tests cover CPU and guard behavior only.

1. Keep Claude's reset trials separate. Follow the Iris handoff for the optional build, full modules, rollback and registration check.
2. With a short local clip as specified in the [kit](../../tools/oneli-video/README.md), run direct V4L2 first without requiring the VA package. Use a fresh directory and review the report and kernel logs.

   `python3 tools/oneli-video/decode.py h264.mp4 h264-direct --direct-only`

3. After successful direct and reopen results, check package conflicts, install the regular ARM64 package under owner control and run the full command with a new directory. Then collect Firefox and Vivaldi comparisons. The two processes exercise close and reopen. They do not prove an in-stream resolution change. Moonlight latency is a later manual measurement requiring a paired host.
