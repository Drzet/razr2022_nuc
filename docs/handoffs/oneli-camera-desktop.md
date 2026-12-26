# Next installed desktop: cover touch and both rear cameras · handoff · 24 December 2026

**Prepared and checked offline. Not built, nothing of it run on the phone.** Released conditionally by Astra at `1a53158`: one cat5 build after the inner display and fingerprint sessions, a short RAM test, then installation by the owner.

Branch `claude/touch-gpi-ring`, directory `tools/native-shell/optional/camera-desktop`. Release `7.3.0-rc6-dpdiag-iris3-cover3-camera3-touch4-g6ae444199945-dirty`.

## What is new against the tested image 08702ebd

| Change | Why |
|---|---|
| Main camera accepts another picture size while still powered (0003) | your condition. A second start within a second failed |
| **Inner camera is out of the device tree** | it does not answer, and a sensor that never binds hides the other two. Until now only the test scripts left it out. Its driver is built but nothing asks for it |
| **Lenses get power only while a position is set** | found while preparing. Both lens drivers stayed powered while open. libcamera opens every lens and keeps it, and PipeWire runs libcamera as long as the desktop runs. Lens supply and the I/O supply of all cameras would never have gone off |
| Video decoder loads before the camera receiver | browser and video tools expect it at `/dev/video0`. A module rule on the phone, no kernel change |

Everything else is the tested list. No changes to Hi1336 modes, voltages, inner display, fingerprint. The stabiliser stays off.

**For your decision:** the lens change goes beyond 0003. Without it "idle when unused" cannot be met while the desktop's media service runs [INFERRED from libcamera's source, not measured on the phone].

## Order on cat5

| Step | What it does | Flashes? |
|---|---|---|
| `build-desktop` | same steps as `build-both`, with this recipe. Checks all corrections in the compiled source and that earlier sets are intact | no |
| `desktop prepare` | records cover3, installs libcamera, v4l-utils and numpy, access rule, load order, modules | no |
| `desktop boot` | starts from RAM | no |
| `desktop check` | the short test below | no |
| `desktop keep` | only after a PASS in the same boot and with the same image. Flashes `boot_a`, starts, checks image, release, modules, health, packages, cameras, decoder and battery logs, writes `installed.image` and `installed.sha256` | **yes** |
| `desktop back` | returns to cover3 from any state, also from fastboot when nothing starts, then removes packages, rules and modules | only if needed |

Primary recovery is cover3: its verified copy in `rollback-…` on cat5 and its modules on the phone. Every step refuses if one of them is missing. The Iris2 set is not touched.

## The short test

About two minutes, about 90 frames in all. The existing battery limits run in the background.

1. **present:** both rear cameras are there without any script, the inner one is not, the decoder is `/dev/video0`, the desktop user sees both cameras.
2. **idle:** both sensors, both lenses and all camera supplies are off, with the desktop's media service running.
3. **reopen:** six starts of the main camera as the desktop user, 720p and 1080p in turn, no pause. Complete frames with content each time. It counts only if the sensor was still powered before at least three of the five restarts. Then the ultrawide once.
4. **idle** again, then **lens:** off while only open, on at a position, off afterwards.

Any new I2C, lens or cover fault, changed health or failed service ends it.

## Checked offline

| Check | Result |
|---|---|
| Patches | all 53 in order on 6ae44419 |
| Device tree against cover3 | only rear cameras and touch. The inner camera's pins 24, 101 and 121 are in no use |
| Settings against cover3 | release name, 9 for the cameras, 1 for touch |
| Emulator, real drivers | 10 scenarios with lock checking, among them rear cameras alone, both lenses with two users at once, mode change while powered |
| Phone test | simulated tools, 9 bad cases are refused |
| Installer | simulated phone, 30 steps and refusals, among them flash failure, a system that does not start, cover3 modules missing |
| **Not checked** | the build, everything on the phone |

**Correction to the camera handoff:** the emulator's earlier check of the main lens never ran, because it looked for the lens in the wrong list. The lens itself was tested on the phone. The check now counts the lenses against the device tree.

## Open, not part of this

Main camera colours and exposure, ultrawide 1080p in libcamera, autofocus, rotation, camera apps, long recordings, main test pattern. Most need only another libcamera package [INFERRED].

v4l-utils and python3-numpy stay installed with this system, for later diagnosis. `desktop back` removes them.
