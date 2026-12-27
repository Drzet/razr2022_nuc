# Cameras

What makes the two rear cameras work in the desktop's apps: our build of libcamera, and the tools to install, measure and undo it. How good the pictures are and what comes next: [CAMERA](../../docs/CAMERA.md). The drivers are kernel patches in [patches/camera](../native-shell/patches/camera).

Commands run on `cat5`, phone on its USB cable, logged in, camera app closed. The kernel is never changed and `boot_a` is never written.

| Command | Does |
|---|---|
| `desktop-apps build` | builds libcamera 0.4.0 with our five patches as Debian packages. Needs a line in `desktop-apps.released` |
| `desktop-apps go` | installs them and looks at both cameras |
| `desktop-apps look`, `status` | does the exposure hold still, what is installed. Change nothing |
| `desktop-apps back` | the packages before again |
| `camera-quality go` | brightness, fixed focus, pictures of colours, by hand in daylight |
| `camera-quality off` | without these values |
| `green-trial/run` | the trial with a sixth patch against the checkerboard, `+oneli5`. `back` returns to `+oneli4` |

**While `+oneli5` is on the phone do not run `camera-quality go`:** it would put `+oneli4` back.

## Files

| File | For |
|---|---|
| `0001` to `0005` | the patches for libcamera. Changing one changes the build number that has to be released |
| `build-deb.sh`, `debian-folder` | the package build, in a Debian folder of its own on cat5. `debian-folder remove` deletes that folder |
| `oneli-camera` | on the phone: unprocessed pictures (`raw`), video with frame rate (`video`), `report` |
| `oneli-camera-setup` | on the phone: packages, holds, start of the drivers. `rollback` undoes it |
| `quality-shot` | on the phone: one picture with given brightness and lens position |
| `camcheck.py`, `rawview.py`, `check-green.py`, `exposure-steady` | judge a capture, turn unprocessed files into PNG, measure the checkerboard, judge the exposure |
| `camset` | one kernel build as a checked set. The kernel scripts use it, up to `margay2` and `margay3` |
| `test/` | tests with stand-ins, no phone needed |

Pictures never go to GitHub. **The main camera's stabiliser stays without power.**
