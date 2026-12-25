# Next desktop kernel in2: recipe · 25 December 2026

**Recipe only. Not built, not started, no build released.** Item 3 of NEXT_TASKS at `dc76bb04`. `tools/native-shell/optional/in2/options.sh` = the installed in1, all its patches unchanged, plus two changes and two settings. Kernel name `7.3.0-rc6-dpdiag-iris3-cover3-camera3-in2-g6ae444199945-dirty`, 61 of 64 characters.

| Addition | Why |
|---|---|
| `optional/rtc/0001-oneli-rtc.patch`, `CONFIG_RTC_DRV_PM8XXX=m`, `CONFIG_RTC_HCTOSYS=n` | clock that survives a power-off. Package imported from the reviewed patch (SHA-256 `a399f685...`). Needs its service on the phone, see [oneli-rtc.md](oneli-rtc.md) |
| `optional/in2/0001-oneli-free-the-fold-line.patch` | `cci1` keeps only the pins of the bus in use, GPIO208/209. GPIO115 is the fold line |

**GPIO115 confirmed on the running in1, 25 December 14:24, read by the owner** in `pinmux-pins`: pins 114 and 115 both belong to `ac16000.cci`, function `cci_i2c`. No longer inferred.

**Different from the queue's wording:** the additions are in their own folder, not in `inner-touch/options.sh`. The tools there (`desktop-install`, `build-image`) describe the installed in1 and its way back, a changed patch list would break them.

## Checked, offline

`in2/check-recipe IN1.dtb IN2.dtb`: patch list and settings are those of in1 plus exactly these. Both patches apply on top of all 66. Device tree compiled before and after: three properties differ (`cci1` pinctrl-0 and -1, `rtc@6100` status), GPIO114/115 have no user left, inner touch and fingerprint pins as before. The 10 clock cases pass.

**Not checked:** kernel build, start, ultrawide with this change, clock over a power-off, fold line.

## Still to write before a build can be released

1. Build and checks for in2 (as `inner-touch/build-image`, count 50), in its own folder.
2. RAM start with one session for everything: ultrawide short check, clock, fold line. Way back is a restart, in1 stays on `boot_a`.
3. Installer with **in1** as the way back.
4. Clock service on the phone.

## Fold line, after the first start of in2

`tools/sensors/sensor-check` already has the test: close and open twice, it prints which level means closed. After that a small program of ours can read the line and switch: closed = inner off, cover and its touch on. That needs no further kernel [plan, not written]. Open questions for it: closing must not send the phone to sleep, and `oneli-screens` keeps the cover off today.

## Not in the recipe

The inner panel's failed first attempt (2 of 3 starts): no cause known, so no change.
