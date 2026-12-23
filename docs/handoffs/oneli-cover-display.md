# Internal screens · feasibility · 23 December 2026

**The cover screen is feasible and clearly the easier one.** It ran on the phone on 23 December from a RAM-only image. **The owner asked for this directly on 23 December and runs the RAM test himself. Astra gets the result afterwards.** It is not part of any default build and does not touch the monitoring candidate.

## Result on the phone, 23 December 15:48

**The cover works, also together with an external monitor.** Image `0dfb3125`, RAM only, run by the owner, with photos.

| | Result |
|---|---|
| Picture | complete, colours in the right order, upright with the cameras at the top, not mirrored |
| Panel | answered 0x9c once (on and healthy); a second status read failed with -61, not explained, no visible effect |
| Brightness, off, on again | commands accepted |
| Two screens | each showed its own picture. Docking caused no reset |
| Speed | cover alone 30.0, after off and on 44.3, with the monitor 52.5 pictures/s. Expected 60. None missed |
| Monitor, 1366x768 through the dock | 59.9 pictures/s, but **slanted and doubled** |
| Kernel | known `clk-rcg2` warning; GPU firmware missing because this image carries none |

**Speed, solved in the second run (23 December 17:46, image `1f813a55`, cat5 only, owner saw no flicker).**

| Link per lane | Drawn live | Finished pictures |
|---|---|---|
| 394 Mbit/s, Motorola's speed | 29.9 per second | 30.0 |
| 480 Mbit/s | **59.8** | **59.8** |

No pictures missed. Drawing takes 0.7 ms and is not the brake. At Motorola's speed a picture takes 14.6 of 16.7 ms and Linux then misses every second refresh. The driver now uses 480 Mbit/s as its only mode. That build has not run yet; the setting is the one measured here. 480 is above Motorola's own setting, so watch for picture faults in longer use.

**Failed status read: a real fault, not harmless as written here first.** In both RAM runs the failed read was the first start after boot, all later ones answered 0x9c. Seen under Debian on 23 December, 18:08 (`d28a6a78`): the first start leaves the panel black without any kernel error, the login screen draws to it all the same, and the rate is exactly 30.0. That is what this display driver falls to when the panel sends no refresh signal (`sync_cfg_height` = twice the lines). Off and on once: picture and login screen are there. So the 30.0 in the table above was at least partly this fault and not the link speed. After the off/on in run 1, Motorola's speed gave 44.3; 480 Mbit/s stays.

Ruled out on 23 December, 18:27 (build from 86d2e3f): the driver switched the panel fully off when it loaded, started it, got no answer, repeated from a full power-off, and again got none. So the panel's power is not the cause; the first setup of the DSI link is. `link-compare` records link registers, clocks, pins and rails in the black state and after one off/on, and prints the difference; it has not given a result yet. Its first version also read the whole display clock block through debugfs, which crashed the kernel. Do not read `/sys/kernel/debug/regmap/af00000*`.

**Failing against good start, 18:43 (`link-compare`):** no refresh signal at all in the failing state (0 of 300 samples of GPIO87, 5 of 300 afterwards). Link controller, PHY, lanes, pins and the clocks as Linux reports them are equal, apart from read-back values and calibration jitter. So the settings are right and something does not take effect the first time. Suspect: the clock hardware against what Linux believes. `cover-wake` now prints those registers at each start.

**Workaround in the boot image:** `cover-wake` starts the cover, asks the driver whether the panel answered (`/sys/module/panel_oneli_cover/parameters/answers`), and otherwise switches it off and on again, up to four starts. By hand on the phone: "panel answers at start 2", login screen on the cover. Its first place in `dp-up` was too early: `msm` has no display device until the USB-C drivers are loaded. Now it runs right after them; that build has not run yet. It uses only the cover's connector. Runs since 18:55: login screen and KDE desktop on the cover without help, docked, with the monitor.

**First start, clocks ruled out:** byte, pixel, escape and gate registers are identical in the failing and the good start. **Solved, 19:33:** "panel answers at start 1". Linux resets the PHY before the DSI controller's clocks are on, Motorola turns them on first and also sets bit 24 of the reset. The driver now does it Motorola's way. `cover-wake` is no longer needed and can go with the next build.

**Picture split and wrapped vertically, 19:00:** at 198 s one picture to the cover never finished (`frame done timeout`, `kickoff timeout`), probably while the cable moved to the dock. Every later picture was shifted, and commands failed with -110 until the cover was switched off and on. Linux resets its display controller after such a timeout but not the DSI link. The driver now restarts the link as well ("link restarted after a lost picture"). Not yet run; what stops the picture in the first place is open.

**Visible size, measured 19:31 with `cover-wake --ruler`:** the panel takes 600 lines, lines 16 to 588 are visible, 573 as in Motorola's specification. 16 are hidden at the hinge side (first lines), 11 at the camera side. All 800 columns are visible. A first try told the panel to start at line 16 and sent 574 lines (`2809935`, `iris3-cover1`, RAM only). The panel ignores the window: with starting lines 0, 8 and 16 set on the running panel the picture did not move. With fewer than 600 lines it fills from the camera side and leaves a strip of unwritten memory at the hinge side.

So the panel now always gets 600 lines and Linux sees 800x573. `motorola,panel-lines = <16 600>` in the device tree makes the DSI bridge run the hardware with 600 lines, and the display planes are placed 16 lines down; the hidden lines stay black. An external monitor is not affected. Release name `-dpdiag-iris3-cover2`, apart from the RAM test `iris3-cover1`.

**20:05, `iris3-cover2` from `e7a2125`, RAM only: picture complete, no strip.** The panel answers at start 1, decoder, monitor output, battery and heat logs pass. `boot_a` still holds iris2. Open: longer use in the dock (does the cover survive docking, does the link restart work), scaling and brightness under KDE, screen timeout.

`cam_therm` read 60 to 63 °C in all runs while its neighbours read 34 to 37 °C and the owner felt no heat at the camera. Treat it as wrong; it is not part of the surface estimate.


**Slanted monitor.** Older, separate fault: the same with all kernels so far. 1360x768 is straight. Continued on branch `claude/dp-1366`, `docs/notes/dp-1366x768-2026-12-23.md`.

## Why the cover screen

| | Cover | Inner |
|---|---|---|
| Fitted panel (stock boot data, 15 Dec) | BOE 2.69", 800x600, 60 Hz | CSOT NT37701A v2, 1080x2400, up to 144 Hz |
| Link | DSI1, two lanes, uncompressed | DSI0, four lanes, DSC compression |
| Start sequence | 8 register writes, wake, on | about 20 writes, several with unexplained vendor values |
| Risk specific to it | none found | compression tables must match exactly. Nothing Phone 2, same chip, had a broken picture until its table was corrected |
| Supplies missing in our board file | L2C 1.8 V, L3C 3.0 V | L12C 1.8 V, L1D 1.2 V, and the 3.0 V feed is not fully clear |
| Use with the phone closed in the dock | visible | hidden |

Both screens are left on by the bootloader. On 16 December the display registers showed it feeding both: the inner picture from 0xb8000000, the cover picture from 0xb89e3400. **Owner, 23 December 04:56:** the cover shows the Moto logo while Linux runs (the inner screen shows our boot text). So the panel, its power and its link work, and nothing in Linux turns it off. The panel most likely keeps showing the last picture from its own memory after the desktop's display driver takes over [INFERRED].

This is also a burn-in risk today: a fixed picture on an OLED for as long as the phone is on. A cover driver would fix that too, because the screen could then be blanked.

## What is ready

- [Patch](../../tools/native-shell/optional/cover-display/0001-oneli-cover-display.patch): panel driver as its own module, the SM8475 display PHY settings from the Nothing Phone 2 port, two supplies and the DSI1 nodes. Applies on the default stack and on Iris2.
- [RAM image recipe](../../tools/native-shell/optional/cover-display/ramboot/build-ramboot): same base (`fc07972`, qualified init) and method as the flip battery image. **Image `oneli-covertest-0dfb3125.img`**, SHA-256 `0dfb31250f71e3882207a354de5cf427d9d544b46d6c4c68774d33c52c295b09`, release `7.3.0-rc6-dpdiag-cover1-g6ae444199945-dirty`, [artifact 17632142048](https://github.com/Drzet/razr2022_nuc/actions/runs/51257442027/artifacts/17632142048), kept 90 days.
- Checked on the hosted runner: 16 device tree differences and one added setting, all for the cover; the ramdisk differs only by the test files and the cover module; start order; the test program from the image ran on a virtual display at 60 pictures/s including off and on again ([build](https://github.com/Drzet/razr2022_nuc/actions/runs/51257442027), [image checks](https://github.com/Drzet/razr2022_nuc/actions/runs/51259918920)). The build run is marked failed only because of a scripting slip in its last check job; the same checks passed on the same image in the second run. A virtual display proves the program, not the panel, its driver or the wiring.
- Pins: reset 123, power enables 127 and 128, tearing signal 87. No use of these pins or of L2C/L3C found in the camera and fingerprint branches. Voltages are the ones Motorola uses.

The test shows a picture, moves a square and counts pictures per second, changes brightness, switches the screen off and on, then waits for the external monitor and gives it a **separate** picture. The driver also asks the panel for its status: 0x9c means on and healthy.

## Risks

1. **It can take the external monitor down with it.** With DSI1 enabled, the display driver starts only after the cover panel driver has loaded. If that is missing or fails, there is no DisplayPort either. SSH still works.
2. The PHY settings are proven on another phone with this chip, not on this one.
3. The secondary tearing signal ("mdp_vsync_s") follows Motorola's setting, untested here. If wrong, the picture updates slowly or not at all.
4. KDE will see a second monitor. The login screen would no longer lose its last screen on undocking, which may help the known greeter problem [INFERRED].
5. OLED burn-in and some extra heat near the flip pack, not measured. Use low brightness and a timeout.

## Owner run, about 10 minutes

Nothing is flashed or installed. Debian on the phone is never mounted. Do not run `push-modules`. After 30 minutes the phone restarts into the installed system by itself.

**A. Get the image on cat5.** Continue only if it prints `OK`.

```
mkdir -p ~/oneli/cover && cd ~/oneli/cover && gh api repos/Drzet/razr2022_nuc/actions/artifacts/17632142048/zip > image.zip && python3 -m zipfile -e image.zip . && echo "0dfb31250f71e3882207a354de5cf427d9d544b46d6c4c68774d33c52c295b09  oneli-covertest-0dfb3125.img" | sha256sum -c
```

**B. Start it.** Unplug everything, shut down, then hold Volume Down while switching on until fastboot appears. Connect to cat5.

```
cd ~/oneli/cover && echo "0dfb31250f71e3882207a354de5cf427d9d544b46d6c4c68774d33c52c295b09  oneli-covertest-0dfb3125.img" | sha256sum -c && sudo fastboot boot oneli-covertest-0dfb3125.img
```

**C. Watch the cover, about 1.5 minutes.** Picture with TOP arrow and colour bars, moving orange square, dim and bright, dark for 6 s, picture again.

**D. Get the result.**

```
sudo ip addr replace 172.16.42.2/24 dev usb0; sudo ip link set usb0 up; cd ~/oneli/cover && L=cover-$(date +%H%M).log && ssh -o ConnectTimeout=10 -o LogLevel=ERROR -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null root@172.16.42.1 '/bin/cover-report; echo ==FULL; cat /run/cover.log /run/dp-up.out /run/oneli-up.log /run/cover-dmesg' > $L; sed '/^==FULL/,$d' $L
```

**E. External monitor, only after a pass.** Move to the dock only when the cover says "waiting for the monitor", then wait one minute. This image never lights a monitor that is already connected when the test starts (a gap in `covertest`: only screens found later are switched on), so a dark monitor in that order proves nothing. Expected: a different picture on each screen. Then back to cat5 and repeat D. A reset while docking is the known USB fault, not a cover result.

**F. Go back.** Hold the power button until the phone switches off, then start it normally.

**Stop without a second try** if there is no picture and D gives no answer.

## Second run: what limits the speed

Built on cat5, not on hosted runners (owner's decision, 23 December). The first build copies the existing build folder and compiles only what changed.

```
cd ~/oneli/razr2022_nuc && git fetch -q origin && { [ -d ~/oneli/cover-src ] || git worktree add -q --detach ~/oneli/cover-src origin/claude/cover-display; } && git -C ~/oneli/cover-src checkout -q --detach origin/claude/cover-display && sudo -v && time ~/oneli/cover-src/tools/native-shell/optional/cover-display/ramboot/build-ramboot ~/oneli/cover-build
```

Start as in B, with:

```
I=$(ls -t ~/oneli/cover-build/*/oneli-covertest-*.img | head -1); H=$(sha256sum < "$I" | cut -c1-8); case "$I" in *-$H.img) echo "starting $I"; sudo fastboot boot "$I";; *) echo "STOP: image damaged or missing";; esac
```

Built on cat5 on 23 December, 17:43: `oneli-covertest-1f813a55.img` from 46da645, 43 minutes with 2 workers and 66 minutes of processor time. That is close to a full compile, so the finished objects were not reused as intended; reason not known yet. The script now uses all cores.

Cat5 only, about 2 minutes, then command D. It measures normal link and fast link, each with live drawing and with finished pictures. 60 only with finished pictures: drawing was the brake, keep Motorola's speed. 60 only on the fast link: use it, if the picture is free of flicker. This image also lights a monitor that is already connected.

## Limits of this test

KDE, the GPU, touch and Bluetooth are not part of it. The first picture may look garbled until the screen has been switched off once: the Nothing Phone 2 port reports this and has a fix we have not taken. A failed cover driver leaves both screens dark in this image only.

## Together with iris3

Branch `claude/iris3-cover`: the monitoring candidate (Iris2, thermal sensors,
flip battery monitor) plus the cover driver at 480 Mbit/s, as one image. Release
name `-dpdiag-iris3-cover2`, so a plain iris3 can still be built beside it. The
cover adds one kernel setting, six device tree nodes, one module and the loading
order in `dp-up`.

Build on cat5, nothing on the phone changes:

```
cd ~/oneli/razr2022_nuc && git fetch -q origin claude/iris3-cover && { [ -d ~/oneli/iris3-cover-src ] || git worktree add --detach ~/oneli/iris3-cover-src origin/claude/iris3-cover; } && git -C ~/oneli/iris3-cover-src checkout -q --detach origin/claude/iris3-cover && ~/oneli/iris3-cover-src/tools/native-shell/optional/monitoring/build-monitoring
```

Trial from RAM, phone running iris2 on cat5 USB, no dock. `boot_a` keeps iris2
and a restart returns to it:

```
~/oneli/iris3-cover-src/tools/native-shell/optional/monitoring/install-monitoring
```

- `compare-image` allows exactly the listed cover changes against iris2 and
  compares references by what they point at. It stops if the cover driver or the
  new `dp-up` is not in the ramdisk, because the monitor would then stay dark.
- `install-monitoring` checks that the cover and the monitor output both exist
  before `--keep` is possible.
- Checked off the phone: the 27 patches apply, the driver compiles with these
  settings, the real device trees of iris2 and this build pass the comparison,
  host tests and installer rehearsal pass. The image itself has not run yet.
- Open on the phone: the cover under KDE, orientation, brightness, blanking.

## After a pass

KDE with two screens. That needs the patch in a normal build, the cover module loaded before `msm` in `dp-up`, and the matching full module set in Debian. Separate decision by Astra.

Later, separate steps: touch (Parade TMA525B at I2C 0x24, interrupt 85, reset 126; the mainline `cyttsp5` driver lists only TT21000, so compatibility is open) and the hinge sensor.

## Alternatives checked

- **Status text without a new driver:** `onelifb` could draw on the cover through the bootloader's picture. It would need a small change (that buffer does not start on a page boundary) and stops when the desktop's display driver loads. Useful for boot messages and charging mode only.

## Sources

Motorola [display device tree 80b207bf](https://github.com/MotorolaMobilityLLC/kernel-display-devicetree/tree/80b207bf35be5da38375e755506f136558ad24b5/display) and [board device tree 90fa7be1](https://github.com/MotorolaMobilityLLC/kernel-devicetree/tree/90fa7be1db5bd47202673d4431408659149a7359/qcom) · Nothing Phone 2 [PHY](https://github.com/denialwm/linux-perpetua/commit/160e948c14bbf786e24262f962433b98697c2f16) and [compression](https://github.com/denialwm/linux-perpetua/commit/cb628a7a71fa6b37abde1d0930215cbd7f065dd7) changes · [Panel names, 15 December](../notes/claude-2026-12-15.md) · [Bootloader state, 16 December](../notes/claude-2026-12-16-h.md).
