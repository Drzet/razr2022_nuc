# Motion sensors and screen rotation · 25 December 2026

**Result: hardware identified, route clear, nothing run on the phone yet.** The accelerometer hangs on the sensor DSP (SLPI), not on a Linux bus. No device tree pins and, as far as the sources show, no kernel change are needed. What is missing is userspace: the DSP must be given Motorola's sensor files.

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
3. **Timing:** the DSP starts in the ramdisk, the daemon only in Debian. On another SM8450 a late daemon worked after about 37 s (search extract). If not here, the daemon has to be running first and the DSP started after it. Do not restart the daemon while the DSP runs.
4. **Direction must be measured.** iio-sensor-proxy calls it "normal" when y is about -9.8. If the DSP already applies the mounting above, upright gives +9.8 and the matrix is `-1, 0, 0; 0, -1, 0; 0, 0, 1` [INFERRED]. On the SM-X800 the mounting entry had no effect, so read raw values first.
5. **KWin in tablet mode only** is the default and ends as soon as a mouse is connected, hence `Always`. The cover must stay off, as `oneli-screens` does: with both on, KWin turns whichever comes first. `oneli-screens` does not handle this setting yet, and `fit-inner` is made for the upright screen.
6. **Fold state is independent of the DSP.** GPIO115 is an ordinary Linux line, so closed or open needs neither hexagonrpcd nor libssc. `sensor-check` finds the levels. To use it: a `gpio-keys` switch in the device tree (one node, in a later kernel) or a small user program reading the line. As `SW_LID`, KWin 6.3.6 keeps a separate screen layout for "closed", so inner off and cover on is possible without a script of ours [read in the source]. The **angle** is only known to the DSP.
7. **The inner touch desktop was frozen by the owner on 25 December.** Nothing here goes in before that is installed.

## Known trap

On the SM-X800 the DSP crashed 13 s after each start (`I2C_ERROR_TRANSFER_TIMEOUT`) because two rails were off. There the stock DSP node lists these rails, ours does not. If it happens here, look at the rails first.

## Next

1. **Owner, now, read only:** `tools/sensors/sensor-check` on the phone. No restart, installs nothing. Tells whether the files and calibration are still in `super` and `persist`, and whether DSP, FastRPC and the Qt plugin are there. Then it watches GPIO115 for 30 s while the owner closes and opens the phone twice.
2. Then: import script, three packages built on cat5, udev rule, one test: upright, left, right, upside down.
3. Astra reviews the tested result.

## Checked

`sensor-check`: table reader, registry reader and fold evaluation against made-up input, GPIO call numbers and sizes against the kernel header. **Not run on the phone.** hexagonrpcd patches: read, not built. Three Actions runs read the stock package, metadata only, no kernel build: [last run](https://github.com/Drzet/razr2022_nuc/actions/runs/51699128119).

## Sources

Motorola [sensor overlay](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-evt1-sensor-overlay.dtsi), [common overlay with key_swap](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-common-overlay.dtsi). [SM-X800 sensor record](https://github.com/aaronsb/sm-x800-linux/blob/6f32485/docs/12-sensors.md), same DSP generation, working. libssc bc64206 (mirror) `libssc-sensor.c`. KWin v6.3.6 `outputconfigurationstore.cpp`, `tabletmodemanager.cpp`. [omnipha #73](https://github.com/omnipha/linux-qualcomm-sm8450/issues/73), search extract only.
