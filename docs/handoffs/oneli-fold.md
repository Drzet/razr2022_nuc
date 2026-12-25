# Screens by the fold line · 25 December 2026

**Written and tested off the phone. Not on the phone.** Needs the installed `in2`. Released offline by item 2 of NEXT_TASKS at `16841d3`: then one short owner trial, then Astra reviews the result.

| Owner's decision, 25 December 16:34 and 16:36 | |
|---|---|
| Closing | lock, cover on, then inner screen and its touch off. Also although KDE shows the cover as disabled |
| Opening | only the inner screen. It stays locked until the finger or the password |
| Going dark | by KDE's own timer. No suspend, the phone does not wake from it |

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
