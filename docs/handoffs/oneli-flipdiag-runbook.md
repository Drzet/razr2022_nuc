# Flip-pack diagnostic · 22 December 2026 · RAM image ready for review

**Why.** The 19:27 run shows the flip charger's enable line low, so it is switched **on**. Linux has no driver for it. This image reads the gauge and the charger directly and writes to neither.

**Until it has run: phone unplugged, or watched while it charges.**

- **Image:** `oneli-flipdiag-2d952e87.img`, SHA-256 `2d952e87b4c603c55d6ca9f2ad01cd1b40bc4d93735722b5b512f0690b780fad`, release `7.3.0-rc6-dpdiag-flip1-g6ae444199945-dirty`, in [artifact 17588187902](https://github.com/Drzet/razr2022_nuc/actions/runs/51155106120/artifacts/17588187902), kept 90 days. **Replaces `0685fce3`, which could not read the pin lines. Do not use that one.**
- **Base:** `fc07972`, init blob `c14c1cfd`, 18 default patches, default configuration. Added: one device tree patch (`0001`, bus on, no device below it) and three ramdisk entries. Recorder commit `f4d7ed2f`.
- **Build and checks:** [run 51155106120](https://github.com/Drzet/razr2022_nuc/actions/runs/51155106120), full kernel and modules built on Debian 13 ARM64, like cat5. The built device tree differs from the default only by the bus. The built ramdisk ran against emulated chips. All identities are in `flipdiag-set.json` in the artifact.
- **Not tested:** the image has never started on the phone. The hosted checks use emulated chips and cannot show how the real ones answer.
- **Astra's release is needed before section 2.**
- **Checked again 22 December, 21:10.** The phone now runs `oneli-shell-2ccb7fe8.img` (iris2, installed 20:38), no longer 69a1eefa. The diagnostic image needs no rebuild: it never uses the installed kernel, modules or Debian. Only the way back changed. Nothing else on `main` or the other branches affects it.

## 1. What it does, and what it cannot touch

| Item | How |
|---|---|
| Installed system | Started with `fastboot boot`, nothing is flashed. The installed image (now iris2, 2ccb7fe8) and all module sets stay as they are |
| Debian on `userdata` | **Never mounted.** An empty RAM disk takes its place before the normal script runs, so nothing is read or written there and Debian cannot start |
| Modules | Only the image's own, inside the image. Different release name from the installed one. **Do not run `push-modules`** |
| Bluetooth, GPU, display output, Wi-Fi | not started (`oneli.manual`) |
| Way back | restarts into the installed system by itself after 30 minutes, or on `reboot` |
| Bus traffic | SMBus reads only. The kernel traced 327 reads and 0 writes on the built ramdisk, chip contents unchanged |

It records once a second for a minute, then every 5 s. The first sample comes **before the ADSP starts**, so a change made by the ADSP shows up.

**Registers that lose information when read.** Only charger register 0x09 (faults) is known to. The first sample reads it twice: the first value is the history stored in the chip, the second is what is wrong now. Both are logged, and that history is then gone from the chip. Later reads are once a minute and always logged. A fault the bootloader has already read cannot be recovered. Registers 0x0c and 0x0e are not read, because their side effects are not documented to me.

**Limit of the method.** The phone passes through the bootloader's fastboot mode first. What the chip holds afterwards may differ from a normal start.

## 2. Owner run, about 15 minutes, stay with the phone

**A. Get and check the image on cat5**

```
mkdir -p ~/oneli/flipdiag && cd ~/oneli/flipdiag && gh api repos/Drzet/razr2022_nuc/actions/artifacts/17588187902/zip > image.zip && python3 -m zipfile -e image.zip . && git -C ~/oneli/razr2022_nuc fetch -q origin claude/pack-telemetry && git -C ~/oneli/razr2022_nuc archive f4d7ed2f2767fdfa6956c7244b751e06ed4a3a76 tools/native-shell/optional/pack-telemetry | tar -x && echo "2d952e87b4c603c55d6ca9f2ad01cd1b40bc4d93735722b5b512f0690b780fad  oneli-flipdiag-2d952e87.img" | sha256sum -c
```

Continue only if it prints `OK`.

**B. Start it.** Unplug everything first: with power attached, a shutdown restarts the phone into charging mode. Shut down, then hold Volume Down while switching on, until fastboot appears. Connect it to cat5.

```
cd ~/oneli/flipdiag && echo "2d952e87b4c603c55d6ca9f2ad01cd1b40bc4d93735722b5b512f0690b780fad  oneli-flipdiag-2d952e87.img" | sha256sum -c && sudo fastboot boot oneli-flipdiag-2d952e87.img
```

The inner screen shows a line like `ok FLIP 4.312 V +410 mA 31.0 C` every 10 s.

**C. Stop rule.** If the screen shows `*** UNPLUG NOW ***`, or either half of the phone feels hot, **pull the cable**. No sensor watches the upper half today, so touch it now and then. Pulling the cable removes the charger's supply whatever the software does. The recording continues on battery. It triggers at 4.48 V, 1214 mA, 45 °C, 10 °C, or an unreadable gauge.

**D. Record.** Leave the cable in for 5 minutes. Unplug for 2 minutes. Plug in again and fetch the log:

```
sudo ip addr replace 172.16.42.2/24 dev usb0; sudo ip link set usb0 up; cd ~/oneli/flipdiag && ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null root@172.16.42.1 'cat /run/flipdiag.log' > flip-$(date +%H%M).log; python3 tools/native-shell/optional/pack-telemetry/ramboot/flip-report "$(ls -t flip-*.log | head -1)"
```

Send the whole output. The raw log stays in `~/oneli/flipdiag`.

**E. Go back.**

```
sudo ip addr replace 172.16.42.2/24 dev usb0; sudo ip link set usb0 up; ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null root@172.16.42.1 reboot
```

Check that Debian starts and `uname -r` shows `7.3.0-rc6-dpdiag-iris2-g6ae444199945-dirty`. If anything hangs, hold the power button until the phone switches off, then start it normally.

**Stop without a second try** if no text appears within a minute, or the log says the bus was not found. That is a result too: send what you have.

## 3. What the result decides

**First run, 22 December, about 21:13 to 21:21 [HARDWARE, owner's report].** 138 samples over 461 s, no read errors, no warnings.

| Item | Result |
|---|---|
| Flip charger | enable line low (on), but the **chip's own charge bit is off**. State not charging, 0 mA throughout |
| Its settings | 300 mA, 4496 - 16 = **4480 mV**, input 500 mA, watchdog off. Not the chip defaults |
| Flip pack | 4.286 to 4.287 V, 99 %, 418 of 426 mAh, 36.6 to 39.6 C |
| Faults | none, neither old nor present |
| ADSP | changed no setting |

- Not charging unattended **in this state**. The earlier worry (2040 mA from chip defaults) does not apply now.
- 4480 mV is Motorola's maximum, and Motorola's driver switches the charge bit off at shutdown (`sgm4154x_charger_shutdown`). So these are most likely Android's last settings, kept by the chip [INFERRED].
- **Remaining risk:** if the chip ever loses power completely, for example with a flat flip pack, it returns to its defaults: charging on, 2040 mA. With the enable line low nothing would stop that [INFERRED].
- **The flip pack is idle under Linux [HARDWARE].** 0 mA in all three cable phases (in 1-249 s, out 254-395 s, in 400-461 s), voltage steady within 1 mV. It neither charges nor supplies the phone. The main pack carries everything. This fits both pack switches being inputs, reading low; how the switches work is [INFERRED].
- So the flip pack only loses charge slowly. The power-loss risk above follows a flat **flip** pack, not a flat main pack.

| Main pack (ADSP) | Current | Voltage |
|---|---|---|
| on cat5, before unplugging | -249 to -266 mA | 4.276 to 4.256 V |
| unplugged (304-365 s) | -334 to -341 mA | 4.236 to 4.230 V |
| on cat5 again (425-456 s) | -282 to -279 mA | 4.237 to 4.236 V |

- **On cat5 the main pack drains although the status says "Charging".** USB spares it only about 55 to 90 mA. The cause is not known; a low USB input limit is possible [INFERRED]. At 19:27, under the installed system, it charged at +553 mA. The sign of the current is the reliable indicator, not the status.


| Report shows | Meaning | Proposed next step |
|---|---|---|
| Current above 0, limits 2040 mA / 4208 mV | charging on chip defaults | charge only attended. Write a small driver proposal that **only** switches this charger off, for separate approval |
| Current above 1214 mA, or 45 °C and warmer | outside Motorola's limits | keep unplugged except for short, watched charging, until fixed |
| State `done` or `none`, current about 0 | the chip has stopped by itself | less urgent. Its 4.21 V limit is below Motorola's 4.40 V |
| `safety timer expired` in the history | the chip charged until its own time limit | explain with the log before the next long charge |
| `WATCHDOG EXPIRED` in the history | some software set the chip up earlier and then went silent | compare with Android's last use |
| A setting changes when the ADSP starts | the ADSP does manage it | stop, no Linux driver before that is understood |

## 4. Who manages this charger?

**Nothing that I can find. [INFERRED]** The [scan](https://github.com/Drzet/razr2022_nuc/actions/runs/51150300336) searched the stock package's bootloader set (XBL, ABL, UEFI unpacked, TrustZone, AOP, hypervisor, configuration) and the ADSP.

| Where | Finds |
|---|---|
| All bootloader images | No mention of SGM41516D, the flip pack or its switches. UEFI has Qualcomm's own charging code for the PMIC |
| ADSP | A complete **BQ27426 gauge driver** and the profile `NM50_ATL_2788MAH`. No SGM41516D, no flip, no switches |
| Motorola's Linux drivers | The only software found that names this charger |

- A missing name does not prove a missing function. A plain register table would not show up.
- The enable line's state was read when Linux loaded its pin driver, **before** Linux starts the ADSP. So the ADSP of this start did not set it. The bootloader or the PMIC's power-on state remains.
- A likely design reason: with the line low, an empty flip pack can charge without any software. Stock Android switches it off first and then takes over. Our Linux never takes over.

The image settles the ADSP question directly. It cannot separate the bootloader from the PMIC's power-on state.

## 5. Battery model and capacity

**There is no contradiction. Two different numbers describe the same main pack.**

| Number | What it is |
|---|---|
| 2788 mAh | typical capacity in the **name of the gauge profile** built into the ADSP. NM50 is the main battery, NM40 the flip battery ([parts list](https://2repair.parts/product/motorola-xt2251-razr-2022-nm40-sub-internal-battery-29949)) |
| 2660 mAh | design value reported by stock for the main pack, probably the rated minimum [INFERRED] |
| 712 mAh | flip pack. 2788 + 712 = **3500 mAh, the advertised capacity** |
| 1776 mAh | what the gauge had learned for the main pack in October |

- The model name is the profile the ADSP selected. It does not identify the fitted battery.
- **Correction to my earlier handoff:** the main pack is gauged by a **second BQ27426 run by the ADSP**, not by the PMIC's own gauge. It must be on another bus, because both have address 0x55. Our image does not reach it.
- Learned values are low: 67 % of design for the main pack, 58 % for the flip pack (414 of 712 mAh), at 5 recorded cycles. That is either ageing or gauges that never finished learning. The log shows both packs' current values. **Do not start a calibration cycle for this:** it needs a full, unsupervised-length charge.
- 96 % at 4.316 V and +553 mA fits a main pack still charging. Stock's limit is 4.40 V.
