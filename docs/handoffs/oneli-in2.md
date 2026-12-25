# Next desktop kernel in2 · 25 December 2026

**Recipe accepted (`89223e17`). Build, RAM session and installer written, a to d of item 2 done, all tests pass. Released: one build on cat5 and one RAM start. Not released: writing `boot_a`. Nothing built, nothing on the phone yet.**

in2 = the installed in1, all its patches unchanged, plus the clock (`rtc/0001`, `CONFIG_RTC_DRV_PM8XXX=m`, `CONFIG_RTC_HCTOSYS=n`) and the free fold line (`in2/0001`: `cci1` keeps only GPIO208/209). GPIO115 confirmed on in1 on 25 December 14:24: pins 114 and 115 belonged to `ac16000.cci`. Everything in `tools/native-shell/optional/in2`.

| Command on cat5 | Does |
|---|---|
| `build-in2` | recipe check, copies in1's kernel folder on cat5 (no download), builds in `~/oneli/in2`, checks the finished image against the installed one |
| `try-in2 start` | the one RAM start with all checks, then back to in1 after Enter. A second `start` is refused, `checks` can be repeated while in2 runs |
| `try-in2 back` | in1, modules of in2 off the phone |
| `install-in2 check, go, finish, back, status` | **`go` refuses until the file `in2/released-boot_a` holds the SHA-256 of this very image.** Astra adds it after the RAM result |

## a. Check

- `check-recipe source`: 33 build inputs, the 66 patches, base, default list and settings of in1 by content, against `accepted` and Astra's two reference values. `options.sh` may set nothing else. **Never says PASS.**
- `check-recipe build IN1.img NEW.img`: only this says PASS. in1 is pinned by the hash of its image. Settings and device trees are read out of both images. Exactly three properties may differ, `cci1` must point to `cci3-default-state` and `cci3-sleep-state`. Start files must be identical, only BusyBox, Dropbear and two system libraries may be compiled anew, that is printed.
- `test-recipe IN1.dtb NEW.dtb`: 39 wrong versions are refused, among them all 11 cases of the review, the good recipe passes.

## b. Clock service

Leaves at once if the running device tree has no clock switched on. If the driver fails, 2 s instead of 5. `clock-service install, state, remove`. `install-in2 back` removes it. 16 cases. The RAM session does not install it.

## c. RAM session, one start

in1 on cat5 and phone checked first. Then: time not changed by the kernel, counter runs, one `save` with the real script and counter (its file only in memory), login, both touchscreens, ultrawide 16 s at 720p with frame rate and kernel log, both lenses, everything off afterwards, decoder, fold line closed and opened twice, the owner's look. A failed step is named and the others still run. **Without internet** the save is told that the time is right, and the output says so: then the comparison with the network is not shown. No power-off.

## d. Installer

Way back in1, checked by content on cat5 and by every module file on the phone before anything is written. `boot_a` only. Needs the passed RAM start of the same image. `back` from any state, refused if in1's modules are missing on the phone.

`test-trial`: build, session and installer against a stand-in phone, 56 cases, among them refusals before writing, in2 that does not start, failed flash, dead phone, stuck service.

## Not checked

The kernel build, everything on the phone, and `check-recipe build` with the two real images: here only images made up around the two compiled device trees. The clock over a power-off is shown by the first ordinary power-off after an installation.

## Afterwards

The program that switches the screens by the fold line is not part of in2. It needs the level that this session finds. The inner panel's failed first attempt has no known cause and is not in the recipe.
