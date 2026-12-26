# Cameras in desktop apps, issue 36 · 25 December 2026

**Written and tested off the phone. No package was built for the phone, nothing ran on it. Astra reviews before the build.** Queue `68961ad7`, item 8. Branch `claude/camera-desktop` from `2144cdef`. No KWin backport, no kernel change.

| Part | File | Does |
|---|---|---|
| Holds | `tools/oneli-camera/oneli-camera-setup` | `libcamera DIR` holds its five packages. `rollback` removes only the holds it set itself |
| Ultrawide 1920x1080 | `tools/oneli-camera/0002-…`, `build-deb.sh` | libcamera's own commit `94d32fdc` from 0.6.0, unchanged. New version `0.4.0-7+oneli2` |
| `board-2.bin` | `tools/native-shell/deb-wifi-b` | `board on` diverts Debian's copy and releases the hold on `firmware-atheros`. New installations do it by themselves |
| One command for all three | `tools/oneli-camera/desktop-apps` | `build`, `go`, `back`, `status` from cat5. Refuses without a release |

## For Astra to decide

1. **Release of the build:** a file `tools/oneli-camera/desktop-apps.released` with the line `build NUMBER`. `desktop-apps build` prints the number. After the build it prints a second one, for the line `install NUMBER`.
2. **Where to build:** these packages were built by GitHub until now. The script builds on cat5 (Debian 13 ARM64). That needs a source entry in apt and once `sudo apt-get build-dep libcamera`, which installs many packages there. **Whether cat5 has them is not known.**
3. **Order with `margay1`:** `install-margay1` copies `oneli-camera-setup` from its own checkout to the phone. Merge this branch into `claude/margay` before its build, or the old script comes back. The merge has no conflicts, the margay1 recipe number does not change.
4. **Best before the RAM start of `margay1`:** only then the ultrawide shows a picture in the camera app and its new rotation can be judged. It works on in3.

## What was found on the way

- **Why the upgrade took 0.8.0:** our version is in no archive, so apt gives it priority 100, the same as backports, and there the higher version wins. The next build of ours has the same problem. The hold is needed for good. [Shown with stand-in packages and real apt]
- **apt drops a hold when it changes the package.** Exchanging the packages would have lost the owner's holds without a word. The script notes them before and sets them again, also after an interruption.
- **The old script could not exchange our own packages:** it looked for `+oneli1` in Debian's archive, for the rollback. Now the first original counts.
- **`board-2.bin`:** the path must be written as the package writes it, `/lib` or `/usr/lib`. dpkg compares letters. The script asks the package.
- **`board off` is refused** once the package has another file: without the diversion Wi-Fi would not start.

## Sizes

| Camera | Asked for | Before | Now |
|---|---|---|---|
| `hi1336` | 1920x1080 | 1912x1080, black in apps | **1920x1080, from the 2104x1560 mode** |
| `hi1336` | 2104x1560 | 2096x1560 | 2104x1560, from the 4208x3120 mode |
| `ov50a` | 2048x1080, 2048x1152 | 2040 wide | as asked, from the 4096x3072 mode |

Every other size on libcamera's list is as before: same mode, same size. The last two rows did not work before. **They now show only the middle of the picture**, because libcamera cuts and does not scale, and cost more processor time. Snapshot did not choose them on 25 December, it took 1920x1080.

## Proven here

| What | How |
|---|---|
| Mode choice | `test-sizes`: libcamera's real functions with the modes of our two drivers. Without the patch it gives the 1912x1080 that was measured. 5 wrong versions refused. `build-deb.sh` runs it again on Debian's source |
| Compiles | libcamera 0.4.0 with both patches, complete, x86 |
| Holds | `test-setup`: real apt and dpkg in a folder of its own, 17 cases, among them the phone as it is today. The script of `2144cdef` shows the fault of 25 December. 9 wrong versions noticed |
| Diversion | `test-wifi-board`: real dpkg, a real upgrade, then two starts with the unit's own command. 8 combinations of path, link or file, and ramdisk, 15 points each. Without the diversion the same upgrade stops Wi-Fi. 6 wrong versions noticed |
| `desktop-apps` | `test-desktop-apps`: 35 cases with a stand-in phone and build |

## Only assumed

- That Debian's `0.4.0-7` source takes the patch like upstream's 0.4.0. Debian's archive was not reachable here. The build stops if not.
- That Debian 13's apt and dpkg behave like those of Ubuntu 24.04 in the tests. One case covers an apt that keeps holds.
- That the unit on the phone is that of `deb-wifi-b`. It was first set up by hand on 20 December.
- That Snapshot shows the picture. The check on the phone proves the size and moving frames, the look decides.
- `hpbtfw21.tlv` needs nothing: the ramdisk copies ours at every start. Between an upgrade and the next start Debian's version lies there.

## On the phone, after both releases

`desktop-apps go`: camera app closed, desktop logged in, cable on cat5, guest Wi-Fi connected. No restart. It installs, sets the holds and the diversion, then takes the ultrawide at 1920x1080 for a minute. Then open the camera app and change to the ultrawide.

`desktop-apps back` brings back the packages of 22 December from cat5 and removes the diversion. The holds stay.

## Repeat the tests

```
tools/oneli-camera/test/test-setup; tools/oneli-camera/test/test-desktop-apps; tools/native-shell/test-wifi-board
tools/oneli-camera/test/test-sizes SOURCE     # libcamera v0.4.0 with both patches
```
