# Camera on iris3-cover3 · 24 December

Use main 92165310 and this branch's camera commit. The recipe requires the CTL cleanup, 10 desktop and 18 camera patches, and a verified iris3-cover3 manifest from cat5. Target iris3-cover3-camera3. Use a separate work directory (~/camera-build-cover3), clone, input archive and export directory. Save fresh recovery evidence for cover3. No sustained build is released here.

## Preserve the completed cover2 build

Keep ~/camera-build, its source checkout, inputs, recovery, records and objects intact. Do not resume, clean or reuse it. Run tools/oneli-camera/preserve-cover2 from this branch with the original work directory and a new private destination. It copies the finished set and evidence before checking the copy with pinned historical tools. It never calls the compiler or changes the original state. A pass only qualifies the historical comparison. The old image lacks the display fix.

## Archived instructions for cover2 only

# Camera desktop kernel · build on Oneli · contract for package T

**Build-ready, offline checked, not compiled in full.** This is the workload for the supervised thermal run. T owns the supervisor and all temperature limits. This file says how to drive the build. It reads no temperature itself.

| Pinned | |
|---|---|
| Camera commit | `78f16fee78e22a82f9c0144489db627c664db2af` on `claude/oneli-camera` |
| Base | `74a0e8e8f0848851303a187f4bee09b98ed826fa` (main with Iris3-cover2) |
| Kernel | Drzet/linux `6ae444199945`, 18 default + 27 optional patches |
| Result | release `7.3.0-rc6-dpdiag-iris3-cover2-camera3-g6ae444199945-dirty` |

## 24 December: finished build, second look without compiling

T's [report](https://github.com/Drzet/razr2022_nuc/blob/0cea1c28/docs/handoffs/oneli-native-build.md): the build at `78f16fee` compiled completely (image `eded5664`, 408 modules). `compare-desktop` stopped at `CONFIG_PAHOLE_HAS_LANG_EXCLUDE`.

| Point | |
|---|---|
| Rule | `CONFIG_PAHOLE_*` may differ **only while BTF and Rust are off in both images**. It records the version of a tool that is then not used. Every other setting stays exact |
| New | `native-build recheck WORK`, from tools `393999491183f5adf433727da1352803fd8581f2`. It runs all checks on the finished files, compiles nothing, and refuses if patches, options or `make-image` differ from those of the build. After a pass `export` works and adds `checked.txt` |
| Also new | One run names **all** differences instead of only the first |

On the phone, as the desktop user:

```bash
C=~/camera-clone; git -C $C fetch -q https://github.com/Drzet/razr2022_nuc claude/oneli-camera && git -C $C -c advice.detachedHead=false checkout -q 393999491183f5adf433727da1352803fd8581f2 && $C/tools/oneli-camera/native-build recheck ~/camera-build
```

**This set is for the camera session only, without monitor.** Since 24 December, 00:29, Iris3-cover3 is installed. Its [fix](oneli-cover-display.md) for two black screens is not in this kernel. The fault needs cover and monitor together, and the session runs on the cat5 cable. **The next camera build must start from cover3.** I have not moved the recipe yet, because then this finished set could no longer be rechecked. `recovery check` compares with cover2 and will report a change since the owner's installation. That is expected.

## Change of 23 December, 23:00: init and C library

Answer to section 5 of [T's report](https://github.com/Drzet/razr2022_nuc/blob/0fd3f7e7/docs/handoffs/oneli-native-build.md). T's cause is right. **The phone now compiles only the kernel and its modules. Every other file of the ramdisk, init included, is copied from the installed image `c67bb9ad`, whose SHA-256 is checked first.**

| Point | |
|---|---|
| Init | Is the installed, running binary itself, so it is byte-identical. T's report shows that cat5's compile of `init.c` equals it. Init source and PID 1 correction are still checked |
| Checks | None relaxed. Init, firmware and the whole ramdisk are still compared after the build |
| Why not assemble on cat5, as T proposed | It would have failed as well. BusyBox contains its **build time**, so a fresh one never equals the installed one. That was a second fault in my recipe, and it would only have shown after the whole compile |
| How | The shared `build-lynx.sh` runs unchanged up to its line `== dropbear`. Then `make-image` replaces the modules in the installed ramdisk, writes it with the kernel's own `gen_init_cpio` and `pack-v4.py`, and reads the result back. If the shared script ever changes at that line, the recipe stops |
| Early test | `check` takes the installed ramdisk apart and rebuilds it. That must work without a difference before any heat is made |

**For T:** set the camera commit to the one above and move the phone's clone to it. `~/camera-build` stays: inputs and downloads need not be repeated. Commands, states and exit codes are unchanged. `wififw` is no longer asked for. **For Astra:** please confirm that init may be taken from the installed image instead of being compiled again.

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

- **Load profile:** short setup, then a long phase with all `JOBS` busy, then linking on one core with high memory use. The ramdisk takes seconds. How long it takes on this phone is not known.
- **After a resume** the files touched by the 45 patches are compiled again. That is expected.
- **Not tested on the phone:** freeze and thaw, and the real compile. Stop, resume and refusal after a restart were tested with a stand-in compiler.

## After the build

`build` ends with these checks and fails if one does not hold:

1. Image, kernel, module archive and stamp belong together. All camera modules present, none in the ramdisk.
2. Init and firmware byte-identical to the installed `c67bb9ad`.
3. `compare-desktop`: settings, device tree, ramdisk and module list differ from the installed image **only** by the cameras. Cover, decoder, flip battery bus and board sensors must be unchanged.
4. Iris module archive check from main.

As root: `native-build recovery $W check` must print `PASS`. As the user: `native-build export $W ~/camera3-set`, then copy that directory to cat5 for the [camera runbook](../../tools/oneli-camera/README.md).

**Recovery set.** The build runs without root rights in `$W` only. It writes neither `boot_a` nor `/lib/modules`, installs nothing and has its own release name. `recovery` proves both unchanged.
