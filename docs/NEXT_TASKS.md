# Oneli · 25 December 2026, after the in1 installation

**Installed on A: in2, image `b1cab736`, since 25 December, with rotation, its lock button and the fold program.** The phone stays on it. No reinstall, repeat trial, dedicated reboot or cold start. This queue replaces [the one at 14400315](https://github.com/Drzet/razr2022_nuc/blob/14400315d47f45046efd9f0f6ccf32c7d16ad325/docs/NEXT_TASKS.md), which keeps the full release texts and the 22 to 24 December queues. Its decisions stay valid unless changed here.

## Open work, in this order

1. **Next kernel `in3` · Inner Touch agent · write now.** in3 = in2 plus g01 and g02 from `claude/gmu` `a6cbad14`, nothing else. [Review](evidence/fold-and-gmu-review-2026-12-25.md).
   - Same way as in2: own folder and name, inputs and the installed in2 pinned by content, PASS only with both real images. The device tree must be identical to in2, settings differ in the name only. Way back is in2, its image and modules stay.
   - Tools that ask for the name in1 or in2 (fold, rotation, ADSP probe) must accept in3 or say clearly why not.
   - RAM start, one, short: login, both screens by the fold line, then `oneli-gpu --watch` from `claude/gmu` while the GPU goes on and off. Pass: `hfi` does not rise, no new GPU message. The rest shows in normal use, no stress test.
   - **Build and RAM start are released once that is written and tested, but only after the ADSP run (item 3).** If its result needs a small kernel patch, Astra decides whether it joins, to save a second installation. Writing `boot_a` after Astra's look at the RAM result.

2. **Fold program, one correction · same agent, together with item 1.** Close or keep the GPIO line when the sensor service goes away, with a test that uses the real `line()` and a chip that refuses a second request. The way in is `fold-install go`, no restart. Released with its tests, the owner closes and opens once. Also record the installation of in2 in `oneli-in2.md`, it still says "not installed".

3. **ADSP audio reset · audio agent · NEXT, independent of 1 and 2.** [Task](handoffs/oneli-adsp-probe.md): two small modules, loaded by hand in five steps on the installed kernel, name the step that resets the phone. No image, no flash. Old audio journals are saved first. One run is released once the task's part 1 is done and tested. Do not run it in the same session as an installation or a fold trial.

## Closed

| Item | Decision |
|---|---|
| Fold program | **ACCEPTED** as installed, `6889ea60`. The first request that KDE ignores (1.8 s) stays as it is |
| in2 installed | **DONE**, owner's report. The fold trial restarted the phone normally into in2 |
| in2 build and RAM start | **PASSED**, 25 December 16:11 to 16:19, one start |
| Installed system in main | **DONE.** PR 34, merged as `5ad799e1` |
| in1 installation | **ACCEPTED.** [Handoff](https://github.com/Drzet/razr2022_nuc/blob/f929659e7474419a115460de96b97a39834044c8/docs/handoffs/oneli-inner-touch.md): `boot_a`, kernel and all modules are the released set, cover touch off, both rear cameras, touchscreens and decoder PASS. The release is used up, no second flash. cover3 and Iris2 sets, freeze and manifest stay on cat5 |
| Fingerprint for screen unlock, sudo and admin windows | **ACCEPTED as the owner's decision.** It went beyond release `6faf7d4b`, which is superseded here. Switch reviewed at `89377f4d`: the password stays available, login after a start asks for it. Unlock seen 25 December 10:09. **Limit: 15 wrong-finger touches, none accepted, do not measure how rare a wrong acceptance is.** If one ever unlocks: `sudo oneli-finger-login off`. Passkeys not released |
| Automatic rotation with lock button | **ACCEPTED**, [`368a00ea`](https://github.com/Drzet/razr2022_nuc/blob/368a00ead5692ca55cd1a68c598bcbc697c9f04f/docs/handoffs/oneli-sensors.md), installed by the owner on 25 December: "button is fine". 36 lock tests, another user account refused, backup and undo with stand-ins (reported). `oneli-sensors` is still that of `5536d7d7`. The 12:22 SLPI crash is unexplained |
| Rear cameras, cover touch | ACCEPTED, installed with in1. Inner camera parked |

## On hold

- **Sustained load on the phone.** Builds stay on cat5. The 18 % after the build is explained in the [record](https://github.com/Drzet/razr2022_nuc/blob/ff11fd04c5c91d76973b54996481bac33ea8186e/docs/handoffs/oneli-native-build.md): about 1200 mAh drawn, so roughly 1500 mAh usable of 2788 [INFERRED from logs]. The hold stays: the battery level is not in the records, the charger gave about 7 W while 8 build jobs needed more, and the chip reached 95 °C. No charging changes.
- Ultrawide 1080p, OV50A tuning, dock patches, other GPU patches than g01 and g02: no release. DP audio waits for item 3.

## Watch in normal use, no test sessions

Inner touch I2C timeout, inner panel second attempt (2 of 3 starts), `systemd-backlight` failures, Plasma crash, SLPI crashes, docking and screen wake. Whether windows still fit after turning in a new session is the one installation check without a result: just notice it. Save logs only when a fault occurs.

## Way back

From in2 to in1: `install-in2 back`. Remove the fold program first with `fold-install back`, it needs in2. The way to cover3 is described in the [earlier queue](https://github.com/Drzet/razr2022_nuc/blob/5088c6e88c246c00a3c2dd47ec751c4f32afb87f/docs/NEXT_TASKS.md) and starts from in1.

Owner controls relay, merges, branch deletion and hardware.
