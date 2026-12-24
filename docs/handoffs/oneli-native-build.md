# Cover3 supervisor · 24 December · locked

Camera 16b24740 on astra/cover3-camera. The old release does not transfer. Keep the original camera-build directory and supervisor records. Follow the [preservation instructions](https://github.com/Drzet/razr2022_nuc/blob/16b24740/docs/handoffs/oneli-camera-native-build.md) first. For later setup use camera-clone-cover3, camera-in-cover3.tar and a new camera-build-cover3 directory. Save fresh recovery data. No new compile or handset operation was performed for this review.

## Main battery investigation

The last recorded build finished at 23:48. The 18% observation was at 00:31, 43 minutes later. The supervisor checks qcom-battmgr-bat/capacity at preflight and while running or suspended. The previous cache lasted 60 seconds. Natural exit reached the ended row before the stop decision. The build CSV omitted capacity, the flip log has flip_pct only and the heat log has no main percentage. Neither the percentage at exit nor a crossing time can be reconstructed from these records. If available, compare timestamped UPower history for the main battery with the run's local times and boot ID. Keep the original history. Do not substitute the combined percentage.

The updated reader polls every 10 seconds and refreshes on observed exit. The CSV stores main_pct and sample age, including on stop. Invalid readings pause the job. The report distinguishes missing history. The threshold remains strictly below 30%. This controls a running build only. The test suite exercises 30%, 29%, invalid values, refresh, a final reading and legacy CSV. Hardware confirmation is outstanding.

### Offline preservation on the phone

From the integration checkout, as the desktop user, with a new private destination, run once.

```bash
tools/oneli-camera/preserve-cover2 ~/camera-build ~/private-eded5664
```

The copy includes the original manifests, image, modules, checksums, recovery record, build log, configuration and pinned verifier. It excludes intermediate objects, which remain in the original directory. Retain both. To repeat verification offline use `~/private-eded5664/verify`. Keep these private. The original recheck passed according to Thermal at 00:41. No second physical copy was available to the coordinator.

### Host checks

Run `python3 tools/native-shell/optional/native-build/test_build.py` from the repository root. The branch also passed shell and Python syntax checks, cover3 option selection, rejection of stale cover2 options and a damaged module stamp. No ARM64 compile, VM run or phone operation in this integration.

## Historical cover2 evidence and commands · superseded

# Kernel build on Oneli as a supervised thermal test (T) · 23 December 2026

**Released for the full build: up to 8 jobs and 600 minutes, the owner's decision of 23 December 22:59.** The rehearsal passed on the phone at 22:33. Camera solved the init difference in `78f16fee`, Astra accepted it and said to proceed. All limits in section 2 stay as they are. The result will be Camera's next desktop kernel, release `…-iris3-cover2-camera3-…`.

- Branch `claude/native-build` from main `74a0e8e8`. Files: `tools/native-shell/optional/native-build/`. No shared or Camera file is changed.
- Division of work: [Camera's native-build](https://github.com/Drzet/razr2022_nuc/blob/claude/oneli-camera/docs/handoffs/oneli-camera-native-build.md) at `78f16fee` builds and checks the kernel. `oneli-build` decides when it may run and records what happens.

## 1. For Astra: the release

`release.json` holds the lock. To open it, commit `"released": true` with `max_jobs` and `max_minutes`. It is valid for one camera commit only.

| Stage | Limits | Then review |
|---|---|---|
| 1 | 2 jobs, 10 min | temperatures level off, no suspension |
| 2 | 4 jobs, 20 min | same, and memory |
| 3 | the setting that held, up to 600 min | finishes the kernel |

Minutes count work, not suspension. Each stage goes on with the objects of the one before. **Evidence for the review:** section 4 of the [monitoring handoff](oneli-monitoring.md). The stages are my proposal.

## 2. What it does

| Reading | Suspend at | Goes on at | Ends the run at |
|---|---|---|---|
| **Flip battery** | **43 °C** | **41 °C** | 45 °C |
| Main battery | 42 °C | 40 °C | 45 °C |
| Surface estimate, chip | recorded only | | |
| Flip battery charging | | | at once |
| Any reading missing, faulty or older than 25 s | at once | when back | after 30 min |
| Memory | under 700 MB, or tasks stalled 20 % of the time | 1200 MB, 5 % | third time in an hour |
| Main battery level | | | under 30 % |

- It goes on only after **2 minutes** without any complaint. More than 10 suspensions in an hour end the run. 45 °C is the project's stop value, the flip battery's 43 °C is the owner's, the rest is my choice.
- **Owner's decision, 23 December 23:07, for Astra to know:** the surface estimate no longer stops anything, because it is a formula and not a measurement. This departs from the project's 45 °C surface stop. The chip suspension at 90 °C went with it: the hardware slows the chip at about 95 °C, Linux shuts down at 110 °C. **Correction, 24 December:** I had told the owner that the surface estimate suspended the first run. The records say it was the chip, at 94.3 °C. The estimate reached 42.3 °C at most and only delayed the continuation.
- "Ends" is a clean stop. `start` goes on later. After a restart of the phone Camera's rule is a fresh build.
- Battery and surface values come from the two installed logs, so the gauge keeps one reader. They are up to 10 s old. The chip is read every 2 s.
- **If the supervisor dies or hangs, systemd ends the build,** within 2 s and about 30 s.
- Records: one line every 10 s with temperatures, real and requested clocks, cores used, memory, pressure, objects and build phase, plus every event with its time. `report` sums them up.

**Isolation.** The compiler runs as the desktop user without network, devices, sudo or system bus. It can write only to the work directory and the clone, and the rest of the home directory is hidden. It has low priority against the desktop and a memory limit. Nothing is enabled: the units vanish with a restart. No command flashes, installs or restarts anything. After each run Camera's `recovery check` compares `boot_a` and all installed modules.

## 3. Evidence

| Check | Result |
|---|---|
| Decisions and log formats of the installed loggers | 18 host tests pass |
| Real systemd and control groups in a virtual machine, Camera's real `native-build`, small C project instead of the kernel | all pass, see below |
| `send-to-phone`, Camera's `unpack`, `setup` | pass with stand-in files |

In the virtual machine (x86, systemd 255): suspended in 8 ms, then no CPU time and no new object. Goes on after cooling. Stop and restart kept 12 of 12 objects. A cut-off object after a killed supervisor was made again, and the finished program was correct. Memory exhaustion ended the job, not the system. Nine attempts to leave the isolation were refused.

**Found by these tests and fixed:** the job waited for the supervisor and the supervisor for the job. A job at its memory limit was suspended and resumed forever.

**On the phone:** the rehearsal passed, see section 5. **Not tested:** the real kernel under this supervisor.

**For Camera:** after a kill without end signal in the same boot, your `--resume` would trust a cut-off object. The supervisor removes those first. No change needed for this run.

## 4. Owner procedure

**A. cat5, phone on cat5 USB.** Copies the kit into zet's home. The archive holds private inputs.

```
cd ~/oneli/razr2022_nuc && git fetch -q origin claude/oneli-camera claude/native-build && { [ -d ~/oneli/native-src ] || git worktree add --detach ~/oneli/native-src origin/claude/native-build; } && git -C ~/oneli/native-src checkout -q --detach origin/claude/native-build && sudo ip link set usb0 up && sudo ip addr replace 172.16.42.2/24 dev usb0 && ~/oneli/native-src/tools/native-shell/optional/native-build/send-to-phone
```

**B. Dock.** Close all SSH sessions over USB, then plug into the dock. All further steps run in a terminal on the phone's desktop.

```
cd ~ && N=~/camera-clone/tools/oneli-camera/native-build && $N unpack ~/camera-build ~/camera-in.tar && GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=pack.threads GIT_CONFIG_VALUE_0=1 $N fetch ~/camera-build; $N check ~/camera-build
```

If packages are missing, `check` prints the `apt-get` line. Run it with sudo, but **answer no if apt wants to upgrade or remove anything**, and paste that. Repeat `$N check ~/camera-build` until it says `READY`.

**C. Set up and rehearse.** Takes about 4 minutes. It feeds in false readings and must suspend an idle job each time.

```
sudo ~/camera-clone/tools/oneli-camera/native-build recovery ~/camera-build save && sudo ~/oneli-tool/oneli-build setup ~/camera-build ~/camera-clone && sudo ~/oneli-tool/oneli-build rehearse; sudo ~/oneli-tool/oneli-build check
```

Paste the output. Expected: `RESULT: PASS`, then `phone is ready, waiting for the release`. **Stop here until Astra releases.**

**D. After a release.** On cat5 repeat step A with `send-to-phone --tool` at the end. Then in the dock, with Astra's numbers:

```
sudo ~/oneli-tool/oneli-build start --jobs 2 --minutes 10
```

| Want | Command, each with `sudo ~/oneli-tool/oneli-build` |
|---|---|
| See how it goes | `status` |
| Suspend, go on | `pause`, `continue` |
| Stop, go on later | `stop`, then `start` with the same or another number of jobs |
| Paste for the review | `report` |

**Stay near the phone.** The logs warn on the desktop as before. If the case feels too hot, run `stop`, whatever the numbers say.

**E. When `status` says `built`:** follow "After the build" in Camera's document. Nothing is installed.

**Clean up:** `sudo ~/oneli-tool/oneli-build remove`, then delete `~/camera-build`, `~/camera-clone`, `~/camera-in.tar` and `~/oneli-tool`.

## 5. First steps on the phone · 23 December, 22:28

Kit sent, inputs unpacked, sources fetched, packages complete. **Camera's `check` stops at the init comparison, so a real build is blocked. Decision needed from Camera and Astra.**

| | Phone | cat5 |
|---|---|---|
| Compiled `init` (same source, blob c14c1cfd) | `e8cf4d53…` | `2126bf59…`, equal to the installed image |
| gcc-14, libgcc-14-dev, binutils | 14.2.0-19, 14.2.0-19, 2.44-3 | the same |
| **libc6, libc6-dev** | **2.41-12+deb13u5** (Debian) | **2.41-12+rpt2+deb13u6** (Raspberry Pi's own build) |

- **Cause:** only the C library differs. `init` is linked statically, so part of it is inside. An ordinary Debian update will not make them equal, because the phone does not get Raspberry Pi's build.
- **It reaches further than `init`:** busybox is static too, and the ramdisk carries the build machine's `libc.so.6` and loader. The final ramdisk comparison would stop as well.
- **Kernel and modules do not link against the C library**, and the compiler is the same.
- **Proposal:** the phone compiles kernel and modules, cat5 makes the ramdisk and the image from them. The init and ramdisk checks then stay exactly as strict. This needs a change in Camera's `native-build`. Do not replace the C library of the running desktop, and do not relax the check.

Also: `native-build bundle` demands `~/oneli/wififw`, which cat5 does not have and the shared build treats as optional. An empty directory was made on cat5.

**Rehearsal on the phone, in the dock, 22:33: PASS, 14 of 14 steps.** Suspended 2 to 4 s after a false hot or empty reading, 26 s after the readings stopped. Job ended 2 s after the supervisor was killed and 30 s after it hung. Recovery record saved, `boot_a` is `c67bb9ad`.

**For the review: there is little room before the limits.** Real readings then, with no build running:

| | Before | After 4 minutes | Goes on at | Suspends at |
|---|---|---|---|---|
| Surface estimate | 39.6 °C | 39.4 °C | 40 °C | 43 °C |
| Flip battery | 37.1 °C | 37.3 °C | 40 °C | 42 °C |
| Main battery | 30.0 °C | 30.0 °C | 40 °C | 42 °C |
| Chip | 47.5 °C | 51.1 °C | 60 °C | 90 °C |

The phone had downloaded and unpacked the sources shortly before, so this may not be its resting value. If it is, a build may be suspended soon and resume late or not at all. That would be a valid result about cooling, not a fault. **I have not raised any limit.** First compare the estimate with a thermometer and with the logs of a quiet hour.

**Update 22:50: pin moved to Camera's `78f16fee`.** The phone compiles only kernel and modules, the rest of the ramdisk comes from the installed image. My proposal to assemble on cat5 is dropped, Camera explains why it would have failed. The supervisor needed no change. The build test in the virtual machine passed again with the new `native-build` (25 of 25).

**On the phone, 22:52: done.** Camera's `check` says `READY`: the installed ramdisk was taken apart and rebuilt without a difference in 181 entries. `oneli-build check` waits only for the release. Readings then: surface estimate 38.3 °C, flip battery 35.7 °C, main battery 30.0 °C, chip 47.5 °C, so 1.3 °C and 1.4 °C less than at 22:33. 38 °C is not proven to be the resting value either. Free memory was 4234 MB, close to the 4 GB that Camera's check asks for at every start.

The command that was used, in the dock, as the desktop user:

```
R=https://github.com/Drzet/razr2022_nuc; C=~/camera-clone; T=dbb804b6d963096e1a1fb6dc01a4f34d8fcfc737; git -C $C fetch -q $R claude/oneli-camera claude/native-build && git -C $C -c advice.detachedHead=false checkout -q 78f16fee78e22a82f9c0144489db627c664db2af && git -C $C archive $T:tools/native-shell/optional/native-build oneli-build workload.json release.json | tar x -C ~/oneli-tool && sudo ~/oneli-tool/oneli-build setup ~/camera-build $C && $C/tools/oneli-camera/native-build check ~/camera-build; sudo ~/oneli-tool/oneli-build check
```

**Release, 22:58 and 22:59.** Astra accepted `78f16fee` and wrote "Proceed with the build", without mentioning the telemetry review. I opened stage 1 only. The owner then decided on the full build with 8 workers, without stages. The stages in section 1 are therefore not used. No limit was raised.

**Full build, 23 December, 23:48: compiled completely, the last check stopped. For Camera: `compare-desktop` needs a small change.**

| | |
|---|---|
| Result | Image `eded5664`, 408 modules, stamp `7b2ee56a…`. `camset record`, the Iris archive check and `camset check` with the installed image passed, `init` identical |
| Stopped by | `compare-desktop`: `STOP: setting lost: CONFIG_PAHOLE_HAS_LANG_EXCLUDE` |
| Cause | `pahole` was present where the installed kernel was built and is not on the phone. Kconfig derives these settings from its version |
| Effect on the kernel | None found. In this source `HAS_LANG_EXCLUDE` and `PAHOLE_VERSION` only matter with `DEBUG_INFO_BTF`. BTF does not differ: it sorts before the reported setting, and no such difference was printed. It cannot be on without pahole |
| Not checked yet | The settings after `PAHOLE_HAS_LANG_EXCLUDE`, device tree, ramdisk, command line, module list |

- **One exception is not enough.** `CONFIG_PAHOLE_VERSION` comes next and would stop as "unexpected setting". Proposal: leave out exactly the `CONFIG_PAHOLE_*` settings, on condition that `DEBUG_INFO_BTF` is off in both images. Tested with made-up settings.
- **Please add a way to check the finished set again without building.** `--resume` compiles again after the patches are applied anew, and a new camera commit gives a new build directory, so a full build. `export` refuses while `WORK/state` says `failed`.
- `compare-rest` in this package runs the remaining comparisons for evidence. It does not replace the official PASS.
- **Work and temperature,** from `report`, 10 s records. Outside temperature and position of the phone were not recorded:

| | 23:02, old limits | 23:09 | **23:14, finished** |
|---|---|---|---|
| Jobs | 8 | 8 | **4** |
| Work / total time | 1.4 / 6.5 min | 2.5 / 5.0 min | **27.0 / 33.7 min** |
| Objects | first ones | 151 to 865 | 1081 to 5146 |
| Suspended by | chip 94.3 to 94.7 °C, 3 times | flip battery 43.1 °C | flip battery 43.0 and 43.2 °C, 2 times |
| Highest flip / main battery | 36.3 / 32.0 °C | 43.6 / 32.0 °C | **43.2 / 39.0 °C** |
| Highest chip / surface estimate | 94.3 / 42.3 °C | 94.7 / 51.9 °C | 95.5 / 50.7 °C |
| Cores busy | 1.1 | 6.6 | 3.9 |
| Slowdown events by the hardware, CPU0 / CPU4 / CPU7 | 0 / 0 / 55 | 0 / 111 / 252 | 0 / 3644 / 6642 |
| Least memory available | 3527 MB | 3698 MB | 3792 MB |

- From the first start to the end: 46 minutes, 31 of them work. With 4 jobs the last 18.5 minutes ran without a suspension.
- The chip reached its hardware limit with 8 and with 4 jobs. The large CPU4 and CPU7 cores were slowed, the small ones never. Memory was no limit.
- Requested and real clocks in the report are averages of single readings, on cores that were partly idle. They do not show how much speed was lost.
- Main battery: 18 % at 00:31, 43 minutes after the end. No low-capacity stop was reported. The last actual reading is unknown. The level itself is not in the records, a gap to close.

**24 December, 00:41: the finished set passed.** Camera's `recheck` from `39399949` ended with `RESULT: PASS`, nothing was compiled again. Settings, device tree and ramdisk differ from the installed `c67bb9ad` only by the cameras, 7 modules added. The pahole settings are accepted while BTF and Rust are off in both. `compare-rest` was not needed.

- **The recovery comparison passed at the end of the run,** before Iris3-cover3 was installed at 00:29 (Camera's handoff). From then on it reports that installation as a change.
- **This set does not contain the cover3 fix.** Camera limits it to the camera session without monitor. The next build starts from cover3. Then `workload.json` needs Camera's new commit and the new release name, the inputs and the recovery record must be made again, and a new release is needed.


## 6. Open

- 4 jobs worked, with two suspensions. Whether 3 would avoid them is not measured.
- The estimate lacks two modem sensors and was never compared with a thermometer. Measure both halves outside once per stage.
- Camera's check needs 4 GB of free memory at every start. Close the browser first.
- The phone has 4 GB of zram swap (owner). It softens memory peaks but takes its space from the same memory, and Camera's 4 GB check does not count it. The build may use 4532 MB and 1 GB of swap. At 23:00 the start with 8 jobs was refused because I had assumed 600 MB per compiler, now 500 MB. That is a guess for the start check only. The memory limit and the pressure limits are unchanged. If memory ends a run, use fewer jobs.
