# Cameras and cover touch in one image · handoff · 24 December 2026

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
