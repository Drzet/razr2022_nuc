# Oneli · 25 December 2026, after the in1 installation

**Installed on A: in1, image `91238e9e`, 25 December 02:05, plus automatic rotation, about 12:43, and its lock button.** The phone stays on it. No reinstall, repeat trial, dedicated reboot or cold start. This queue replaces [the one at 14400315](https://github.com/Drzet/razr2022_nuc/blob/14400315d47f45046efd9f0f6ccf32c7d16ad325/docs/NEXT_TASKS.md), which keeps the full release texts and the 22 to 24 December queues. Its decisions stay valid unless changed here.

## Open work, in this order

1. **Next kernel `in2` · owner · build on cat5, then one RAM start. RELEASED at [`8bc07f89`](https://github.com/Drzet/razr2022_nuc/blob/8bc07f89cb2b8cdbbca5e28f48496ae48d018eb3/docs/handoffs/oneli-in2.md)** on `claude/inner-touch`. Conditions a to d are met, [review](evidence/in2-recipe-review-2026-12-25.md).
   - `build-in2`, and after its PASS `try-in2 start`. All checks are in that one start, then the phone goes back to in1. No power-off test.
   - A `fastboot boot` that fails to transfer does not count as the start: delete `~/oneli/private/in2/started` and repeat.
   - **Writing `boot_a` is NOT released.** After the RAM result Astra reviews it and, if good, adds the image's SHA-256 as `in2/released-boot_a`.
   - If a check fails in the RAM start: leave in2 running, `try-in2 checks` can be repeated in the same start. No second build or start without Astra.
   - The program that switches screens by the fold line is not part of in2.

2. **Inner Touch agent:** stand by for the build and RAM output. Nothing else to write now.

## Closed

| Item | Decision |
|---|---|
| Installed system in main | **DONE.** PR 34, merged as `5ad799e1` |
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
