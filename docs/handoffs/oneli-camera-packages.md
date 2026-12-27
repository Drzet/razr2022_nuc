# Camera packages in a Debian folder of their own · for the coordinator's review · 26 December 2026

Branch `claude/camera-packages`, from `astra/one-run` `d3ca1272`. Queue `856d0ad1`, task C. Offline only: **nothing ran on cat5 or the phone, nothing released.**

**Release needed:** `tools/oneli-camera/desktop-apps.released` still names the old build. The new number is `1b208f5aca36b7e0b2e017f63f0f6a1ddd7825cdcb4d614c63d3db7af071aa72`, for the lines `build` and `install-build`.

## What changes

| File | Does |
|---|---|
| `tools/oneli-camera/debian-folder` (new) | Debian 13 in `~/oneli/camera/debian13`, libcamera is built inside it. `tool`, `build OUT`, `remove` |
| `desktop-apps build` | builds there and no longer in cat5's system. `go`, `back`, `status` unchanged |
| `build-deb.sh` | one comment. Patches and package version unchanged |

- **On cat5 only debootstrap is installed**, after a question, with at most `wget`, `distro-info` and `distro-info-data`. If apt wanted to change, upgrade or remove anything else, it stops.
- Debian's signature is required. The build runs as an ordinary user inside the folder, no service can start there.
- Mounts live only in the build's own mount namespace. Deleting cannot follow them into cat5's system.
- It stops if a Raspberry Pi package is in the folder, or if a finished package would need one.
- The folder stays for later builds and is brought up to date each time. It needs sudo and 8 GB free.

## Please note

**`one-run` still offers the old way.** If the package build fails, it asks to install the build tools into cat5's own system (`sources()`, `apt-get build-dep`). I did not change it, since that run is done. Do not use this part again, or delete it.

## Proven here

- **The whole chain, for real, on a PC with Ubuntu 25.04 in place of Debian 13** (it has libcamera 0.4.0, too): signature checked, folder made, build tools installed, both patches applied, `test-sizes` passed, 8 packages `+oneli2` compiled. A second build used the same folder. The number of mounts outside stayed the same, `remove` left nothing. Folder: 2.3 GB.
- **`test-debian-folder`:** 28 cases with stand-ins, every path inside one test folder, refuses to run as root. 12 sabotaged versions of the tool were noticed, tried by hand.
- **`test-desktop-apps`:** adapted, three new cases.

## Only assumed

- Debian's own source `0.4.0-7` takes both patches. Debian's servers are not reachable from here. The build stops if not.
- cat5 finds `debootstrap` and Debian's keys, and its disk is mounted normally. Each is checked, with its own message.
- How long it takes on cat5 is not known.

## On cat5, after the release

```
tools/oneli-camera/desktop-apps build     # asks once about debootstrap, touches no phone
tools/oneli-camera/desktop-apps go        # phone, as before
```

`tools/oneli-camera/debian-folder remove` takes the folder away again.

## Repeat the tests

```
tools/oneli-camera/test/test-debian-folder; tools/oneli-camera/test/test-desktop-apps
tools/oneli-camera/test/test-debian-folder-real DIR     # PC with sudo and debootstrap, downloads and compiles for real
```
