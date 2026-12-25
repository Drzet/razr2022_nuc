# Inner touch · handoff · 24 December 2026

**Frozen by the owner, 25 December 01:15: "a fairly usable desktop now".** This is the state to install, nothing is added to it before that. **Not installed yet**, the RAM trial was still running then.

| Frozen | |
|---|---|
| Kernel image and modules | unchanged since the build from `aff3d0f7`, hashes checked by `build-image` |
| Phone's KDE settings | saved on cat5 by `try-inner-touch freeze` or `back`, private, never in the repo |
| Setup scripts | `oneli-screens`, `fit-inner`, `fit-windows.js`, `login-keyboard` |
| Packages | `maliit-keyboard`, `qtwayland5`, Debian 13 |

**The installation must bring** the scripts above, the saved settings, and `fit-windows.js` as a permanent KWin script (until now only per session). Older scripts that look for `DSI-1` as the cover must be adapted, and the way back to cover3 kept. Installation needs Astra's release.

**Camera check before the installation: PASS, 25 December 01:38**, released at `2b245282`, run once on the frozen system from RAM (`camera-check` at `e4f713d6`).

| | |
|---|---|
| Image | `91238e9e61c3ac9a7841e728d098b497e4ba4ac7cda3c23ea9b5c8dc01da4ca9`, oneli-shell-91238e9e.img |
| Modules | `b7e0f1b4eb9b66a8e797d4bcdbb0822fee1e72f99d1babb405027988d0913b42`, id file `d88b45fa005874b085b82e31fa82c06c9ec1b1ba73d12a2032f034770d3519d9` |
| Phone | runs exactly this kernel and modules, `boot_a` still holds cover3 |
| Access | desktop user sees both rear cameras, inner one absent, decoder is `/dev/video0`, media service running (restarted with the camera plugin before) |
| Main camera | six starts, 720p and 1080p in turn, 1 to 3 ms apart, sensor still powered before 5 of 5 restarts, 8 good frames each |
| Ultrawide | one start, 8 good frames |
| Off when unused | sensors, lenses, supplies within 1 s, after the lens test within 3 s. Lenses off while only open, on at a position |
| Batteries | flip 37.1 to 37.2 C, main 35 to 36 C. No new fault, health as recorded |
| Packages added | 2 for the tools, 11 for libcamera, none replaced |

**Installer, for review, not run on the phone:** `desktop-install`. It installs in place, from the running trial: everything else is on the phone already and was tested there.

| Step | Does |
|---|---|
| `check` | read-only: hashes against the build's list, image, modules, start program and firmware against cover3 (`camset check --baseline`), phone runs this set, `boot_a` and modules of cover3, camera check passed, every part of the setup, battery monitoring. Writes the manifest |
| `go` | the same check, saves KDE's settings, asks, adds the window script for every session (`/usr/share/kwin/scripts/oneli-fit-windows`), writes **`boot_a` only**, starts, checks again: image, modules, cameras, both touchscreens, decoder, window script, health |
| `back` | cover3 from any state, through fastboot when nothing starts or the login fails. Then removes camera software, layouts, login keyboard, window script and exactly the packages apt noted for the screen keyboard, and restores KDE's settings from before the trial. Changes made in KDE after the installation are saved on cat5, not carried over |

Older scripts on the phone need no change for the two screens: battery monitoring passed under this kernel. Checked with a stand-in phone (`simulation/test_desktop_install.sh`): refusals before writing, failed flash, a system that does not start, way back from each, missing cover3 modules. **`desktop-install check` on cat5 and the phone, 25 December 01:43, scripts of `17955b99`: PASS, ready to install** (owner reported the result line, the manifest is on cat5, private). That includes `camset check --baseline`, so start program and firmware are the same as in cover3. Not run on the phone: `go` and `back`.

**Installation released at `6faf7d4b`, one run.** `install-now` checks the conditions that `desktop-install` does not check itself (same start as the camera check, released hashes, complete saved settings, no other device in fastboot, both batteries below 40 C and above 25 %), read-only, then runs the released `desktop-install go`, unchanged since `17955b99`.

**Installed on `boot_a`, 25 December 01:53, checks after the login not finished.** The system starts normally from flash. Inner panel again at the second attempt (status 0x0c, then 0x9c), so first attempts have failed in 2 of 3 starts.

- **Touch at the login window works:** cursor and screen keyboard appear (owner, 01:58). His first report "touch login doesn't work" meant the **fingerprint reader**. That is not switched on: its drivers are held back on purpose and Astra has not released it for login.
- Found while looking: **the cover's touch was on** (`cyttsp5 inhibited 0`).
- **Installer mistake:** the phone still had the `oneli-screens` of the trial's start, from before the cover touch switch. In the trial `fit-inner` had switched it off for that start only. `desktop-install check` did not compare the tool on the phone with the frozen one. It does now, and `phone-parts add` installs the frozen one.
- Correction without a restart: `fix-cover-touch`. The script records the fingers that the cover reports before it switches it off.

**INSTALLED, 25 December 02:05. Fingerprint on.** Owner's order at 01:59: "enable everything". `enable-all` at `89377f4d`:

| Check on the installed system | Result |
|---|---|
| Image in `boot_a`, kernel, all modules | exactly the released set. cover3's image and modules kept for the way back |
| Cover touch | off, also after a restart (`oneli-screens` was replaced before). The record of its fingers was taken when it was off already, so it says nothing about the time before |
| Screen layout, screen keyboard, packages, access rule, battery monitoring | all there |
| Cameras after a fresh login | both rear ones for the desktop user, media service running, everything off within 1 s |
| Touchscreens, video decoder | PASS |
| **Fingerprint** | sensor opens under `in1`, 3 saved fingers, on for screen unlock, sudo and admin windows. unlock seen at 10:09 |
| Window script | **not known.** My check did not reach KDE's session bus ("Failed to connect"), so its "WRONG" is a fault of the check. Corrected |
| Differences to the record | network interface `onl` gone, the cover's `systemd-backlight` no longer failed |

**The fingerprint part goes beyond the release at `6faf7d4b`, for Astra to check.** The login after a start keeps asking for the password. `desktop-install back` removes the fingerprint part first.

**Unlock by finger works, seen on 25 December 10:09** (Claude session running on oneli, read-only, report through the owner). Locked at 10:09:27, reader active after the tap at :31, unlocked at :36. The same pattern in the log at 09:14. The owner's report of 08:54 was probably the login window, which takes only the password by design [likely, not proven]: a failed test at 10:07 was a log-out, not a lock. Not tested: wrong finger, reader timeout and retry, lock by the power key, each finger.

**Clock lost at power-off, cause confirmed on the phone:** `rtc@6100` (`pmk8350_rtc`) is disabled, there is no `/dev/rtc*`. No effect on the finger unlock seen.

- **Do not only enable the node.** Without a stored offset `rtc-pm8xxx` returns the bare counter (read in its source), and with `CONFIG_RTC_HCTOSYS=y` the kernel sets that as the time.
- Fix written by the session on oneli, **only there so far, not reviewed**: local branch `claude/oneli-rtc` (`dfab150`): device tree, `CONFIG_RTC_HCTOSYS=n`, a service that keeps the offset in a file. By its report not checked: the inner touch patch set, full build, boot, power-off. Needs a new kernel, Astra decides. Patch now on GitHub: branch `claude/oneli-rtc-patch`, `docs/evidence/oneli-rtc-pr.patch`, hash as reported.
- **Reviewed for this kernel, 25 December 12:18:** applies on top of all 66 patches, the device tree differs only in `status` of `rtc@6100`, its 10 script cases pass, `CONFIG_RTC_HCTOSYS=n` is needed as it says. No objection. Its `options.sh` starts from the monitoring build: for the next kernel add the patch and the option to `inner-touch/options.sh` instead. Not done: build, boot, power-off.
- **Candidates for the next kernel, nothing built:** this clock, the two `cci1` lines that free the fold line GPIO115 (`claude/oneli-sensors`), the inner panel's failed first attempt.

**Known faults that go with it, none hidden:** the I2C timeout of the inner touch (once, recovered), the inner panel's first attempt failed in 1 of 2 starts (retry worked), `systemd-backlight` fails for the cover at every brightness change (the cover is off, its link refuses the value with -EINVAL, harmless; the inner screen's failure at the start probably has the same reason [INFERRED]), one Plasma crash in the first start, all causes open. Folded phone and hinge are not handled.

**Result, 24 December 23:37, image built from `aff3d0f7`: inner display and both touchscreens work in the desktop, also in the dock with the monitor. One fault is open: the inner touch did not answer for about two seconds, once.** Not installed. The phone is back on iris3-cover3, `boot_a` unchanged, test parts removed.

**Prepared after Astra's review (`d6d916c7`), not run: separate screen layouts.** Same image, nothing compiled.

- **`oneli-screens`** keeps one KDE layout per kernel, for desktop and login window. It is needed because KDE knows these screens only by connector name, and DSI-1 is the cover in cover3 but the inner screen here. It runs before the login window and picks by the size of DSI-1. The first inner layout: **inner screen upright, cover off** (the owner wants the cover off). cover3 gets its own layout back, a later change in KDE stays with its kernel. `remove` leaves no trace. Touch is not turned in the driver.
- **Why cover off should also settle the login keyboard:** SDDM then opens one window only. With a monitor connected there are two again, and the same question. Not covered: a monitor KDE has not seen before, for which it makes its own layout with every screen on.
- **To be confirmed by the owner, one start, no dock:** `start` (where does the typed letter appear, is the picture upright), `screens` (KDE's state, number of Plasma crashes, touch still right), `back`. Results of the first trial are kept in a folder of their own, with Plasma's crash report.
- **`build-image` would have compiled again** after `login-back` was added. Astra's finding, right. The image takes only `options.sh`, `names.sh` and the patches from this folder (`build-lynx.sh` reads nothing else here), so only those count now. The hashes of the tested image and modules are checked before it is used again.

**Second RAM start, 24 December 23:52, same image, in progress:** the typed letter appears on the **inner** screen, the login picture is **upright**, the cover is off. New in this start:

- **The inner panel answered only at the second attempt** (status 0x0c, then 0x9c). The built-in retry worked. So the 120 ms wait alone is not a complete fix for the very first start, first attempts are now 1 of 2.
- `systemd-backlight` failed for both screens. It did not in the first start. Cause open.

**Found by the owner at 00:02, corrected in scripts, no kernel change, not yet seen on the phone:**

- **The dark cover still took touches, and they landed on the inner screen.** A side effect of switching the cover off: KDE then finds no screen of that size and falls back to the inner one. `oneli-screens` now switches the cover's touch off with the kernel's `inhibited` switch whenever the inner layout is used, `oneli-screens cover-touch on` brings it back. cover3 is not affected.
- The cover's touch: **confirmed by the owner, the inner screen stays quiet.**
- **Corners and camera hole hide parts of the desktop.** `fit-inner` adds an empty Plasma strip at the top and keeps the taskbar's contents out of the corners. Panels are kept per kernel too. Full screen programs still reach into the corners.
- **KDE's "keep this configuration" window was partly off the upright screen** (owner, scale 1.9), its button could not be reached. `kscreen-doctor output.DSI-1.rotation.none` turns the picture without a question.

**Same start, 25 December 00:18 to 00:58, settled with the owner on the phone, still no kernel change:**

| Question | Result |
|---|---|
| Is the touch area smaller than the screen? | **No.** Finger along all edges (`edges`): raw x 3 to 8638, y 1 to 19198, nothing missing on any side. Motorola's edge setting is not needed |
| Flickering line at the long edge in landscape | **KDE's rounding, not panel or driver.** At scale 1.9, 1080 pixels are 568 points = 1079.2 pixels, and the last row keeps old picture, different in each buffer (owner's video). **Gone at scale 2.** 1.25, 1.5, 2 and 2.5 divide both sides. The first inner layout now has scale 2, `fit-inner` corrects a scale that does not divide |
| Taps on browser tabs and taskbar buttons in landscape | reacted badly at 1.9. **At scale 2 the circle is under the finger and taps work.** Cause at 1.9 not investigated |
| Taskbar kept its portrait width after turning, clock gone | **mistake in `fit-inner`** (fixed width). Now full width with a fixed gap at each end. **Owner: full width with clock in landscape** |
| Windows and dialogs off the screen after turning | KWin only keeps a part of each window visible. `fit-windows.js`, a KWin script, makes them fit. **Owner: works perfectly.** Loaded for one session only (`windows`), to be installed with the image. Shrunk windows stay small after turning back |
| No screen keyboard at the login window | **fixed, owner: works** at login, on the lock screen and in Vivaldi. `maliit-keyboard` with `qtwayland5` installed from Debian, `login-keyboard` adds `--inputmethod maliit-keyboard` to SDDM's command in a file of our own. In the session: System Settings, Virtual Keyboard, Maliit |
| Brightness | **works**, 25 December 01:25: `bright` dimmed the panel through KDE (3515 to 528) and directly (500), seen twice by the owner. The slider in the display settings only acts after "Apply", the one in the taskbar at once |
| Right click by touch | KDE has none with two fingers. Holding works on icons, on empty desktop it opens edit mode (fixed in KDE's code). A tap can open the menu through Mouse Actions, "Left-Button" [read in the source] |

**The first build ended with a false alarm:** `module-diff` missed `mdt_loader.ko`. The fingerprint recipe has it inside the kernel (`CONFIG_QCOM_MDT_LOADER=y`). The check now reads the build's own `modules.builtin`. A driver that is in neither place still stops it. `build-image` run again only checks the finished build and compiles nothing.

**RAM start, 24 December 23:12 to 23:33:**

| Seen | |
|---|---|
| Inner panel | **first start worked at once**, status 0x9c at attempt 1. The 120 ms fix holds in this start |
| Screens | inner DSI-1 and cover DSI-2, both 60 per second |
| Inner touch | chip answers: GT9916P, firmware 0c00021d, configuration version 7, 8640 x 19200, 69 x 154 mm. No bus error |
| "FAULT" in the output | false alarm, the check took the line that registers the touchscreen for a fault. Corrected |
| Login window | **typed letter appeared on the cover**, as feared below |
| Screens dark after `login-screen` | **the script's mistake, not the panel or touch.** It restarted SDDM after 2 s, the new KWin got "Failed to open /dev/dri/card0 (Device or resource busy)", and SDDM did not try again. Another restart brought both screens back. The script now waits and checks. The layout itself, inner alone, is still untested |
| Desktop | logged in, picture on both screens |
| Plasma | `plasmashell` crashed once after the login and came back. Cause open, log is saved by `taps` |
| Direction of the picture | upside down against the phone: KDE's taskbar is at the end with the front camera hole (owner's photo) |
| **Touch in KDE, both screens** | **PASS**, circle under the finger, again after both screens went dark. KDE has the right sizes, 69 x 154 and 57 x 41 mm. Two fingers and release right, no bus fault |
| Raw numbers of the inner touch | turned by 180 degrees against the picture. **No touch inversion needed:** KDE rotates this screen by 180 degrees (`Rotated180`, scale 1.65, read from its settings) and turns touch with it |
| Why the picture was upside down | the same setting. KDE knows a screen without its own identity only by its connector name, and DSI-1 was the cover until now. So the inner screen took over the cover's rotation and scale [INFERRED]. To be set once in KDE |
| Dock | inner, cover and monitor right together in 12 samples, at full rate, owner confirms. In the whole start 161 samples with both internal screens right, none slow |
| **Open fault** | at 1204 and 1205 s two I2C timeouts of the inner touch (-110), then the DMA controller `900000` did not confirm a stop command. About two seconds without touch, **recovered by itself** |
| When it happened | **in the dock**, all three screens on, at least 14 s after the monitor came up (recorded from 1190 to 1270 s). Not at plugging in, and not at the screens going dark: that happened twice (1061 and 1338 s) without a fault. No other message in the ten seconds before |
| Cause of the fault | **unknown.** Either the touch chip held the bus, or the serial block or its DMA stopped. The log cannot tell them apart. If it comes back, log the level of the two bus lines at the timeout (`SE_GENI_IOS`), that decides it. No fix by guessing. Android switches this chip off with the inner screen, we do not, but the times above speak against that as the cause |
| Plasma's crash | SIGSEGV, no function names, so the cause cannot be read from it. Once, after the login with two new screens |

Branch `claude/inner-touch`. Directory [inner-touch](../../tools/native-shell/optional/inner-touch). Default builds are unchanged.

## What the image contains

Order of the patches, recipe in `options.sh`, 48 optional ones in all:

1. Desktop with rear cameras and cover touch (`ddc4009`) plus all six fingerprint patches (`e569d239`), so a finger can be saved. Both trees are merged into this branch, so one checkout has everything.
2. Inner display 0001 to 0005 (`d176891`).
3. **0001 inner touch**, **0002 size of the cover touch**.

Release `7.3.0-rc6-dpdiag-iris3-cover3-camera3-in1-g6ae444199945-dirty`, 61 characters. Work folder `~/oneli/intouch`, results `~/oneli/private/iris3-cover3-camera3-in1`.

## For Astra

1. This replaces the separate `iris3-inner1` run: same display checks, same script, wider base.
2. **Rail: L11C, not L13C.** `cape-oneli-pvt-overlay.dts` lists this board (0xC000) and moves the touch supply to L11C. L11C and L12C are both in inner-display 0004, so no new rail.
3. **Cover taps would land on the inner screen without 0002**, in any image that has the inner display. [Read in KWin 6.3.6, not seen on the phone]
4. `common.sh` and `desktop-trial` of the inner display take a name and folder from outside. Without them they do what they did.
5. Cover touch and the fingerprint sensor's secure bus share serial block 1. `check-shared` says so. The sensor stays off here, its two drivers do not load by themselves during the trial, as in the fingerprint trial. Fingers are not tested again.

## Hardware, from Motorola's sources

| | |
|---|---|
| Chip | Goodix GT9916, "Berlin D". Mainline `goodix-berlin` supports exactly this name |
| Bus | I2C, SE4 (`i2c@990000`), GPIO 16 and 17, address 0x5d |
| Interrupt, reset | GPIO 21 falling edge, GPIO 20 active low |
| Supplies | L11C 3.0 V, L12C 1.8 V, both shared with the inner panel |
| Range | 8640 x 19200, 8 points per pixel |
| Firmware | in the chip's own flash. Motorola only updates it, nothing has to be loaded [INFERRED: Android ran on this phone, so it is programmed] |

## Mainline driver against Motorola's

Power-on order, waiting times, register addresses, report format and checksums are the same.

| Difference | Patch |
|---|---|
| Mainline gives up at the first refused transfer after reset, Motorola repeats up to 20 times | repeats 5 times, 20 ms apart |
| Mainline always reports 10 points per mm, so the screen would be 864 x 1920 mm | takes the size from the device tree: 69 x 154 mm, as the panel driver |
| Mainline does not say which chip and firmware it found | one line in the log |
| Motorola has a stall watchdog, gestures, firmware update | not added |

**The I2C DMA fix (`cover-touch/0002`) is required** and already in the base. A read of this chip has the same form as the cover's, which failed after about 20.

**Why the size matters.** KWin gives a touchscreen to the output with the same size in whole mm, otherwise to the first internal one. That becomes `DSI-1`, the inner screen. The cover touch reported no size. The driver can only report whole points per mm, so cover touch and cover panel now both say 57 x 41 mm instead of 55 x 39. Only the reported size changes, not the picture.

## Session

On cat5, with the phone back on iris3-cover3, in a checkout of this branch at the commit given by the owner:

| Step | Does |
|---|---|
| `build-image` | copies the fingerprint build's kernel folder once, if it is there, and builds the rest on top. Checks rails, pins, sizes, patches, modules |
| `try-inner-touch start` | the display trial's own checks and record, modules, start from RAM, first answer of the panel, both touchscreens, then the login window |
| `try-inner-touch taps` | logged in, cover still on in KDE: five taps and two fingers on the inner screen, then KDE's circles on both screens, once more after they were dark, then the dock |
| `try-inner-touch back` | judges, restores KDE's settings, restarts to the installed iris3-cover3, removes modules and the one file in `/etc/modprobe.d` |

One start and one return. A touch fault does not end the test, the displays are tested all the same. `boot_a` is never written. If something other than iris3-cover3 is installed by then, the script stops and has to be adapted.

| Seen | Next |
|---|---|
| All PASS | candidate for the installed desktop |
| "direction is wrong" | the script names the device tree lines, no guessing |
| "device confirm failed: -6" or -107 | chip does not answer: rail or reset |
| "device confirm failed: -22" | something answers, but not this chip's way |
| Taps right, circle on the wrong screen | KDE's assignment, not the driver |

## Login window with two built-in screens

Read in the sources of SDDM 0.21 and KWin 6.3.6, not seen on the phone:

- SDDM opens one login window **per screen**. KWin gives the keyboard to each new window, so the last one can end up with it. That may be the cover. SDDM then asks for its main screen, and KWin can refuse. The result is not fixed, so the test looks.
- **Touching a login window gives it the keyboard.** The way out if it is ever wrong.
- **Seen on 24 December: the letter appeared on the cover.** `oneli-screens` replaces the earlier `login-screen`.
- **For daily use** the owner wants the cover off in KDE. `oneli-screens` does that for both. By hand: System Settings, Login Screen, "Apply Plasma Settings" copies KDE's layout to the login window.

## Checked offline

| Check | Result |
|---|---|
| All 66 patches in order on 6ae44419 | apply |
| Every C file they change, 59, arm64, W=1 | compiles without warnings |
| Settings | all requested ones hold after `olddefconfig` |
| Device tree against the base | 10 nodes added, 15 properties changed, all expected. Fingerprint's `check-shared` passes |
| Drivers in a simulated kernel | inner: corners, 1 to 10 fingers, release, 200 fast reports. With 1 or 3 refused transfers the patched driver starts, mainline does not. Damaged chip data is refused. Cover: 57.07 x 40.86 mm, taps as before |
| Tap test | right way, turned, mirrored, swapped, stuck and missing fingers told apart |
| `fit-windows.js` | in a real Qt script engine with stand-ins for KWin and six windows |
| `oneli-screens` | invented phone and KWin files: both layouts, changes kept per kernel, leftovers of a trial, damaged file, removed without a trace |
| Build and session scripts | run through with a stand-in build and phone, `desktop-trial` itself was replaced there |
| **Not checked** | the full build and link, KWin, everything on the phone. The simulated chip follows my reading of Motorola's code |

## Open

- **Touch now holds L11C and L12C while the inner screen is off.** The panel's "power off" then only cuts L1D and its two enable lines. The panel's first start is not affected, touch loads later. If the panel fails to come back after going dark, look here first. [INFERRED]
- Folded phone: the inner touch stays on, and the closed halves face each other. Needs the hinge sensor before daily use. Keep it unfolded in this test.
- Direction is assumed to be the picture's, Motorola sets no flip. The tap test shows it.

## Sources

Motorola [touch device tree](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-touchscreen-overlay.dtsi), [PVT overlay](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-pvt-overlay.dts), [driver e9dd9c32](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/tree/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/input/touchscreen/goodix_berlin_mmi), GPL-2.0. [Resolution patch in mainline](https://ratatoskr.run/linux-input/2026/03/3472539/t). KWin v6.3.6 `connection.cpp`, `applyScreenToDevice`. A OnePlus SM8450 port also [had to work around DMA on this same bus](https://github.com/Xlie-Electronic-Customs/linux/pull/9) for touch (search extract only, page not readable).

## Flicker and ghosting behind the taskbar when the screen keyboard opens (owner's video, 25 December, phone clock 16:59)

- **Seen, frame by frame at 30 fps:** the keyboard slides up through the area of the translucent taskbar in about 0.1 s. After that this strip alternates between two or three old pictures of the sliding keyboard, from 4.3 to 10.1 s, until something repaints the taskbar. After the keyboard slides out, a white line of one pixel above the taskbar comes and goes [INFERRED: same cause].
- **Cause: known KWin fault, [KDE bug 510197](https://bugs.kde.org/show_bug.cgi?id=510197).** `SlidingPopupsEffect::postPaintWindow` repaints only the window's final place, not where it was while sliding [read in 6.3.4]. The screen's buffers keep different old frames, hence the flicker. Not the panel, not the graphics driver.
- Fixed upstream `a17800d4` and for Plasma 6.5 `fef062cb`. Debian 13 has 6.3.
- **Way round:** effect "Sliding Popups" off (`kwinrc`, `[Plugins] slidingpopupsEnabled=false`). Given to the owner, result open.
- Also in the video: windows only as high as the cover allows although the phone is open. `fit-windows.js` shrinks a window opened while the phone is closed and does not give the size back. Reproduced with a real KWin 6.3.4: windows from before the closing get their size back, one opened on the cover stays small. Not changed yet.
