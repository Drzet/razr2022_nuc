# Oneli · 25 December 2026, after the in1 installation

**Installed on A: in1, image `91238e9e`, 25 December 02:05, plus automatic rotation, about 12:43, and its lock button.** The phone stays on it. No reinstall, repeat trial, dedicated reboot or cold start. This queue replaces [the one at 14400315](https://github.com/Drzet/razr2022_nuc/blob/14400315d47f45046efd9f0f6ccf32c7d16ad325/docs/NEXT_TASKS.md), which keeps the full release texts and the 22 to 24 December queues. Its decisions stay valid unless changed here.

## Open work, in this order

1. **Install `in2` · owner. RELEASED for `boot_a`: image `b1cab736`, tools at [`ce9769e2`](https://github.com/Drzet/razr2022_nuc/blob/ce9769e27c765747a22cf7917f49445dc07325a6/docs/handoffs/oneli-in2.md).** RAM start passed on 25 December, [review](evidence/in2-recipe-review-2026-12-25.md).
   - `try-in2 back`, then `install-in2 go`, once. Way back at any time: `install-in2 back`. Keep in1's image and modules.
   - Afterwards only noticed in normal use: time right without internet after the first ordinary power-off, once the phone has had internet for some minutes under in2.

2. **Screens by the fold line · Inner Touch agent · offline, may be written now.** A program, no kernel or device tree change. No `gpio-keys`, never set the direction or a pull of GPIO115. Read "as is" and poll.
   - Start as open. Act only on a change that was seen and lasts about a second.
   - Closed: cover on **first**, seen to be on, then inner screen and its touch off. Open: inner on first. If the cover does not come on, the inner screen stays on.
   - Program stopped or failed, sensor service not running, line unreadable: inner screen and its touch on. Monitors on the dock are never touched.
   - Go through `oneli-screens` for the cover's touch, and do not spoil its saved layouts. Rotation must keep turning the inner screen only.
   - Test against stand-ins, among them a wrong "closed" at the start, a DSP crash while closed, and login and lock screen. Off switch and removal included.
   - After the installation of in2: one short owner trial, then Astra reviews the tested result. Low priority, because the cover stays off in the later NUC.

3. **ADSP audio reset · audio agent · NEXT, independent of 1 and 2.** [Task](handoffs/oneli-adsp-probe.md): two small modules, loaded by hand in five steps on the installed kernel, name the step that resets the phone. No image, no flash. Old audio journals are saved first. One run is released once the task's part 1 is done and tested. Do not run it in the same session as an installation or a fold trial.

## Closed

| Item | Decision |
|---|---|
| in2 build and RAM start | **PASSED**, 25 December 16:11 to 16:19, one start |
| Installed system in main | **DONE.** PR 34, merged as `5ad799e1` |
| in1 installation | **ACCEPTED.** [Handoff](https://github.com/Drzet/razr2022_nuc/blob/f929659e7474419a115460de96b97a39834044c8/docs/handoffs/oneli-inner-touch.md): `boot_a`, kernel and all modules are the released set, cover touch off, both rear cameras, touchscreens and decoder PASS. The release is used up, no second flash. cover3 and Iris2 sets, freeze and manifest stay on cat5 |
| Fingerprint for screen unlock, sudo and admin windows | **ACCEPTED as the owner's decision.** It went beyond release `6faf7d4b`, which is superseded here. Switch reviewed at `89377f4d`: the password stays available, login after a start asks for it. Unlock seen 25 December 10:09. **Limit: 15 wrong-finger touches, none accepted, do not measure how rare a wrong acceptance is.** If one ever unlocks: `sudo oneli-finger-login off`. Passkeys not released |
| Automatic rotation with lock button | **ACCEPTED**, [`368a00ea`](https://github.com/Drzet/razr2022_nuc/blob/368a00ead5692ca55cd1a68c598bcbc697c9f04f/docs/handoffs/oneli-sensors.md), installed by the owner on 25 December: "button is fine". 36 lock tests, another user account refused, backup and undo with stand-ins (reported). `oneli-sensors` is still that of `5536d7d7`. The 12:22 SLPI crash is unexplained |
| Rear cameras, cover touch | ACCEPTED, installed with in1. Inner camera parked |

## On hold

- **Sustained load on the phone.** Builds stay on cat5. The 18 % after the build is explained in the [record](https://github.com/Drzet/razr2022_nuc/blob/ff11fd04c5c91d76973b54996481bac33ea8186e/docs/handoffs/oneli-native-build.md): about 1200 mAh drawn, so roughly 1500 mAh usable of 2788 [INFERRED from logs]. The hold stays: the battery level is not in the records, the charger gave about 7 W while 8 build jobs needed more, and the chip reached 95 °C. No charging changes.
- Folded use, ultrawide 1080p, OV50A tuning, dock and GPU patches: no release. DP audio waits for item 3.

## Watch in normal use, no test sessions

Inner touch I2C timeout, inner panel second attempt (2 of 3 starts), `systemd-backlight` failures, Plasma crash, SLPI crashes, docking and screen wake. Whether windows still fit after turning in a new session is the one installation check without a result: just notice it. Save logs only when a fault occurs.

## Way back to cover3

`desktop-install back` from `claude/inner-touch` at `f929659e` or later, because older versions leave the fingerprint part. It does **not** remove the rotation: that needs `rotation-install back` from `368a00ea` separately, then `rotation-button undo` for the tray. All are checked with stand-ins only, so use them only if in1 fails.

Owner controls relay, merges, branch deletion and hardware.
