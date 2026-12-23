# Pack telemetry (P) · 22 December 2026 · L9C/BOB decided, flip pack found unmanaged

1. **Fingerprint step 3 may go ahead with BOB at 3.320 V.** No voltage change and no measurement needed first. Conditions in section 1.
2. **Nothing in Linux manages the flip battery.** No driver reads it, limits its charging or controls its switches. Whether it is charging right now is unknown. One command on the current image narrows this down (section 4). Until then keep the existing rule: **do not leave the phone charging unattended.**
3. **The battery percentage covers the main pack only.** The flip pack holds about 19 % of the total charge.

> **Update, 22 December, after the 19:27 run.** Run 1 answered open question 1: the flip charger's enable line is **low, so it is on**. Both pack switches are inputs. Main pack 96 %, 4.316 V, +553 mA, 33 °C. **Run 2 below is replaced by the RAM image in the [flip-pack runbook](oneli-flipdiag-runbook.md)**, which also covers who manages the charger and the battery model.

- Branch `claude/pack-telemetry` from `dbb9b9d`. Default build, shared scripts and the PID 1 correction are untouched. No handset was used.
- Paths: `tools/native-shell/optional/pack-telemetry/`, one workflow, this file.
- Tested: `cc0fb2f1`, [run 51147261142](https://github.com/Drzet/razr2022_nuc/actions/runs/51147261142), both jobs passed on kernel 6ae44419 with the 18 default patches. Stock arm64 `defconfig`, changed objects and DTB only. DTB SHA-256 `09077654…` alone, `0014c9ec…` with fingerprint `abef9540` and camera `4edca339`.
- **Stop condition.** Offline work ends here. Next is the owner's read-only run in section 4.

## 1. Decision: L9C and BOB for fingerprint step 3

**Go, option A.** The worst realistic result is a sensor supply somewhat below 3.3 V. That can give a noisy or failed reading. It cannot give overvoltage.

| Fact | Value | Source |
|---|---|---|
| L9C is fed from BOB | confirmed on the reference schematic | [October schematic record](../oneli_schematic_evidence_2026-10-15.md), closes the open question in the fingerprint handoff |
| Set values | BOB 3.320 V, L9C 3.304 V: **16 mV** apart | our DT, register steps |
| Dropout of this regulator type | up to **300 mV at rated current** | Qualcomm data sheets of sister PMICs: [PMM6155AU](https://static6.arrow.com/aropdfconversion/69661bc317ebd260784e471f94624bb9502390/pmm6155au0fbga200tr02101.pdf), [PMM8650AU](https://docs.qualcomm.com/doc/80-82720-1/80-82720-1_REV_AC_PMM8620AU_PMM8650AU_Data_Sheet__for_IOT_.pdf). Read as search extracts, not in full. **Not PM8350C** |
| Less headroom, less current | proportional | Qualcomm's own example in the PMM6155AU sheet |

What that means for L9C **[INFERRED, sister-part limits, exact BOB]**:

| Sensor current | If L9C is a 600 mA type | If it is a 150 mA type |
|---|---|---|
| Full 3.304 V kept up to | 32 mA | 8 mA |
| At 50 mA | 3.295 V | 3.220 V |
| At 100 mA | 3.270 V | 3.120 V |

The 600 mA column is more likely, because Motorola's inherited SD-card entry asks this rail for 800 mA. The sensor's current is not published. BOB's own tolerance is not included and may exceed 16 mV, so **treat L9C as following BOB**: ripple on BOB reaches the sensor.

**Conditions for step 3**

- Only `--sensor-info` from the pinned runbook ([PR 26](https://github.com/Drzet/razr2022_nuc/pull/26)). No finger capture, no enrolment.
- No camera in use, and no combined camera + fingerprint build.
- Idle desktop, no large file copy. UFS shares BOB.
- Stop after one failure. Keep the log. **Do not raise the voltage in response:** a failed init has several more likely causes.

**Before step 4 (enrolment)** L9C and BOB should be measured during a real capture. If the owner cannot measure them, judge by capture quality. If BOB is ever changed later, **repeat the wrong-finger test**, because its result only holds for the supply it was made with.

Option B (3.416 V) stays unused. It needs its own change and cold-start test, because UFS, USB/DP and radio share BOB.

### Shared camera loads

| Camera | Load on BOB | Effect |
|---|---|---|
| Ultrawide | 258 mA | own 2.8 V rails keep 520 mV: fine |
| Inner | 53 mA | fine |
| Main | about 470 mA | fine for its rails. Re-check when a driver exists |

Figures from the [camera handoff](https://github.com/Drzet/razr2022_nuc/blob/4edca339c4071a5ca3076a5643dc0c681dc459d4/docs/handoffs/oneli-camera.md). I agree with its rule: **no camera and fingerprint session together.** The current limit of BOB was not found, so this is not a total power budget. UFS alone may request 1.1 A on the same rail.

## 2. The two packs

| | Main pack | Flip pack |
|---|---|---|
| Design / learned charge (stock, 11 Oct) | 2660 / 1776 mAh | 712 / 414 mAh |
| Gauge and charger | own BQ27426 gauge and the PM8350B charger, both run by the ADSP *(corrected: I first wrote that PM8350B is also the gauge)* | BQ27426 (0x55) and SGM41516D (0x6b) on I2C `988000` |
| Charge limits on stock | Motorola's driver sends them to the ADSP | Motorola's driver, 1214 mA and 4.48 V at most, less when cold or hot |
| Native Linux today | `qcom_battmgr` reads it. **Motorola's limits are not sent**, the ADSP uses its own | **no driver, bus disabled** |

**Why the reading is main-only.** On 16 December Linux projected about 1.79 Ah when full. Stock lists 1.776 Ah for the main pack and 2.19 Ah for both. Motorola adds the packs together in its own Linux driver, not in the ADSP. The collector checks this on the phone through the design value.

**The flip pack's controls**

| Line | Motorola's use | Native Linux |
|---|---|---|
| PM8350C GPIO2, active low | flip charger on/off. Stock starts with **off** | not claimed |
| PM8350B GPIO1 and GPIO3 | connect the packs, small and large switch. Stock starts with **both off**, then decides from the voltage difference | not claimed |

**Why this matters.** After a power-on reset the charger chip defaults to **2040 mA and 4.21 V** (driver constants). That is 1.7 times Motorola's maximum for this small pack. If the enable line is low, it may charge at that setting with nobody watching. If the line is high, the pack only drains and may go flat. Neither is proven. What the bootloader leaves behind is unknown.

I propose **no charging driver now**. Mainline's SGM41542 driver writes settings at probe and has none of Motorola's pack logic.

## 2a. Flip battery in the main system (owner's request, 23 December)

The owner wants gauge, current and temperature of the flip battery in the normal system: it sits next to a chip that reaches 80 to 90 °C.

**For the next planned integrated build, after Astra's review. No separate build:**

1. `patches/0001`: only switches the bus on. Its device-tree change ran on the phone on 22 December, 138 of 138 readings.
2. `CONFIG_I2C_CHARDEV=y`.
3. `oneli-flip-watch`: logs flip temperature, current, voltage and charger state every 10 s beside main battery, hottest CPU and GPU sensor and Linux's own throttling. Warns at 45 °C, where Motorola starts to reduce this pack's charging current. It reads only and never acts.

**Open question: is something holding this pack below 40 °C?** The owner suspects it, because the 22 December run began at 39.6 °C after GPU tests.

- That was the first sample after a shutdown and a RAM boot. The pack was already cooling (39.6 to 36.6 °C in 461 s), so it was probably warmer during the GPU tests [INFERRED].
- No component is known that could do it. Linux had no access to this gauge, no sign of the pack was found in the ADSP or bootloader, and Linux acts on chip temperature only, at about 95 °C. A missing find is not proof.
- Stock Android does start slowing down at 40 °C, by estimated **surface** temperature (package T). That runs in Android, not here.
- **Test:** run the logger during ordinary use with load. Above 40 °C disproves a 40 °C limit. A plateau below 40 °C while the chip stays hot would support one. Stop at 45 °C.

**Why not the kernel's own BQ27426 driver?** It works without writes when no battery data is given [SOURCE], but it registers a second system battery. Desktop power management may then add the unused, full flip pack to the charge level and react too late when the main pack runs empty [INFERRED].

## 3. What is delivered

| Item | Purpose | Check |
|---|---|---|
| `oneli-packs` | Reports main, flip, combined, USB input, control lines and rail requests, each with its source. Missing values are errors, never zero | 14 host tests. Against emulated chips the kernel traced **42 reads, 0 writes**, registers unchanged |
| `patches/0001` | Optional. Switches on the flip pack's I2C bus with **no device below it**, so no driver binds and KDE sees no second battery | DTB builds alone and with the fingerprint and camera patches |
| `patches/0002` | Optional. Below 0 °C the main temperature reads as about 43 million °C. This is the existing [Drzet/linux PR 4](https://github.com/Drzet/linux/pull/4), squashed | 3 of 3 KUnit tests run |
| `options.sh` | Selects both | Applied to the 18 default patches |

- **Works on the current image without a build:** main pack, USB, control lines, rail requests. Flip values need 0001.
- **It never opens `/sys/kernel/debug/gpio`.** That file also reads the SoC pin controller, where touching secured pins reset this phone in December (note 16-e). It reads the two PMICs' own files instead.
- Control lines show the state found when the pin driver loaded. A later change by firmware would not show.
- Reading charger register 0x09 clears old latched faults. The first report has them.
- `--watch` needs at least 10 s, because every main value is a request to the ADSP. It flags values that stop changing for 5 minutes.

**Not reachable:** pack-to-pack current, individual switch current, Motorola's private ADSP messages (main limits and profile). Reading those would need new ADSP traffic and adds little. Wireless hardware is still unconfirmed.

## 4. Owner run, read-only

**Run 1 · current image, phone on cat5 USB.** Nothing is installed. The connection closes by itself. Do not move the cable while it runs.

```
sudo ip link set usb0 up; sudo ip addr replace 172.16.42.2/24 dev usb0; cd ~/oneli/razr2022_nuc && git fetch -q origin && git show origin/claude/pack-telemetry:tools/native-shell/optional/pack-telemetry/oneli-packs | ssh root@172.16.42.1 python3 -
```

Send the whole output.

| `flip_charge_enable` | Meaning | Next |
|---|---|---|
| `out high`, not asserted | flip charger held off | pack is not charged under Linux. Check its level on stock from time to time |
| `out low`, asserted | **flip charger enabled without supervision** | unplug, keep charging attended, tell Astra |
| `off` or input | board resistors decide, still unknown | run 2 |

**Run 2 · replaced by the [RAM image](oneli-flipdiag-runbook.md), kept for reference.** It gives the flip pack's voltage, charge, temperature and the charger's real limits.

```
cd ~/oneli/razr2022_nuc && git fetch -q origin && git worktree add --detach ~/oneli/packs-build origin/claude/pack-telemetry && cd ~/oneli/packs-build && ( . tools/native-shell/optional/pack-telemetry/options.sh && bash tools/native-shell/build-combined.sh )
```

Pin the exact commit in the runbook first. Keep image 69a1eefa and its modules as the way back. The full lab build has not been run. After boot, use the command of run 1 again.

**Rollback:** flash 69a1eefa and push its own modules. The collector leaves nothing on the phone.

## 5. For the other packages

**T (thermal)**

| Reading | Source | Unit | Note |
|---|---|---|---|
| Main pack | `qcom-battmgr-bat/temp` | 0.1 °C | wrong below 0 °C without 0002 |
| Flip pack | BQ27426 0x02 | 0.1 K | external thermistor on stock. Only with 0001. **No sensor watches this pack today** |
| Flip gauge chip | BQ27426 0x1e | 0.1 K | chip, not pack |
| Charger area | PM8350 THM2, THM3 | ADC | T's own mapping, not a pack reading |

Motorola's flip pack range is 0–60 °C with reduced current below 15 °C and above 45 °C. A main reading of 31 °C says nothing about the flip pack.

**A (ADSP).** Main pack, USB input and charging mode all depend on `charger_pd`. If the ADSP stops, reads fail and `oneli-packs` says so. For audio trials `--watch 10` gives a before/after record. I changed nothing in remoteproc or PDR.

**R (release).** The alpha notes should say that the percentage excludes the flip pack and that Motorola's 80 % limit is not active.

## 6. Open

1. *Answered:* the flip charger is enabled. Open now: is it charging, and with which settings? See the runbook.
2. PM8350C's own dropout figure, L9C's rating and BOB's tolerance and limit.
3. Which charge limits the ADSP uses for the main pack without Motorola's messages.
4. Whether the flip gauge keeps its setup under Linux. The collector reports a lost setup.

**Limits.** Motorola driver behaviour comes from the closest published branch, [`android-12-release-ssl`](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/tree/acdc8968ca056d043b66453321d1557787923d0b/drivers/power) (`sgm4154x_charger_lite`, `mmi_charger`, `bq27426_fg_mmi`), and [device tree](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-common-overlay.dtsi). It is not proven to be the exact code on the phone. The main-pack message format is from the [android-14 branch](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/df9767e77a5450c421538e323dccb1d5213aa50a/drivers/power/mmi_charger/qti_glink_charger/qti_glink_charger.c).
