# Cameras and cover touch in one image · handoff · 24 December 2026

**The video session is done, all results: [note](../notes/oneli-camera-video-session-2026-12-24.md).**

## Third build and video session, released at e44fb168

`72d27be1` is accepted for touch, raw pictures of both rear cameras and the way back: [note](../notes/oneli-camera-touch2-session-2026-12-24.md). By the owner's decision none of that is repeated. The section after this one describes the second session and is history.

| | |
|---|---|
| Added to the build | [ultrawide power-off](../../tools/native-shell/optional/camera-touch/0002-hi1336-power-off-after-stream.patch) as patch 50. `build-both` confirms all three fixes in the compiled source and in the log, and checks that both earlier sets are intact |
| Release | `7.3.0-rc6-dpdiag-iris3-cover3-camera3-touch3-g6ae444199945-dirty`, own modules, `camera-touch3.set`, results in `~/oneli/private/camera-touch3` |
| Packages | `build-both` downloads artifact 17563782590 and checks it against `be391b18…`. `prepare` simulates the installation on the phone before any restart. `video` installs, `back` rolls back |
| Session | `prepare`, `boot`, `video`, `back` |
| Video | `trial rear`: sensors, ultrawide 720p, main 720p, then the first one that passed at 1080p. Eight content frames, then 600 frames for 20 s, all frames and at least 29 fps |
| Earlier results | not required and not written as passed in this boot |
| Batteries | read every 5 s during each capture. Ends at 45 °C, when the flip battery charges, or after two missing readings in a row. Peaks are in the output. No step for the owner |
| Not run | touch, dock, wake, raw, pattern, quick starts, focus, decoder clip. `back` still checks that the decoder is registered |

**The main camera has no helper in this libcamera**, it was packed before that driver existed. It works with general values: exposure control in rougher terms, black level estimated. Its colours and brightness say nothing about the sensor. libcamera reports this as a warning, which the check now tells apart from an error.

**First run on the phone, 17:40, was stopped by the checker, not by the cameras.** Image `08702ebd`. Two mistakes in the check, both seen in libcamera's source: it colours its log also in files, so the warning above was not recognised, and without a helper it starts with the black level at its maximum, so the main camera's first frames are black. Now colours are removed, and the eight content frames are the last of twelve. No timed run had started. The image is unchanged, `session video` copies the corrected tools and is repeated in the same boot.

**Second run, 17:55, same boot.** Ultrawide 720p PASS: 600 frames, 30.01 fps, CPU 61 % of one core. Main 720p delivered 600 frames at 30.00 fps with 51 %, but was rejected for an error at libcamera's start. Ultrawide 1080p refused before any frame. Batteries at most 33.9 °C. Causes, read in the code:

- **Main:** the driver refuses a mode change during the second in which the sensor stays powered after a stream. Fix for a later build: [0003](../../tools/native-shell/optional/camera-touch/0003-ov50a-mode-change-while-powered.patch), compiles, not in `options.sh`. For this session the test waits two seconds between captures. No power setting is overridden.
- **Ultrawide 1080p:** libcamera takes the smallest sensor mode that is large enough and needs 4 pixels of margin on each side. The 1920x1080 mode has none, so at most 1912x1080 comes out. The main camera's 2048x1152 mode is large enough, so 1080p is now done with it. For the ultrawide a later driver would have to leave out this mode.

`session video main` repeats only the main camera, 720p and then 1080p. Output in `video-main.txt`.

**After each timed run** a short extra capture saves one settled picture. It decides nothing.

**Checked offline:** all 50 patches in order, the ultrawide driver compiles, video test and session against simulated tools. **Not checked:** the build, and libcamera with the real sensors.

---

## Second build and session, released at 04b44e62

`8074bdac` is done: [touch](../notes/oneli-touch-session-2026-12-24.md), [cameras](../notes/oneli-camera-session-2026-12-24.md). Below the line is its original handoff. This is what replaces it, on `claude/touch-gpi-ring`:

| | |
|---|---|
| Added to the build | [I2C DMA fix](../../tools/native-shell/optional/cover-touch/0002-dma-gpi-retire-read-commands.patch) and [5 ms lens wait](../../tools/native-shell/optional/camera-touch/0001-ak7375-wait-after-waking.patch), after all other patches. `build-both` confirms both in the compiled source and in the log |
| Release | `7.3.0-rc6-dpdiag-iris3-cover3-camera3-touch2-g6ae444199945-dirty`, own modules, `camera-touch2.set`, results in `~/oneli/private/camera-touch2`. `build-both` checks that the first set is still intact |
| Inner camera | driver not loaded, not probed, no captures. Compiled, because the configuration stays as it was |
| Touch gate | five taps, then 40 taps and at least 120 reports (about six rounds of the ring), screen timeout, double tap, two dock connections with a tap each. The kernel log since boot must be free of bus and cover faults. The owner confirms both pictures. Without all of that `session camera` refuses |
| Main | picture, pattern, repeats, full size, focus. The summary counts the lens errors, 39 before |
| Ultrawide | pictures, 20 starts with the lens still, 20 with it moving, then focus. A failed start is counted and the test goes on |
| New stop | any new I2C DMA or cover fault during the pictures |
| Batteries | the existing automatic limits only, 40 °C at the start and 45 °C. The flip gauge reading and both logs are checked by `session camera` before a camera driver is loaded, not as a step of its own: the owner wants no extra thermal steps |
| Way back | waits up to 5 minutes for Wi-Fi. Only network and `/etc` differences can be accepted, with `session back accept`, and the result line names them. The printing service's own list is no longer compared |

**Checked offline:** all 49 patches in order on 6ae44419, both changed drivers compile, camera test and whole session against a simulated phone (`tools/oneli-camera/test/test-trial.sh`, `tools/native-shell/optional/camera-touch/test/test-session.sh`). **Not checked:** the build on cat5 and everything on the phone.

**If the cover loses a picture once and recovers**, as on 24 December, this session ends without cameras. That is the release's condition.

---

**One RAM image for the touch2 checks and the first camera session. Prepared and checked offline, not built, nothing run on the phone.** The owner asked for one build on 24 December, 13:12. `NEXT_TASKS` at `e9625969` releases touch2 alone. **The camera part and this combined session need Astra's release.**

| | |
|---|---|
| Branch | `claude/camera-touch` = `astra/cover3-integration` `e9625969` + `claude/touch2-checks` `be2d0026` + one new directory, `tools/native-shell/optional/camera-touch` |
| Content | iris3-cover3, the 18 camera patches, the cover touch patch. No driver changed |
| Release | `7.3.0-rc6-dpdiag-iris3-cover3-camera3-touch-g6ae444199945-dirty`, modules in a directory of its own |
| Built on | cat5, usual tree. Not on the phone: the hold on sustained builds there is not affected |

## For Astra

1. **Decide:** release this session in place of the touch2 trial and a separate camera trial? One RAM start instead of two. The price: if the image does not start at all, it is open which part is at fault. The touch2 build at `be2d0026` stays unchanged as the fallback for exactly that case.
2. The parts stay separate while running. The camera drivers are blocked until `session camera`, and `session boot` stops if one is loaded. Touch, screen timeout and dock are finished first.
3. **The dock is used with a camera kernel here.** The old ban was for the cover2 kernel without the black screen fix. This one has it, and the cameras are off at that time.
4. Camera conditions unchanged: BOB 3.320 V, no stabiliser, batteries below 40 °C at the start and 45 °C as the end, stop on a restart or regression. Step 5 of the camera runbook (libcamera, sustained) is not part of this and stays on hold.

## Checked offline

| Check | Result |
|---|---|
| Patches | all 47 apply in order on 6ae44419 |
| Settings against cover3 | release name, 9 for the cameras, 1 for touch |
| Device tree against cover3 | only camera and touch nodes. The four touch pins (48, 49, 85, 126) belong to nothing else |
| Compile, arm64 | device tree, touch, camera sensors, lenses, receiver, power chip, camera clocks |
| `session` | dry run with a simulated phone, all steps and eight stop cases |
| **Not checked** | `build-both` on cat5, the complete image, everything on the phone |

## Session on cat5

`build-both` first. Then `session prepare`, `boot`, `touch`, `result`, `camera`, `back`. Each step names the next one and stops with a reason. `boot_a` is compared before and after and never written. Results are kept in `~/oneli/private/camera-touch`. Pictures stay private.

After a restart by itself, or a STOP during `camera`: `session back`. It compares the installed system with the record made in `prepare`, then removes tools and modules.
