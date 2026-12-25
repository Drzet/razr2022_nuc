# Oneli · 25 December 2026, in2 installed

**Installed on A: in2, image `b1cab736`, since 25 December, with rotation, its lock button and the fold program.** The phone stays on it. No reinstall, repeat trial, dedicated reboot or cold start. This queue replaces [the one at 14400315](https://github.com/Drzet/razr2022_nuc/blob/14400315d47f45046efd9f0f6ccf32c7d16ad325/docs/NEXT_TASKS.md), which keeps the full release texts and the 22 to 24 December queues. Its decisions stay valid unless changed here.

## Open work, in this order

1. **Install `in3` · owner. RELEASED for `boot_a`: image `8ae30eaf`, tools at [`c316aceb`](https://github.com/Drzet/razr2022_nuc/blob/c316aceb3b39041a367cbf9d15d82d682232aa7b/docs/handoffs/oneli-in3.md).** [Review](evidence/in3-ram-start-2026-12-25.md).
   - `try-in3 back`, then `install-in3 go`, once. Way back at any time: `install-in3 back`. Keep in2's image and modules.
   - 25 December 19:29: `try-in3 back` stopped with "boot_a is not in2" right after the restart, and nothing had written `boot_a`. Reproduced with the real scripts: if the device name of `boot_a` does not exist yet, `head` reads nothing, the hash of nothing is taken for another content. Repeat after a minute. **Fix, Inner Touch agent, with item 4:** `flashed()` in `in2/common.sh` and `in3/common.sh` must treat "nothing read" as not readable, with a test.
   - Watch: a dark inner screen after a start (do not touch it, restart by the power button), any new `GMU` line in the kernel log.
   - Inner Touch agent afterwards: item 4 for `margay1`. There the panel driver also reports when its brightness command fails.

2. **First sound over DisplayPort · audio agent · write now, runs on the installed in3.** One script, one run, nothing in `/lib/modules`.
   - The audio modules built on cat5 against in3, with 0031 to 0035. Compare our 0034 with the upstream text ([kernel-topics 2092](https://github.com/qualcomm-linux/kernel-topics/pull/2092)) and take that one if it fits.
   - Loaded by hand one at a time as in the probe, with the same checks and stop rules, the sound card last. A step that fails is named.
   - The tone needs the monitor, so the run is in the dock, over the dock's network. If cat5 does not reach the phone there, stop before the first step.
   - Topology only for this run: no lasting change to the firmware path or to Debian. PipeWire must not take the new card during the run, and USB sound must work as before afterwards.
   - Then one quiet tone, left and right, once. The owner turns the monitor's volume down first. Ordinary restart at the end.
   - Tests with stand-ins as for the probe, plus: card does not appear, topology refused, tone runs but is not heard.
   - **RELEASED once in3 is installed and these tests pass, without asking again: this one run.** Loading at boot, the desktop profile and unplugging while playing come after it, with a new decision.

3. **New kernel name: `margay` · owner's choice, 25 December · with the first kernel after `in3`. Not in `in3`, and no build for the name alone.**
   - `7.3.0-rc6-margay1`, the number goes up with every kernel that is installed. No commit and no `-dirty` in the name (`CONFIG_LOCALVERSION_AUTO` off). Commit, patch list and hashes stay in the build record.
   - Tools must no longer read features out of the name. One small file in the kernel's module folder says what the kernel has, written by the build and covered by the module check. in2 and in3 have no such file and go on being known by their names, they are the way back.
   - To change: `camset` (refuses any name without `iris3-cover3-camera3`), `oneli-camera` (**also the copy on the phone in `/opt/oneli-camera`**), `oneli-camera-setup`, `tools/fold/phone`, `rotation-install`, `rotation-button`, and the scripts for build, RAM start and installation. Search for others, old one-time tools stay as they are.
   - The installer updates the copy on the phone in a way that works with both names, before it writes `boot_a`.

4. **Graphics recovery patch · Inner Touch agent · write offline after the RAM start of in3, goes into `margay1`. in3 is not changed or built again for it.** [Cause](evidence/gpu-dead-picture-2026-12-25.md).
   - When a switch between queues times out, the GPU must be reset and the waiting job looked for in the queue it waits in, also if the old queue is empty. Afterwards the switching state is `PREEMPT_NONE` again and `next_ring` is empty. An ordinary hang behaves as before.
   - First look once more for a fix upstream or in the ports. Check that a job which finished in time is not thrown away, and that the wake lock for switching is released.
   - Test on the host with the real functions: old queue empty (the present code must fail), old queue busy, switch finished just in time, second fault after a recovery.
   - Small, together with it: the service manager of the login window tries `drkonqi-coredump-launcher.socket` again every 10 s and writes 17 lines each time. Switch it off for the user `sddm` only.

## Closed

| Item | Decision |
|---|---|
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
- Ultrawide 1080p, OV50A tuning, dock patches, other GPU patches than g01 and g02: no release. DP audio: only item 2.

## Watch in normal use, no test sessions

Inner touch I2C timeout, inner panel second attempt (2 of 3 starts), `systemd-backlight` failures, Plasma crash, SLPI crashes, docking and screen wake. Whether windows still fit after turning in a new session is the one installation check without a result: just notice it. Save logs only when a fault occurs.

**Picture that stays, touch goes on (in2, 25 December 18:10): explained,** [record](evidence/gpu-dead-picture-2026-12-25.md). A lost GMU answer and a recovery that gives up. Until in3 runs it can happen again: do not tap, one press can hit something unseen.

## Way back

From in2 to in1: `install-in2 back`. Remove the fold program first with `fold-install back`, it needs in2. The way to cover3 is described in the [earlier queue](https://github.com/Drzet/razr2022_nuc/blob/5088c6e88c246c00a3c2dd47ec751c4f32afb87f/docs/NEXT_TASKS.md) and starts from in1.

Owner controls relay, merges, branch deletion and hardware.
