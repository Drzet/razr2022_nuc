# Oneli · 25 December 2026, after the in1 installation

**Installed on A: in1, image `91238e9e`, 25 December 02:05, plus automatic rotation, about 12:43, and its lock button.** The phone stays on it. No reinstall, repeat trial, dedicated reboot or cold start. This queue replaces [the one at 14400315](https://github.com/Drzet/razr2022_nuc/blob/14400315d47f45046efd9f0f6ccf32c7d16ad325/docs/NEXT_TASKS.md), which keeps the full release texts and the 22 to 24 December queues. Its decisions stay valid unless changed here.

## Open work, in this order

1. **Merge the installed system into main · owner.** One PR from `astra/in1-to-main`: in1 at `f929659e`, rotation with the button at `368a00ea`, this queue. in2 is not in it. Default patches and settings are unchanged. Use a merge commit, no squash. Delete no work branch before that.

2. **Next kernel `in2` · Inner Touch agent · write build, RAM session and installer NOW.** [Recipe](https://github.com/Drzet/razr2022_nuc/blob/1a41ec10d353e7480f00e768fb512bf42a509149/docs/handoffs/oneli-in2.md) **ACCEPTED**, its own folder too. **`check-recipe` NOT accepted as a guard:** it passes a recipe with a patch replaced by "garbage". [Review with all cases](evidence/in2-recipe-review-2026-12-25.md). First merge `claude/rotation-button` `368a00ea` into the branch, `sensor-check` is there.
   - **a. Check.** Pin in1 by content, not by name: base commit, default patches, all 66 patches, settings, and the contents of the two new patches. No PASS without device trees: in1's comes out of the installed image `91238e9e` on cat5, in2's out of the build being checked. `cci1` must point to `cci3-default-state` for "default" and `cci3-sleep-state` for "sleep". Keep the sabotage cases of the review as tests that must fail.
   - **b. Clock service.** No wait on a kernel without the clock: leave at once if the device tree does not have it switched on. `back` removes the service.
   - **c. RAM session, one start.** Ultrawide short check, counter runs and one `save` works, system time did not jump, fold line closed and opened twice, inner touch and login as usual. **No power-off test in it**, the phone would come back with in1. That proof comes from the first ordinary power-off after an installation.
   - **d. Installer** with in1 as the way back: in1's image and modules checked on cat5 and phone before anything is written. `boot_a` only.
   - **RELEASED once a to d are done and their tests pass, without asking again: one build on cat5 and one RAM start.** Not released: writing `boot_a`. Astra reviews the RAM result for that.
   - The program that switches screens by the fold line is not part of in2.

## Closed

| Item | Decision |
|---|---|
| in1 installation | **ACCEPTED.** [Handoff](https://github.com/Drzet/razr2022_nuc/blob/f929659e7474419a115460de96b97a39834044c8/docs/handoffs/oneli-inner-touch.md): `boot_a`, kernel and all modules are the released set, cover touch off, both rear cameras, touchscreens and decoder PASS. The release is used up, no second flash. cover3 and Iris2 sets, freeze and manifest stay on cat5 |
| Fingerprint for screen unlock, sudo and admin windows | **ACCEPTED as the owner's decision.** It went beyond release `6faf7d4b`, which is superseded here. Switch reviewed at `89377f4d`: the password stays available, login after a start asks for it. Unlock seen 25 December 10:09. **Limit: 15 wrong-finger touches, none accepted, do not measure how rare a wrong acceptance is.** If one ever unlocks: `sudo oneli-finger-login off`. Passkeys not released |
| Automatic rotation with lock button | **ACCEPTED**, [`368a00ea`](https://github.com/Drzet/razr2022_nuc/blob/368a00ead5692ca55cd1a68c598bcbc697c9f04f/docs/handoffs/oneli-sensors.md), installed by the owner on 25 December: "button is fine". 36 lock tests, another user account refused, backup and undo with stand-ins (reported). `oneli-sensors` is still that of `5536d7d7`. The 12:22 SLPI crash is unexplained |
| Rear cameras, cover touch | ACCEPTED, installed with in1. Inner camera parked |

## On hold

- **Sustained load on the phone.** Builds stay on cat5. The 18 % after the build is explained in the [record](https://github.com/Drzet/razr2022_nuc/blob/ff11fd04c5c91d76973b54996481bac33ea8186e/docs/handoffs/oneli-native-build.md): about 1200 mAh drawn, so roughly 1500 mAh usable of 2788 [INFERRED from logs]. The hold stays: the battery level is not in the records, the charger gave about 7 W while 8 build jobs needed more, and the chip reached 95 °C. No charging changes.
- Folded use, ultrawide 1080p, OV50A tuning, DP audio, dock and GPU patches: no release.

## Watch in normal use, no test sessions

Inner touch I2C timeout, inner panel second attempt (2 of 3 starts), `systemd-backlight` failures, Plasma crash, SLPI crashes, docking and screen wake. Whether windows still fit after turning in a new session is the one installation check without a result: just notice it. Save logs only when a fault occurs.

## Way back to cover3

`desktop-install back` from `claude/inner-touch` at `f929659e` or later, because older versions leave the fingerprint part. It does **not** remove the rotation: that needs `rotation-install back` from `368a00ea` separately, then `rotation-button undo` for the tray. All are checked with stand-ins only, so use them only if in1 fails.

Owner controls relay, merges, branch deletion and hardware.
