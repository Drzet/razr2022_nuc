# Oneli · 25 December 2026, in3 installed

**Installed on A: in3, image `8ae30eaf`, since 25 December 19:35, with rotation, its lock button and the fold program.** The phone stays on it. No reinstall, repeat trial, dedicated reboot or cold start. This queue replaces [the one at 14400315](https://github.com/Drzet/razr2022_nuc/blob/14400315d47f45046efd9f0f6ccf32c7d16ad325/docs/NEXT_TASKS.md), which keeps the full release texts and the 22 to 24 December queues. Its decisions stay valid unless changed here.

## Open work, in this order

**Now, 26 December 13:50.** **`margay1` is INSTALLED** (07:27, image `37ce90a8`), way back in3. A, B and C are delivered and [reviewed](evidence/margay2-review-2026-12-26.md), joined on **`astra/margay2` `566f341143985819070321e169cb24ccf0ce0df2`**.

- **Camera packages: INSTALLED, passed**, 26 December 14:23, ultrawide seen in the camera app. [Result](evidence/camera-packages-2026-12-26.md). The release is used up.
- **Kernel agent: finish `margay2`, on top of `astra/margay2`** (own branch from there). No new patches.
  1. `sound/add.sh` into `margay2/options.sh`: 99 patches. Adjust `build-margay2` (exactly the 19 audio modules, the "no audio driver" check goes), `check-recipe` (device tree compared by path), `kernel-features` with `sound` and `NEED` in `checks`, as the sound handoff lists them. The stop on the crypto engine stays.
  2. **One script for one run, two RAM starts.** Before: `try-sound install`. First start: did the inner screen show a picture at once, `checks kernel`, the short graphics check, `try-sound first`, then `try-sound mono on` (owner's phone, top loudspeaker defective). Second start: inner screen again, `try-sound check`. Then back to margay1. It goes on after a failure that does not endanger the phone, and ends with one summary. No temperature, no waiting that is not needed.
  3. `install-margay2` with `check`, `go`, `finish`, `back`, `status`. Way back is margay1 as installed. Release files empty, Astra fills them.
  5. **Start out of charging mode loses the cameras.** Seen 26 December on `margay1`: Debian came 22 minutes after the kernel (1329 s), `i2c-qcom-cci` ended with "deferred probe timeout, ignoring dependency", -110, both rear cameras missing. The three starts before it were good. Likely cause: the phone was charging while off, and the power key starts Linux in place (`oneli-charger`, `ONELI_CONTINUE`), long after the kernel's 10 s for late drivers. The camera bus is then loaded before its clock driver and is not tried again. **It would hit the 19 sound drivers of `margay2` as well**, check them for the same. Smallest safe repair, for example the clock driver loaded first. Not a restart when leaving charging mode: `oneli-charger` avoids it on purpose, because of the dock. With a test.
  4. Delete the part of `one-run` that installs build tools into cat5's own system.
- **Astra: `oneli-fold` keeps the outer screen off when a monitor is connected to the open phone.** [Evidence](evidence/outer-screen-with-monitor-2026-12-26.md). Only when the set of screens changes, so that switching it on by hand stays possible. Goes to the phone with `margay2`, no run of its own.
- **Audio agent: nothing open** until the owner's results are there.
- **Camera agent: picture quality of the rear cameras, offline.** Owner, 26 December 14:01, main camera: "no focus, overexposed areas, washed out colours". Known gaps: no autofocus, no colour tuning. Separate from `margay2`, which does not wait for it.
  0. **Before anything else: the main camera's picture jumps** between dark green, white and dark blue. `ov50a` has no sensor helper and no delays in our libcamera patch 0001, the other two have. [Details](evidence/camera-packages-2026-12-26.md). A small patch, `+oneli3`, may go ahead of the rest. Test the control loop offline with the real functions, with and without it.
  1. Exposure and colours first: what libcamera 0.4.0 uses for these sensors (black level, colour matrix, gamma, exposure target, gain model), what is missing or wrong. What newer versions and the sister ports have. Smallest set of changes to our 0.4.0 packages against moving to a newer version, with the consequences for PipeWire and the apps.
  2. Focus: the lens driver `dw9719` is there. Does the lens move at all, and what is the smallest way to a fixed useful position and then to autofocus.
  3. Proposal with order and effort first. If raw pictures are needed: one short run for the owner, joined with another one. Motorola's tuning files are not published.
- **DisplayPort sound:** first run now on margay1, item 1. `try-sound dp` with `margay2` then checks only the permanent form and unplugging.
- **Comparison of the sister ports (item 9): done**, [table](evidence/sister-ports-comparison-2026-12-26.md). Chosen by Astra for `margay2`, kernel agent, each as its own patch with its origin:
  - **Dark screen first:** D0105, D0106, and the idea of D0133 (brightness only while the panel is on) in both our panel drivers. **D0113 is out** (kernel agent, confirmed by Astra): our base returns in `dpu_core_perf_crtc_update()` before the vote is dropped.
  - **Graphics recovery:** D0090 (= g05) and D0107 (= g04). Left out of `margay1`, but its new reset now uses exactly this path.
  - **Whole phone at risk:** D0130 (second open of the decoder during an error), D0115 (decoder bridge reset).
  - **Silent and small:** D0082 (temperature alarm reads the wrong table), D0108 (early DSP messages lost), D0112 (failed display clock ignored).
  - **M3 (core voltage for storage at 850 MHz): into `margay2`**, the [reading](evidence/votes-2026-12-26.md) confirms the gap. The request has to come from the storage's own clock steps, `power-domains` on GCC alone is not enough.
  - **M1 and M2 not in `margay2`:** memory still runs on the full start request. **But find out which part keeps `1700000.interconnect` from finishing, and make sure that sound or any other new driver does not complete it.** The RAM start of `margay2` checks this with `read-votes`.
  - **Not in `margay2`:** M4 (`dma-coherent`), a wrong entry can damage data without a message, so on its own and with a test of large transfers. M5 (Wi-Fi amplifier), the voltage has to be read in Android first. D0119, D0127, D0128 and all "unclear" ones later.
- **Do not open `/sys/kernel/debug/gpio`** in any script. It reset the phone in December. The loudspeaker script read it several times without harm, the permanent sound must not need it.

1. **First sound over DisplayPort · owner · RELEASED, one run on the installed `margay1`** (26 December 14:45), `dp-sound go` from `astra/margay2` `04971eb32c25df13f9ebe99d43e664892e369328`. He is at home, displays with an audio output are there. A fault found now can still be repaired before `margay2` is built. Adapted by Astra: margay1 in place of in3, the phone's address is asked for, 15 s per step in place of 60, no question about USB sound. Modules in `/run` only, a restart removes them. 58 stand-in cases pass, the module build for margay1 itself runs first on cat5.

2. **Done, 25 December 19:44:** in2, in3 and the fold program are in main (PR 35, `09f28ce1`).

3. **`margay1` · owner · one build and one RAM start RELEASED** from `claude/margay` `2d8041f8b2e9f37c06c8c41635762ea4addf6c7d`, recipe `6e13ae17`, [review](evidence/margay1-review-2026-12-25.md). After the loudspeaker run, not at the same time. **Not `boot_a`**: the installation waits for the RAM start and the sound runs.
   - What was asked for the first part (all delivered):
   - The panel driver reports when its brightness command fails. The dark first start of in3 is not explained, 1 of 2 RAM starts.
   - `flashed()` in `in2/common.sh` and `in3/common.sh`: right after a restart the device name of `boot_a` may not exist yet, `head` reads nothing, and the hash of nothing was taken for another content (seen 25 December 19:29 in `try-in3 back`, reproduced). "Nothing read" is not readable, with a test.
   - The build does not wait for sound any more.

4. **New kernel name: `margay` · owner's choice, 25 December · with the first kernel after `in3`. Not in `in3`, and no build for the name alone.**
   - `7.3.0-rc6-margay1`, the number goes up with every kernel that is installed. No commit and no `-dirty` in the name (`CONFIG_LOCALVERSION_AUTO` off). Commit, patch list and hashes stay in the build record.
   - Tools must no longer read features out of the name. One small file in the kernel's module folder says what the kernel has, written by the build and covered by the module check. in2 and in3 have no such file and go on being known by their names, they are the way back.
   - To change: `camset` (refuses any name without `iris3-cover3-camera3`), `oneli-camera` (**also the copy on the phone in `/opt/oneli-camera`**), `oneli-camera-setup`, `tools/fold/phone`, `rotation-install`, `rotation-button`, and the scripts for build, RAM start and installation. Search for others, old one-time tools stay as they are.
   - The installer updates the copy on the phone in a way that works with both names, before it writes `boot_a`.

5. **Graphics recovery patch · goes into `margay1`.** [Cause](evidence/gpu-dead-picture-2026-12-25.md).
   - When a switch between queues times out, the GPU must be reset and the waiting job looked for in the queue it waits in, also if the old queue is empty. Afterwards the switching state is `PREEMPT_NONE` again and `next_ring` is empty. An ordinary hang behaves as before.
   - First look once more for a fix upstream or in the ports. Check that a job which finished in time is not thrown away, and that the wake lock for switching is released.
   - Test on the host with the real functions: old queue empty (the present code must fail), old queue busy, switch finished just in time, second fault after a recovery.
   - Small, together with it: the service manager of the login window tries `drkonqi-coredump-launcher.socket` again every 10 s and writes 17 lines each time. Switch it off for the user `sddm` only.

## Closed

| Item | Decision |
|---|---|
| in3 | **INSTALLED**, 25 December 19:35, checks passed (owner). [RAM starts](evidence/in3-ram-start-2026-12-25.md): 0 late graphics interrupts, in2 had 88 in 14 min |
| ADSP probe | **PASSED** 5 of 5 on in2, 25 December 17:48 to 17:54. An audio reset in today's kernel is not shown |
| Fold program | **ACCEPTED**, correction installed 17:39 (`a3e1d356`). The first request that KDE ignores (1.8 s) stays as it is |
| in2 installed | **DONE**, owner's report. The fold trial restarted the phone normally into in2 |
| in2 build and RAM start | **PASSED**, 25 December 16:11 to 16:19, one start |
| Installed system in main | **DONE.** PR 34, merged as `5ad799e1` |
| in1 installation | **ACCEPTED.** [Handoff](https://github.com/Drzet/razr2022_nuc/blob/f929659e7474419a115460de96b97a39834044c8/docs/handoffs/oneli-inner-touch.md): `boot_a`, kernel and all modules are the released set, cover touch off, both rear cameras, touchscreens and decoder PASS. The release is used up, no second flash. cover3 and Iris2 sets, freeze and manifest stay on cat5 |
| Fingerprint for screen unlock, sudo and admin windows | **ACCEPTED as the owner's decision.** It went beyond release `6faf7d4b`, which is superseded here. Switch reviewed at `89377f4d`: the password stays available, login after a start asks for it. Unlock seen 25 December 10:09. **Limit: 15 wrong-finger touches, none accepted, do not measure how rare a wrong acceptance is.** If one ever unlocks: `sudo oneli-finger-login off`. Passkeys not released |
| Automatic rotation with lock button | **ACCEPTED**, [`368a00ea`](https://github.com/Drzet/razr2022_nuc/blob/368a00ead5692ca55cd1a68c598bcbc697c9f04f/docs/handoffs/oneli-sensors.md), installed by the owner on 25 December: "button is fine". 36 lock tests, another user account refused, backup and undo with stand-ins (reported). `oneli-sensors` is still that of `5536d7d7`. The 12:22 SLPI crash is unexplained |
| Rear cameras, cover touch | ACCEPTED, installed with in1. Inner camera parked |

## On hold

- **Sustained load on the phone.** Builds stay on cat5. The 18 % after the build is explained in the [record](https://github.com/Drzet/razr2022_nuc/blob/ff11fd04c5c91d76973b54996481bac33ea8186e/docs/handoffs/oneli-native-build.md): about 1200 mAh drawn, so roughly 1500 mAh usable of 2788 [INFERRED from logs]. The hold stays: the battery level is not in the records, the charger gave about 7 W while 8 build jobs needed more, and the chip reached 95 °C. No charging changes.
- Dock patches, other GPU patches than g01 and g02: no release. DP audio: only item 1.

## Watch in normal use, no test sessions

Inner touch I2C timeout, inner panel second attempt (2 of 3 starts), `systemd-backlight` failures, Plasma crash, SLPI crashes, docking and screen wake. Whether windows still fit after turning in a new session is the one installation check without a result: just notice it. Save logs only when a fault occurs.

**Picture that stays, touch goes on (in2, 25 December 18:10): explained,** [record](evidence/gpu-dead-picture-2026-12-25.md). A lost GMU answer and a recovery that gives up. in3 takes away the trigger, item 5 the second half. If it happens again: do not tap, restart by the power button, tell Astra.

## Way back

From in3 to in2: `install-in3 back`. Clock, rotation and fold program stay. From in2 to in1: first `fold-install back`, then `install-in2 back`. Keep image and modules of in2 on cat5 and phone.

Owner controls relay, merges, branch deletion and hardware.

6. **The phone's own microphones, then its loudspeaker · owner.** Delivered, [reviewed](evidence/own-sound-review-2026-12-25.md). From `claude/own-sound` `a69267745d1d0bf8617ae28917a2251b78646126`, `tools/native-shell/optional/own-sound/`:
   - `stock-audio phone`: **done, 25 December 21:09.** Earpiece `SpkrLeft` (stays off), loudspeaker `SpkrRight`, stock uses microphone inputs 1, 2, 3, 5 and 6.
   - `mic go`: **PASS, 25 December 21:27.** Pairs 0/1, 2/3 and 4/5 deliver sound, 6/7 nothing. Confirmed by listening: the owner's voice is in all three, mono.
   - **Loudspeakers · owner · third run RELEASED:** `speaker go` from `claude/own-sound` `58deea1873d277ac499a45de8385324d7217e5c6`. Ordinary stereo, silent test first with seven ways, state saved. Two runs before took no sound, [evidence](evidence/own-sound-review-2026-12-25.md).
   - Permanent setup, after that (owner, 25 December 23:14 and 23:27): **the release has ordinary stereo with both speakers** as on the reference board, with the card driver's level limits. **The owner's phone gets mono as a local setting:** left and right mixed, so that nothing is lost on the bottom speaker. A setting on the phone, not in the kernel, not on by default, no description in the release notes (owner, 23:29).
   - Microphones: one per pair, use inputs 1, 3 and 5. Closed.
   - Loudspeaker and DisplayPort runs come before `margay1` is installed, or are rebuilt for it.

7. **Three patches from diting (Xiaomi 12T Pro, same SM8475) · Inner Touch agent · two go into `margay1`, one waits.** Asked by the owner, 25 December 19:47. Not adopted before. Source: `royka1/diting-ubuntu` `e6dca265`, `kernel/patches/`. Keep author and origin lines. Read by Astra, `git apply --check` against `6ae44419`, nothing built or run. **The device tree changes for 0102 (`sm8450.dtsi`) and 0132 (`&pcie0` in the oneli DTS) are allowed**, as separate patches in the `margay1` recipe.
   - **0102 CPU capacities: into `margay1`.** Our base has no `capacity-dmips-mhz`. The values (1024, 2253, 2386) equal those in Motorola's `waipio.dtsi` and `cape.dtsi`. Applies unchanged. It leaves the energy model off, keep it so. After the start: `cpu_capacity` of cpu0, 4 and 7 must differ (diting: 277, 832, 1024). `oneli-thermal trace` reads `cpu_capacity`: check its result with unequal values. Heat: Linux has no limit by case temperature yet, so watch it in ordinary use, no stress test.
   - **0132 PCIe L0s off: into `margay1`.** Motorola's `waipio-pcie.dtsi` and `cape-pcie.dtsi` have `qcom,no-l0s-supported` for PCIe0; our driver settings for `qcom,pcie-sm8450-pcie0` leave L0s on. Does not apply as it is, because our MSI change is in the oneli DTS (0014), not in `sm8475.dtsi`: the driver part and binding stay, the compatible goes into `&pcie0` of our DTS. Check that no script matches the old compatible. L1 stays on. The errors were seen on diting, we have no record of them on oneli.
   - **0089 threaded NAPI: not yet.** Applies unchanged and the function exists in our base. The reason given (all Wi-Fi interrupts on cpu0) is likely here too, since 0014 uses the same MSI path, but nobody has measured it. First one large download over the built-in Wi-Fi with `ksoftirqd/0` in view, on `margay1`. Take it only if that core is the limit.

8. **Cameras in desktop apps, issue 36 · agent of the issue 36 review · offline.** New branch `claude/camera-desktop` from `claude/margay` `2144cdef`, because `oneli-camera-setup` was changed there.
   - `oneli-camera-setup` holds the five oneli1 packages after installing them. `rollback` removes only the holds it set itself. The owner's holds of 25 December already exist on the phone: recognise them.
   - Backport libcamera's choice of the sensor mode by output size (0.6.0) into our `0.4.0-7+oneli1`, new package version. Test: 1920x1080 on `hi1336` gives 1920x1080, the other sizes as before.
   - `board-2.bin`: `dpkg-divert` instead of holding `firmware-atheros`, with a test of an upgrade. `hpbtfw21.tlv` needs nothing.
   - KWin: no backport. If it crashes on rotation again: keep the core, compare the same fields, tell Astra.

9. **Compare the complete patch lists of the sister ports with ours, once · one agent · offline, reading only.** The missing CPU capacities (0102) were found by accident: diting has been known here since 11 October, but was only ever searched by topic (camera, graphics, video), and the CPU counted as "works" since 16 December because all eight cores ran. No speed or placement on the cores was ever checked.
   - Go through **every** patch of diting `e6dca265` and the SM8475 part of perpetua PR 29. One line each: have it, need it, not for oneli, or unclear, with the reason. Then the same for properties that Motorola's `waipio.dtsi` and `cape.dtsi` set on parts we use and our device tree lacks.
   - Look above all for faults that make no error message: speed, heat, power use.
   - Result: one table in `docs/evidence/`. No patches, no build. Astra decides what goes into the version after `margay1`.

**Not in this round: cellular** (modem, SIM, eSIM), decided by the owner, 26 December 06:22. Research on it stays as notes.
