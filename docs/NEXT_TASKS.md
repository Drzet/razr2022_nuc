# Oneli · 25 December 2026, after the in1 installation

**Installed on A: in1, image `91238e9e`, 25 December 02:05, plus automatic rotation, about 12:43.** The phone stays on it. No reinstall, repeat trial, dedicated reboot or cold start. This queue replaces [the one at 14400315](https://github.com/Drzet/razr2022_nuc/blob/14400315d47f45046efd9f0f6ccf32c7d16ad325/docs/NEXT_TASKS.md), which keeps the full release texts and the 22 to 24 December queues. Its decisions stay valid unless changed here.

## Open work, in this order

1. **Taskbar rotation lock · Rotation Button agent · NEXT.** The conditional release of the previous item 5 stands unchanged, no new release needed. Base `claude/sensors-trial-fix` at [455a53eb](https://github.com/Drzet/razr2022_nuc/blob/455a53eb915223a6484cfd8c206bb122607e551a/docs/handoffs/oneli-sensors.md). No delivery is on GitHub yet: `claude/rotation-button` is still `c20fe4e7`, with a draft widget that was never loaded.
   - Deliver the finished widget, a narrow updater with its way back, and the matching `oneli-orientation` program and unit. Record final commit, checks and both commands in the handoff.
   - Lock: refuse `Lock(true)` before a valid direction exists, never save "undefined", start unlocked from an invalid state. Only the desktop user and root may lock. The icon follows the real state, also when the service goes and returns.
   - Prove on a private bus: persistent claim, lock, release, service restart, unlock, failed save, unauthorised caller. Check Plasma packaging and taskbar placement.
   - Back up the installed program, unit, affected policy, lock state and panel settings. Restore them on failure. Touch nothing else: not `oneli-sensors`, SLPI, sensor files, calibration or KDE rotation defaults. Do not use full `rotation-install go` or `back`. No kernel, image or partition change. If KWin needs a new start, wait for the next ordinary one.
   - Owner check, once: lock, turn, picture stays. Unlock, picture turns again, icon right.

2. **One merge of the installed system into main · Astra, after item 1.** Main still ends at cover3. The source of in1 exists only on work branches, so none of them may be deleted. Trial merges on 25 December had no conflicts: main with `claude/inner-touch` `f929659e`, and that with `claude/sensors-trial-fix` `455a53eb`. `claude/inner-touch` already contains the camera, cover touch, inner display and fingerprint branches. Default patch list and default build must stay unchanged. Astra prepares one PR, the owner merges.

3. **Next kernel, `in2` · Inner Touch agent · offline recipe only, on relay after item 1. No build released.** Do not build for the clock alone. The recipe is in1 (all 66 patches) plus:
   - **Clock, ACCEPTED as optional patch.** [Patch](https://github.com/Drzet/razr2022_nuc/blob/e9d98bb2feda1da6b7bd4b4867f973ce00979e19/docs/evidence/oneli-rtc-pr.patch), SHA-256 `a399f6853fe9c3da4cab7532671f5021e7a4fae1022870183fbfbe72c2ed4df1`. Add the patch and `CONFIG_RTC_HCTOSYS=n` to `inner-touch/options.sh`. Do not use its own `options.sh`, which starts from the monitoring build. Enabling the node without both the option and the service is refused.
   - **Fold line, ACCEPTED as optional patch.** `&cci1` with `pinctrl-0 = <&cci3_default>` and `pinctrl-1 = <&cci3_sleep>`. No longer inferred: at 6ae44419 `cci1` claims GPIO114/115 through `cci2_*`, and the camera patch uses only `cci1_i2c1`, the bus on GPIO208/209. The ultrawide needs its short check again with this change.
   - These two are the exception to "no shared DTS changes in this round". The inner panel's failed first attempt may join only with a cause, not with a longer wait by guess.

## Closed

| Item | Decision |
|---|---|
| in1 installation | **ACCEPTED.** [Handoff](https://github.com/Drzet/razr2022_nuc/blob/f929659e7474419a115460de96b97a39834044c8/docs/handoffs/oneli-inner-touch.md): `boot_a`, kernel and all modules are the released set, cover touch off, both rear cameras, touchscreens and decoder PASS. The release is used up, no second flash. cover3 and Iris2 sets, freeze and manifest stay on cat5 |
| Fingerprint for screen unlock, sudo and admin windows | **ACCEPTED as the owner's decision.** It went beyond release `6faf7d4b`, which is superseded here. Switch reviewed at `89377f4d`: the password stays available, login after a start asks for it. Unlock seen 25 December 10:09. **Limit: 15 wrong-finger touches, none accepted, do not measure how rare a wrong acceptance is.** If one ever unlocks: `sudo oneli-finger-login off`. Passkeys not released |
| Automatic rotation | ACCEPTED for continued use, `5536d7d7` stays on the phone. The 12:22 SLPI crash is unexplained |
| Rear cameras, cover touch | ACCEPTED, installed with in1. Inner camera parked |

## On hold

- **Sustained load on the phone.** Builds stay on cat5. The 18 % after the build is explained in the [record](https://github.com/Drzet/razr2022_nuc/blob/ff11fd04c5c91d76973b54996481bac33ea8186e/docs/handoffs/oneli-native-build.md): about 1200 mAh drawn, so roughly 1500 mAh usable of 2788 [INFERRED from logs]. The hold stays: the battery level is not in the records, the charger gave about 7 W while 8 build jobs needed more, and the chip reached 95 °C. No charging changes.
- Folded use, ultrawide 1080p, OV50A tuning, DP audio, dock and GPU patches: no release.

## Watch in normal use, no test sessions

Inner touch I2C timeout, inner panel second attempt (2 of 3 starts), `systemd-backlight` failures, Plasma crash, SLPI crashes, docking and screen wake. Whether windows still fit after turning in a new session is the one installation check without a result: just notice it. Save logs only when a fault occurs.

## Way back to cover3

`desktop-install back` from `claude/inner-touch` at `f929659e` or later, because older versions leave the fingerprint part. It does **not** remove the rotation: that needs `rotation-install back` from `455a53eb` separately. Both are checked with stand-ins only, so use them only if in1 fails.

Owner controls relay, merges, branch deletion and hardware.
