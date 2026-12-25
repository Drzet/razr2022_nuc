# Screens by the fold line · 25 December 2026

**Written and tested off the phone. Not on the phone.** Needs the installed `in2`. Released offline by item 2 of NEXT_TASKS at `16841d3`: then one short owner trial, then Astra reviews the result.

| Owner's decision, 25 December 16:34 and 16:36 | |
|---|---|
| Closing | lock, cover on, then inner screen and its touch off. Also although KDE shows the cover as disabled |
| Opening | only the inner screen. It stays locked until the finger or the password |
| Going dark | by KDE's own timer. No suspend: seen failing once, overnight before 19 December, never tested on purpose (note 2026-12-19-o) |

**`tools/fold/oneli-fold`**, a service as root. Polls GPIO115 four times a second "as is", never as an input and never with a pull (see [oneli-in2.md](oneli-in2.md)).

- Counts as open until a change was seen that lasts 1 s, so the wrong first value does nothing. The same after the sensor service was away.
- Cover first. The inner screen goes off only when KDE and the display driver say that the cover is on. If it does not come on within 6 s, everything goes back.
- Sensor service gone, line unreadable, program stopped or killed: inner screen and its touch come back (`ExecStopPost`).
- Monitors stay on. KWin moves them to the corner while the inner screen is off, their places and order are put back on opening.
- Cover touch through `oneli-screens cover-touch`. Its saved layouts are not touched.
- The login window is left alone. Closed at the login window, the screens change after the login, without locking.
- `oneli-fold-boot.service`, before the login window: a phone switched off while closed starts with the inner screen. The cover's `autoRotation` becomes `Never`: with only the cover on, KWin would turn it by the inner screen's sensor [read in the source].
- `oneli-fold on, off, state` as the desktop user. Off: closing does nothing, and a closed phone gets its inner screen back. Kept in `~/.config/oneli-fold-off`, so a taskbar button only has to make or remove this file. **No button yet.**
- KDE is asked to lock only if it is not locked: a second request sends a signal that hits KWin's own process group if the lock screen is not running [seen here].

**`tools/fold/fold-install go, check, back`** on cat5. One restart, because of the cover's rotation setting. `back` puts that setting back before the next login window.

## Checked

`test-fold`, 40 cases, a real KWin 6.3.4 and kscreen-doctor with two and three invisible screens: wrong first value, flicker, closing, opening, closed again while locked, sensor service gone and back, off and on while closed, cover that does not come on, service stopped and killed, locking that fails, unreadable line, monitor on the right and as main screen, start after switching off closed, cover3's layout, damaged file. Phone part of the installer with stand-ins: install, failed step and repeat, removal, damaged file.

**Not checked:** the phone, the real cover, the lock screen's picture on it, how taskbar and windows look there, unlocking by finger on the cover, a real crash of the sensor DSP, Debian's exact KWin 6.3.6.

## Owner's trial, 25 December, about 17:00

- Installed with `fold-install go`. It switches both ways (owner). The STOP at the end was wrong: `phone check` reads only the last 30 log lines, and the `runuser` lines push the result out. To be fixed.
- Opening is slow. The first `INNER.enable` did not take within the 6 s wait, the second did (about 147 to 154.7 s after the start). No kernel or panel message in that time, so nothing points at the panel. Why KDE did not take the first request is not known: the program did not write down the answer. [INFERRED] The cover had perhaps gone dark by the timer. KWin's test of a new layout is stricter then, and a refusal leaves nothing in KWin's log [read in 6.3.4].
- **Graphics fault in the same start, about 84 s after the opening.** 8 times `a6xx_gmu_set_oob: Timeout waiting for GMU OOB set GPU_SET: 0x0` from 238.68 s (the pasted output begins there, the next one shows earlier ones), `hangcheck detected gpu lockup rb 0` at 239.74 s with kwin_wayland as the task, one more timeout, then a reset that KWin survived.
  - [VERIFIED] `g01` on `claude/gmu` names exactly this message as an effect of the interrupt race it fixes. This kernel has neither `g01` nor `g02`.
  - [INFERRED] So this is that race and not the fold program. [VERIFIED] `hfi` stood at 16 in `/proc/interrupts` and `gmu` at 0, with no firmware fault logged, so the late interrupts do happen on this phone. 12 timeouts before the lockup, the first at 232.58 s, are more than one lost answer explains.
  - Similar: 16 such timeouts and 3 recoveries on 22 December, before the fold program existed.

## Update, 25 December

- Opening: screens awake first, then ask for the inner screen, look 1.5 s, ask again (up to 4 times). KDE's refusal is written to the log and asked again at once. A change to open has to last 0.3 s, to closed still 1 s. The order stays: inner on first, cover off only then.
- Places of the screens are only set again if they differ, so windows are not moved for nothing.
- `setpriv` instead of `runuser`: no more login lines in the log.
- `phone check` shows only this program's lines of its present run. `fold-install go` updates without a restart if it is already installed.
- `test-fold`: 47 cases pass, new ones with KDE refusing once, with and without a message.

**On the phone, 17:20, `6889ea60`, no restart: RESULT installed, it switched both ways.** Owner: quicker, the cover's lock screen is the right way up, the finger unlocks there.

| Uptime | Program's log |
|---|---|
| 1467.2 s | locked |
| 1468.4 s | cover on, inner screen and its touch off |
| 1483.6 s | request 1 did not bring the inner screen, 1.8 s. KDE said only "Enabling output 1" |
| 1484.5 s | inner screen on, cover off. Request 2, 2.7 s |

- Opening now takes about 3 s from the fold to the end, before it was more than 7 s.
- **Open:** in both logged openings the first request did nothing and KDE reported no error. The cause is not known. It costs about 1.8 s. `test-fold` does not show it, so it needs the phone's real screens or its full desktop.
- The kernel log of this run was not collected, so this run says nothing about the graphics fault.

## Correction after Astra's review, 25 December, installed 17:39

After an outage of the sensor service, closing was no longer noticed: the program forgot its request for the line without closing it, and the kernel refuses a second one. Now it closes the request first. `test-line` runs the real `line()` and `watch()` with a chip that refuses a second request: 5 cases pass, the old program fails 4 of them. `test-fold` runs it too, all its cases pass. The program also accepts in3.

**On the phone, `a3e1d356`, no restart: RESULT installed, it switched both ways.** Closing 0.9 s after the lock, opening 2.9 s with the second request, as before. The outage of the sensor service itself was not provoked on the phone.
