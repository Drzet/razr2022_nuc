# Camera desktop kernel · build on Oneli · contract for package T

**Build-ready, offline checked, not compiled in full.** This is the workload for the supervised thermal run. T owns the supervisor and all temperature limits. This file says how to drive the build. It reads no temperature itself.

| Pinned | |
|---|---|
| Camera commit | `fdccd8574366b22bc02fcfc4cc1701eb97320762` on `claude/oneli-camera` |
| Base | `74a0e8e8f0848851303a187f4bee09b98ed826fa` (main with Iris3-cover2) |
| Kernel | Drzet/linux `6ae444199945`, 18 default + 27 optional patches |
| Result | release `7.3.0-rc6-dpdiag-iris3-cover2-camera3-g6ae444199945-dirty` |

## Before the heavy part

On **cat5**, in a checkout of the camera commit. The archive holds private inputs, never publish it:

```bash
tools/oneli-camera/native-build bundle ~/oneli/private/camera-in.tar
```

On **Oneli**, as the ordinary desktop user, in a clone of the repository at the camera commit. `W` needs 20 GB free:

```bash
W=~/camera-build; N=tools/oneli-camera/native-build
$N unpack $W ~/camera-in.tar && $N fetch $W && $N check $W
```

`check` changes nothing and ends with `READY`. If packages are missing, it prints the exact `apt-get` line for the owner. Then once as root: `$N recovery $W save`.

**Native packages needed:** gcc libc6-dev binutils make lz4 bzip2 zstd kmod python3 curl git bc bison flex libssl-dev libelf-dev cpio perl. All from Debian 13. Nothing else was found to be needed: no pahole, Rust, module signing or plugins in this configuration. The build itself can neither install packages nor use sudo.

## The heavy part

```bash
JOBS=4 tools/oneli-camera/native-build build $W            # foreground, all children in one group
tools/oneli-camera/native-build build $W --resume         # after a stop
```

| T wants to | How |
|---|---|
| Start it | One systemd unit with the user set (`--uid`). It refuses to run as root |
| Set the load | `JOBS` at the start (default 2). During the run: CPUQuota or AllowedCPUs of the unit |
| Pause | `systemctl freeze` and `thaw` of the unit |
| Stop | SIGTERM, or `systemctl stop`. All compilers end, status 20, finished objects are kept |
| Continue | `--resume`, only while the phone has not restarted. Afterwards it refuses, because the last files may be damaged. Then delete `$W/build` and start again |
| Read the state | `$W/state`: `running`, `stopped`, `failed` or `done`, and the time. Log: `$W/build/*/build.log` |
| Tell success | Status 0 and `RESULT: PASS`. Status 20 is a stop. Anything else is a failed build, not a thermal result |

- **Load profile:** short setup, then a long phase with all `JOBS` busy, then linking on one core with high memory use. How long it takes on this phone is not known.
- **After a resume** the files touched by the 45 patches are compiled again. That is expected.
- **Not tested on the phone:** freeze and thaw, and the real compile. Stop, resume and refusal after a restart were tested with a stand-in compiler.

## After the build

`build` ends with these checks and fails if one does not hold:

1. Image, kernel, module archive and stamp belong together. All camera modules present, none in the ramdisk.
2. Init and firmware byte-identical to the installed `c67bb9ad`. The init part is checked **before** the long compile. If the phone's compiler differs from cat5's, it stops there. Report that, do not work around it.
3. `compare-desktop`: settings, device tree, ramdisk and module list differ from the installed image **only** by the cameras. Cover, decoder, flip battery bus and board sensors must be unchanged.
4. Iris module archive check from main.

As root: `native-build recovery $W check` must print `PASS`. As the user: `native-build export $W ~/camera3-set`, then copy that directory to cat5 for the [camera runbook](../../tools/oneli-camera/README.md).

**Recovery set.** The build runs without root rights in `$W` only. It writes neither `boot_a` nor `/lib/modules`, installs nothing and has its own release name. `recovery` proves both unchanged.
