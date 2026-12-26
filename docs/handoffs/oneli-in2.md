# Next desktop kernel in2 · 25 December 2026

**Built and RAM start PASSED, 25 December, 16:11 to 16:19, one start. INSTALLED the same day, before 17:00** (owner's report, accepted by Astra in the queue `5c72e621`). The fold installer only works on in2 and restarted the phone normally into it. The output of `install-in2` was not kept here. The clock over a power-off without internet is not reported yet. Way back: `fold-install back`, then `install-in2 back`. Next kernel: [in3](oneli-in3.md).

| | |
|---|---|
| Image | `b1cab736a82bcacae20668388f05f36004f1d69459e35047e662ade71408e7ef` |
| Modules | 413, `812e5cc9d9ad33d433d1a0508536623b66a04a49cc304108f4318e07a53c82e7`, id file `4812105d60569009c65396d63849172f3e34b27c094cbf9e14d3b69f4dd27238` |
| `check-recipe build` with the two real images | PASS |
| Clock | rtc0, 10 in 10 s, kernel did not set the time, save works. **Without internet**, so not compared with network time |
| Touchscreens | both, right size, no fault |
| Ultrawide | 720p, 480 frames, 30.01 per second, longest gap 34.8 ms, both lenses, all off within 3 s |
| Kernel messages about camera bus, clock, touch | none in the first run |
| Owner | login, touch, screen keyboard and rotation as usual |
| Inner panel | second attempt again, the old fault |

**Fold line, GPIO115: open = 0, closed = 1, but the very first reading was wrong, probably a start value.** Read with a known position in the same start, 16:21: open 0, closed 1. The second run says the same, four clean changes.

**In the first run the line said 1 (closed) for at least 3.6 s although the phone was open** (owner). Then 0 at 3.6 s, and after that exactly the two closings that were asked for.

**Likely cause: the line is not a switch, the sensor DSP writes it** [INFERRED, from three facts]:
- In in2, 16:23, phone closed: `gpio115 : out high func0 2mA no pull`, `UNCLAIMED`. The pin is an **output** and holds 1. Our reader asks for the line "as is" and never makes it an output, and it follows the fold.
- Motorola's file for the DSP names it `hinge_state_gpio = 115`, next to `flip_state_gpio = -1`.
- Motorola's `key_swap` node reads it with `key_swap,poll`, not with an interrupt.

So it holds a start value until the DSP has worked out the hinge for the first time. When that happens is not known: at the first movement, or after some time.

**What follows for the program that uses it, and for later kernels:**
- **Never make GPIO115 an input, never give it a pull.** The direction is one shared register bit, that would switch the DSP's output off. So no `gpio-keys` or `SW_LID` node in the device tree, against what [oneli-sensors.md](oneli-sensors.md) suggested, and no edge events of the GPIO device either, because they need an input. Ask "as is" and poll, as Motorola does.
- A "closed" at the start must not switch the inner screen off. Start as open, act only on a change that was seen and lasts.
- It works only while the sensor DSP runs with its files (`oneli-sensors.service`) [INFERRED]. After a DSP crash the value may be old: treat the time until the next change as unknown.

To look at after an installation, without a session: the reading right after a start, before the phone is moved. No reason against the kernel itself: nothing uses the line yet.

**Changed after the build and the start:** `common.sh` only. The first try of `try-in2 start` stopped with "boot_a is not the installed in1" less than a minute after a start of the phone, although boot_a was right (read again: same hash). The script took "could not be read" for "another content". Now it tries five times and says which of the two it is. The recipe and the image are not touched. `test-trial`: 59 cases.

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

`test-trial`: build, session and installer against a stand-in phone, 59 cases, among them refusals before writing, in2 that does not start, failed flash, dead phone, stuck service.

## Screen switch by the fold line: owner's decisions, 25 December 16:34. Written since, see [oneli-fold.md](oneli-fold.md)

- **Open: only the inner screen.** No remembering of other layouts.
- **Closing: lock the desktop, cover on**, inner off, cover touch on. Although KDE shows the cover as disabled.
- **"Sleep should be on timer":** taken as the screen going dark after KDE's own time, not at closing. No real suspend: seen failing once, overnight before 19 December, never tested on purpose (note 2026-12-19-o).
- A button in the taskbar switches the whole function off, then closing does nothing.
- With a monitor: not decided, the monitor stays as it is.

## Not checked

The way back on the phone. The clock over a power-off is shown by the first ordinary power-off after an installation.

## Afterwards

The program that switches the screens by the fold line is not part of in2. It uses open = 0, closed = 1, and must not trust the first reading, see above. The inner panel's failed first attempt has no known cause and is not in the recipe.
