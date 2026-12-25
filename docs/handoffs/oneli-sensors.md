# Motion sensors and screen rotation · 25 December 2026

**Result: the accelerometer delivers values on the phone (25 December, 12:29), trial from memory. Automatic rotation is INSTALLED since 25 December, about 12:43, and works (owner).** The accelerometer hangs on the sensor DSP (SLPI), not on a Linux bus. No device tree pins and, as far as the sources show, no kernel change are needed. What is missing is userspace: the DSP must be given Motorola's sensor files.

## Hardware

From the pinned stock package ([facts](../evidence/oneli-sensors-stock-facts-2026-12-25.json)). Bus and interrupt numbers are the **DSP's own**. Do not put them in our device tree.

| | Bus | Address | Interrupt | Mounting x, y, z | Half |
|---|---|---|---|---|---|
| **Accelerometer and gyro 1**, TDK `icm4x6xa` | I3C 1 | I2C 0x68, I3C 11 | 12 | -x, +y, -z | **display (body 0), the default** |
| Accelerometer and gyro 2, TDK `icm4x6xx` | I3C 1 | I2C 0x69, I3C 10 | 15 | +y, +x, -z | other half (body 1) |
| Hall switch "Flip" | | | 23 and 13 | | body 0 |
| Compass, MEMSIC `mmc56x3x` | I2C 2 | 0x30 | polled | -x, -y, +z | body 0 |
| Light and proximity, AMS `tmd2712` | I2C 2 | 0x39 | 14 | | body 1 |
| Light and proximity, AMS `tcs3720` | I2C 4 | 0x39 | 60 | | body 0 |
| **Fold state** | | | **GPIO115** | | |

- **GPIO115** is named twice, independently: `hinge_state_gpio = 115` in the DSP's hinge file, and Motorola's `key_swap` device tree node, which swaps the volume keys by this line. Which level means closed is not known. The DSP works out the hinge angle from both motion chips.
- All six chips take `/pmic/client/sensor_vddio`, the light sensors also `sensor_vdd`. The DSP asks for them itself [INFERRED]: Motorola's DSP node lists only `cx` and `mx`.
- Exact TDK part numbers are not in the files. Whether the chips on this handset match is shown by the first run.

**What the October documents have:** the database lists `cape-oneli-evt1-sensor-overlay.dtsi` (M21) as "Phone sensors, not NUC-critical". It holds only the two Semtech SX937x body sensors (0x2c on SE14 with GPIO66, and on SE18 with GPIO118). The ADB capture and the schematic report do not mention motion sensors.

## What we already have

- `sm8450.dtsi` in 6ae44419: DSP node with its FastRPC channel `sdsp`, three memory contexts. Patch 0013 switches it on, `oneli-up` starts it, it reports `running`.
- `QCOM_FASTRPC`, `QRTR`, `QRTR_SMD` are built as modules. FastRPC loaded all DSPs on 21 December.

## Route

DSP → `hexagonrpcd` (hands it the files) → `libssc` → `iio-sensor-proxy` → Qt sensors → KWin.

| Part | State | To do |
|---|---|---|
| Sensor files | on the phone, in `super` (vendor_a) and `persist` | copy, read only, to `/usr/share/qcom/...`. Never publish. persist also has this phone's factory calibration |
| `hexagonrpcd` | upstream cannot write the registry and lacks one interface. On another SM8450 the DSP never came up without that | upstream 598b591 plus the seven patches in [sm-x800-linux](https://github.com/aaronsb/sm-x800-linux/tree/6f32485/pmaports-overlay/temp/hexagonrpcd) |
| `libssc` | not in Debian 13 | rebuild Debian's 0.4.4-2 |
| `iio-sensor-proxy` | Debian 13 has 3.7-3, built without this support | rebuild 3.9-1 with the [claim fix](https://github.com/blu-sharky/piano-sensors/tree/65a9220/patches/iio-sensor-proxy), otherwise rotation can stay dead after a start |
| udev | the stock rule offers only light and compass | add `ssc-accel` and the mount matrix for `fastrpc-sdsp` |
| KWin 6.3.6 | rotates the first enabled built-in screen | set `autoRotation` to `Always` |

All builds on cat5.

## Specific to this phone

1. **Two accelerometers are not a problem.** `libssc` asks only for the default one. Motorola's `waipio_default_sensors.json` sets the default to body 0, the display half.
2. **Files the DSP asks for and Linux does not have:** `hw_platform`, `platform_subtype` and others under `/sys/devices/soc0`, and `/proc/device-tree/chosen/mmi,panel_name`. Serve them from a folder and redirect the panel line in `sns_reg_config`. `hw_platform` must be one the files list: MTP, Surf or RCM. MTP [INFERRED from the PVT overlay's `cape-mtp`].
3. **Timing:** the DSP starts in the ramdisk, the daemon only in Debian. On another SM8450 a late daemon worked after about 37 s (search extract). If not here, the daemon has to be running first and the DSP started after it. Do not restart the daemon while the DSP runs. The borrowed daemon patch answers `ro.revision` with that tablet's "4", `build-trial` changes it to `pvt` as captured on 11 October.
4. **Direction must be measured.** iio-sensor-proxy calls it "normal" when y is about -9.8. If the DSP already applies the mounting above, upright gives +9.8 and the matrix is `-1, 0, 0; 0, -1, 0; 0, 0, 1` [INFERRED]. On the SM-X800 the mounting entry had no effect, so read raw values first.
5. **KWin in tablet mode only** is the default and ends as soon as a mouse is connected, hence `Always`. The cover must stay off, as `oneli-screens` does: with both on, KWin turns whichever comes first. `oneli-screens` does not handle this setting yet, and `fit-inner` is made for the upright screen.
6. **Fold state is independent of the DSP.** GPIO115 is an ordinary Linux line, so closed or open needs neither hexagonrpcd nor libssc. `sensor-check` finds the levels. To use it: a `gpio-keys` switch in the device tree (one node, in a later kernel) or a small user program reading the line. As `SW_LID`, KWin 6.3.6 keeps a separate screen layout for "closed", so inner off and cover on is possible without a script of ours [read in the source]. The **angle** is only known to the DSP.
7. **The inner touch desktop was frozen by the owner on 25 December.** Nothing here goes in before that is installed.

## Known trap

On the SM-X800 the DSP crashed 13 s after each start (`I2C_ERROR_TRANSFER_TIMEOUT`) because two rails were off. There the stock DSP node lists these rails, ours does not. If it happens here, look at the rails first.

## Read-only check, 25 December 01:36, kernel in1

| | |
|---|---|
| Sensor DSP, `/dev/fastrpc-sdsp`, sensor service 400 | there |
| Android's registry on persist | 335 files, both motion chips with the mounting of the table above and factory calibration |
| Qt plugin that KWin needs | there |
| vendor_a in super | there, in four pieces. The first version of the check could not read that |
| Panel name in the device tree | not there, as expected: the trial supplies it |
| **GPIO115** | refused, "Invalid argument" |

**Why GPIO115 is refused: the camera part holds it.** `cci1` is on for the ultrawide, which uses its second bus (GPIO208/209). `sm8450.dtsi` also gives the controller the pins of its first bus, `cci2_default` = GPIO114 **and 115**, and nothing on oneli uses that bus. The kernel then refuses the pin to anyone else [read in the source, the log line "already requested by ac16000.cci" would prove it]. Harmless for the cameras, but it also puts a pull-up on the fold line. In a later kernel, not in the frozen image:

```
&cci1 {
	pinctrl-0 = <&cci3_default>;
	pinctrl-1 = <&cci3_sleep>;
};
```

**The phone does not return to iris3-cover3** (owner, 25 December), so the fold test waits for the first kernel with these two lines. Switching `cci1` off at runtime would free the pin, but takes the ultrawide away under the running camera system. Not worth it.

## First run on the phone, 25 December 12:20, in1: stopped before the DSP

Files copied (60 settings, 335 registry files), then `hexagonrpcd` ended at once: `libhexagonrpc.so.0.5: cannot open shared object file`. `build-trial` did not pack that library. **The DSP was never contacted, nothing is known about the sensors yet.** Fixed on `claude/sensors-trial-fix`: library packed, both programs checked with `ldd` on cat5 and again on the phone before anything is copied, `try-sensors run` clears this failed run without a restart. GPIO115 refused as expected.

## Second run, 25 December 12:22: the DSP answered, then crashed once

`hexagonrpcd` attached, the DSP asked for one property (`ro.vendor.hw.revision`, answered `pvt`) and stopped: `sns_es_publish.c:479:NULL != event`. It came back by itself in half a second, the desktop kept running. This message is not in the sources we know.

Different from the SM-X800, where it works: our DSP had been up for hours without files, and `ssccli` asked for values from the first second. **Cause not known.** Rails are the other lead: there two missing ones crashed the DSP, with another message (`I2C_ERROR_TRANSFER_TIMEOUT`). On oneli L2C, L11C and L12C were on during the run.

## Third run, 12:29: works

File service waiting, DSP restarted, no question before it had read its files. No restart of the phone.

| | x | y | z |
|---|---|---|---|
| upright, front camera at the top | 0.25 | 9.19 | 3.35 |
| flat, screen up | 0.11 | 0.08 | 9.81 |

Matrix for iio-sensor-proxy `-1, 0, 0; 0, -1, 0; 0, 0, 1`, as inferred. 627 files opened, 221 registry files written (in the copy), one start, no crash, DSP running afterwards. No extra rails and no kernel change were needed for the accelerometer. The run changed two things at once (order, and no early question), so which of them caused the crash of 12:22 is not known. Compass, light and proximity were not read.

## Automatic rotation, `tools/sensors/rotation-install`

| Part on the phone | What it does |
|---|---|
| `oneli-sensors.service` | at every start: DSP off, file service, DSP on. Marks "ready" after 8 s without file requests. Gives up after the third crash |
| `oneli-orientation.service` | the D-Bus name `net.hadess.SensorProxy` for Qt and KWin, accelerometer only. Runs `ssccli` only while claimed, KWin claims while the screen is on |
| `kde-always` | once, before the login window: `autoRotation` = `Always` for DSI-1 |
| `/var/lib/oneli-sensors/tree` | copy of Motorola's files and this phone's calibration, root only. persist and super are only read. Never publish |

**Why not iio-sensor-proxy 3.9:** Qt 6.8.2 registers its rotation backend only if the name is on the bus when the sensors are first asked for, that is when KWin starts [read in the source]. iio-sensor-proxy ends when no sensor answers, and the DSP needs about 20 s after a start. Our service has the name before the login window and says "undefined" until the DSP is ready.

`go`: builds what is missing, installs, reads one direction as proof (otherwise takes everything out again), one restart, check. `back`: everything away. No kernel, no partition written.

**Checked here:** the service with Ubuntu's real Qt 6.4 sensor plugin (not Debian's 6.8) on a private bus, client started before the sensor was ready; directions with the values of 12:29; supervisor with a stand-in DSP, good and crashing; installer's phone part with stand-ins, good, twice, silent sensor, remove. **On the phone, 25 December, about 12:43, from `5536d7d7`:** installer ended with RESULT: installed, after its one restart and its check. Owner: the picture turns at once and the right way up. Not seen yet: longer use, with a monitor, after many screen timeouts.

## Corrections after Astra's reviews (`8645d52`, `6ea4753b`), offline, not on the phone

The phone keeps `5536d7d7`. No deployment and no removal is released.

**Start of the DSP, `oneli-sensors`**
- Ready only if the DSP runs, has opened files and has then been silent for 8 s.
- The limit of 60 s counts from the launch, whether or not the log falls silent. Endless failed opens no longer prevent it.
- Ending the file service takes at most 6 s: asked, then forced. If even that fails, the supervisor ends with an error.
- Description corrected: the start of the DSP is requested in a thread, beside the launch of the file service. Three launches of the file service are not three starts of the DSP: here it is started once, after a crash the kernel does it.

**The crash of 12:22 is unexplained.** Nothing here claims a cause. The runs since then differ in more than one point.

**Removal, `rotation-install back`**
- Any failed service step stops it with an error. Records and staging stay, it can be repeated. They go only after everything else is checked.
- KDE: reported as PENDING until the next start, when it is put back before the login window. A damaged file or note is an error: nothing is thrown away, next try at the next start.
- For `5536d7d7`, which noted nothing: KDE's old values come from copies older than the installation, first the files `desktop-install` saved on cat5 (`iris3-cover3-camera3-in1-frozen-*.tar.gz`), then the copy of `oneli-screens`. The age is checked on the phone. Without such a copy it says UNKNOWN and changes nothing, no default is presented as the old value. **Whether these copies are there and old enough has not been looked at.**
- D-Bus: a file is replaced or deleted only if it is ours to the last byte. One changed later stays, and an older one goes to `/var/lib/oneli-rotation-kept`. For `5536d7d7` it says UNKNOWN whether there was one before.
- "Always" chosen later by hand cannot be told from ours.

**cover3:** `desktop-install back` does not remove the rotation. Run `rotation-install back` separately, before or after it. Under cover3 only the inner screen's settings kept by `oneli-screens` are touched, not the cover's.

**`claude/rotation-button` (`c20fe4e7`) is merged into this branch**, so there is one base: the lock in `oneli-orientation`, the draft widget, and its removal. `go` does not install the widget yet.

Checked with stand-ins: endless failed opens, a file service that ignores the end, stopping the service meanwhile; each systemctl step failing and then repeated; damaged KDE file and damaged note; old copies, too new copies, none; edited and foreign D-Bus file; later choice; removal under cover3; silent sensor.

## Rotation lock and taskbar button, 25 December: INSTALLED and working (owner)

**Result:** `368a00ea` installed by the owner at 14:08, active since the ordinary start at 14:15. `rotation-button check`: all works. Owner: locked, the picture stays when the phone is turned, unlocked it turns again. The icon showed the lock while the service was locked (screenshot).

Base `455a53eb`, released conditionally in item 5 of NEXT_TASKS at `00812ce7`. Built and tested on the phone itself before the update, on private buses and invisible desktops.

**Service.** `Lock(true)` is refused while no direction is known, nothing is saved then. A lock file with anything but one of the four directions counts as not locked and is deleted. Only root and the user in `/var/lib/oneli-sensors/lock-user` may lock, everybody may ask, D-Bus policy unchanged. The state changes only when it is saved, and is announced.

**Button.** Shows what the service says: at once after a tap and when the service goes or returns, otherwise within 3 s (Plasma 6.3 has no D-Bus signals for widgets). Pale without the service. A refused tap says why.

**`tools/sensors/rotation-button`**, on the phone as the desktop user, one sudo:

| | |
|---|---|
| `update` | builds, runs `test-lock`, keeps the old program, unit, lock state and panel file, puts the new ones in place, adds the button to the tray. Any failure puts everything back |
| `check` | read-only |
| `undo` | old files to the last byte, tray without the button, other tray changes stay |

It refuses a unit that is not the one of `5536d7d7`, and files changed since. It never touches `oneli-sensors`, the sensor files, `kde-always` or KDE's rotation setting. The kept files are in `/var/lib/oneli-rotation-button`, the panel files in `~/.local/state/oneli-rotation-button`.

**Works from the next ordinary start on, on purpose.** Tried with Debian's Qt 6.8.2 sensor plugin: when the service restarts, a client that had claimed the sensor becomes inactive and does not claim again by itself. So the updater never restarts it. Until the next start the old program goes on turning the picture and the button is pale.

| Checked | |
|---|---|
| `rotation/test-lock` | 36 cases: kept claim, lock, release, service restart, unlock, failed save both ways, damaged files, caller not allowed |
| `rotation/test-button` | 14 cases in Plasma 6.3: service absent, gone, back locked, changed by somebody else, refused |
| `rotation/test-update` | stand-in system folders, real Plasma: good, twice, failed test, failed reload, failed restore and repair, Plasma not starting, changed files, undo while locked |

**Not checked:** the caller test used another allowed user, not a second account. Use with a monitor. `rotation-install back` after this update: it removes the button's files, `rotation-button undo` then takes it out of the tray. One tray icon takes 56 points of the taskbar. Upright there is room for it, also with the screen keyboard's icon, since the owner unpinned Settings and Discover.

**Way back:** `rotation-button undo`, complete at the next start.

## Next

1. Astra reviews the installed result. Installed by the owner before her review.
2. Watch in normal use: `rotation-install check` shows crashes of the sensor DSP.
3. Next kernel: `cci1` pins (above) for the fold line.

## Checked

`sensor-check`: table reader, registry reader and fold evaluation against made-up input, GPIO call numbers and sizes against the kernel header. `sensor-trial`: run through with stand-ins, four-piece table, the matrix formula gives the SM-X800's measured matrix from its readings. **Not checked:** `build-trial` (no build here), `sensor-trial` on the phone. Three Actions runs read the stock package, metadata only, no kernel build: [last run](https://github.com/Drzet/razr2022_nuc/actions/runs/51699128119).

## Sources

Motorola [sensor overlay](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-evt1-sensor-overlay.dtsi), [common overlay with key_swap](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-common-overlay.dtsi). [SM-X800 sensor record](https://github.com/aaronsb/sm-x800-linux/blob/6f32485/docs/12-sensors.md), same DSP generation, working. libssc bc64206 (mirror) `libssc-sensor.c`. KWin v6.3.6 `outputconfigurationstore.cpp`, `tabletmodemanager.cpp`. [omnipha #73](https://github.com/omnipha/linux-qualcomm-sm8450/issues/73), search extract only.
