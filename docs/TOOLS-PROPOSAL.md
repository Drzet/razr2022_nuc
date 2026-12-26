# Old tools: what can go · proposal of 26 December 2026, nothing is deleted

For Astra. This file goes when it is answered.

## Today: 49 files, about 3412 lines

Nothing that is in use names them. **Tried on a copy:** all of them deleted, together with `native-build`. Recipe and camera number stayed the same. The tests of `margay2` and `margay3` (build, run, checks), sound, clock, fold line, decoder and recovery passed as before. Not run here, for lack of tools or because of root: `test-late`, `test-fold`, and the camera tests.

| What | Why |
|---|---|
| `tools/native-shell/__pycache__` | compiled Python, committed by mistake |
| `tools/power`, `tools/qemu-real-placement`, `tools/selector-replay` | October and the first starts |
| `linux-part`, `linux-part2` | **dangerous:** they write the partition layouts that the bootloader refused |
| `deb-usb3-hotplug`, `deb-dp-hotplug`, `deb-desktop`, `deb-bt` | replaced, the first one breaks the dock |
| `dock-diag`, `repack-file`, `diag/` | the start loops of December, repaired |
| `optional/adsp-probe` | passed, its driver work is in `sound` |
| `camera/camcmp.py`, `dtbocam.py`, `lpvendor.py`, `rails.py` | read facts out of the stock files once, the facts are in `HARDWARE` |
| `patches/` 0002, 0003, 0004, 0006, 0007, 0009 | already in the base `6ae44419` |
| `patches/` 0015, 0016, 0017, 0025, 0029, 0034, `camera/0019`, `optional/0036` | tried or replaced, in no recipe |

## After the camera run

`optional/native-build`, building on the phone. The camera tests still name it. With it some old scripts in `tools/oneli-camera`: `build-set`, `check-set`, `compare-desktop`, `preserve-cover2`, `native-build`, `make-image`. Not looked at closely, the folder is locked.

## After the next kernel is installed, built from a commit

`in2`, `in3`, `margay1`, `margay2`, and the patch folders below them. **First move what is still used from there:** `in3/common.sh` (by `try-sound`), `margay1/login-quiet`, `margay2/checks` and `margay2/late-start` (by the `margay3` scripts). `margay3` stays as long as it is the way back.

## Stays

`fingerprint`, `fold`, `sensors`, `oneli-video`, `optional/sound`, `rtc`, `monitoring`, `votes`, `clean-branch`, the start program, and the `deb-…` scripts that [BUILD](BUILD.md) names.
