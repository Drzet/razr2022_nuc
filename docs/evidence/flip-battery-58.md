# Oneli flip battery · [issue 58](https://github.com/Drzet/razr2022_nuc/issues/58)

27 December 2026 · Source comparison by `flip`

Motorola published the charger, gauge and charge manager sources. The public Oneli overlay is from Android 12. [oneli-local’s comparison](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8127082603) covers the installed PVT overlay (entry 3) and selected branches and constants in both slots of build U2SLS34.1-42-14-11. The charger logic, ESR defaults, thresholds, recovery paths and GPIO polarity agree where checked. This was a file comparison. It establishes neither live pin levels nor measured response times.

## What determines the switch choice

[Oneli wiring and limits](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-common-overlay.dtsi#L225-L274) · [Motorola callback](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/sgm4154x_charger_lite/sgm4154x_charger_lite.c#L2817-L2935) · [USB input](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/sgm4154x_charger_lite/sgm4154x_charger_lite.c#L789-L804)

PM8350B GPIO1 and GPIO3 are active high in the overlay. PM8350C GPIO2 is the separate active-low charger enable. The drawing below identifies three parallel paths between the packs.

Each pack uses its own correction. Subtract current in mA times resistance in mΩ divided by 1000 from measured mV, truncating each correction towards zero. Subtract main from flip after both corrections. The [fallbacks](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/sgm4154x_charger_lite/sgm4154x_charger_lite.c#L3044-L3056) are 40 mΩ for flip and 60 mΩ for main. The public Oneli charger node omits both properties.

| Signed gap, mV | Normal load request | Paired current ceiling, mA |
|---|---|---|
| Negative | Off | 1200 |
| 0 through 60 | Both | 1200 |
| 61 through 90 | Both | 900 |
| 91 through 120 | Both | 600 |
| 121 through 150 | Both | 300 |
| 151 through 400 | Both | 0 |
| 401 through 800 | Low only | 0 |
| Above 800 | Off, error timer | 0 |

The table assumes valid data, a present pack, normal mode and no override. A ceiling never commands charging. [Thermal and current limits](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/sgm4154x_charger_lite/sgm4154x_charger_lite.c#L231-L259) also apply. The overlay distinguishes a 1214 mA profile from a 1200 mA charger maximum.

The extra isolation rule requires all three conditions together — charger online, input current above zero after conversion to mA, and main current at least zero. The [flip gauge](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/bq27426_fg_mmi/bq27426_fg_mmi.c#L1357-L1361) and Oneli inversion flag give positive charging current. [Main GLINK](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/qti_glink_charger/qti_glink_charger.c#L589-L601) passes the firmware value through with unit conversion. The sign of the Linux main reading is covered below.

## Protection and timing

[Defaults](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/sgm4154x_charger_lite/sgm4154x_charger_lite.c#L26-L29) · [Protection branches](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/sgm4154x_charger_lite/sgm4154x_charger_lite.c#L2447-L2536)

The source falls back to 4600 mV for overvoltage, +1500 mA for charge overcurrent, −1500 mA for discharge overcurrent and 60 s for recovery. These are fault thresholds. They are unsuitable as operating targets. An active fault restarts the timer.

- Overvoltage or charge overcurrent requests both switches and disables and suspends charging. After the trigger clears, continued charger presence within the window retains both switches and requests high impedance.
- Discharge overcurrent requests low only. After the trigger clears, absence of a charger within the window changes the request to off.
- Other recovery combinations clear protection. A fixed hold of the initial switch state would diverge from this code.

[Notification order](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/mmi_charger/mmi_charger.c#L1699-L1703) · [Scheduling](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/mmi_charger/mmi_charger.c#L2225-L2233) · [Board interval](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/waipio-moto-common-charger.dtsi#L1-L10) · [Event handling](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/mmi_charger/mmi_charger.c#L2569-L2580)

The manager calls the paired callback before charge configuration. With the published settings it schedules 10 s when the charge rate is nonzero and the combined battery is not full, otherwise 100 s by default. Factory mode uses 1 s in source and 5 s in the installed module. Battery, USB and wireless property changes can schedule immediate work. These delays do not guarantee a fault response time.

The installed overlay sets `mmi,ibat-calc-alignment-time` to 1000 ms. In the [public getter](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/mmi_charger/mmi_charger.c#L2640-L2684), a read of combined CURRENT_NOW after that interval queues immediate work and returns the cached value without waiting. [INFERRED] If the installed getter matches, polling can shorten the delay. There is no independent one-second timer here. The charger chip’s own 10 s monitor and the conditional 70 s wake alarm are separate.

The installed overlay omits the public main pack’s 3000 mV shutdown property. The [public check](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/mmi_charger/mmi_charger.c#L1462-L1469) requires a positive threshold. Absence from one overlay cannot establish the state of all shutdown protections.

The [gauge reader](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/bq27426_fg_mmi/bq27426_fg_mmi.c#L1123-L1136) treats average current as signed. [Motorola’s status code](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/bq27426_fg_mmi/bq27426_fg_mmi.c#L1250-L1258) treats positive values as charging. [TI §5.9](https://www.ti.com/lit/ug/sluubb0/sluubb0.pdf#page=26) describes a one-second average in normal mode. Brief peaks can be missed even with frequent reads.

## Linux integration risks

The [margay3 driver](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/power/supply/sgm41542_charger.c#L751-L841) binds to SGM41542. Its [ID check](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/power/supply/sgm41542_charger.c#L948-L960) accepts the same masked value, 0x68, as SGM41516D. During power supply initialisation it can program 2040 mA if battery information is absent or invalid and clears hardware JEITA temperature control. Adding a compatible string alone would leave the paired policy absent.

The [SG Micro data sheet](https://www.sg-micro.com/rect/assets/3d8571cb-6d41-4154-8ee5-929f5b2630d5/SGM41516_SGM41516D.pdf) pp. 23, 30, 39–40, 45–46 documents watchdog fallback, fault latching, charge enable, current and ID. Watchdog expiry can restore charge enable and 2040 mA. Actual current also depends on nCE and input conditions. A software stop alone cannot establish safe behaviour after reset.

[Existing telemetry](https://github.com/Drzet/razr2022_nuc/blob/667868fe718c980d3a842e864f61040284c9aa97/tools/native-shell/optional/pack-telemetry/oneli-packs#L182-L196) reads register 0x09 once. This consumes fault history. NTC is live. A future driver needs sole ownership of fault reads and must retain history separately from active faults.

## Can software guarantee a safe stop?

**No for active charging on the documented circuit.** A single charger reset while the PMIC continues to drive enable low defeats the programmed current ceiling. A stalled host can also leave charging active without pack temperature supervision. This finding concerns the guarantees available to a Linux driver. It does not establish that an overcurrent has occurred or that every board is populated as drawn.

### Circuit traced from the owner's original screenshots

Motorola `maven.cpm` rev 03, `Schematics_256_MP_0616.pdf`. References below are drawing designators. The fitted PVT parts, actual voltages and boot states remain unmeasured. No drawing or firmware is included.

- **CHARGER: SMG41516D** (printed title). The enlarged label reads **U502** SGM41516D, correcting U500 in the [archived transcription](https://github.com/Drzet/razr2022_nuc/blob/archive/astra/fingerprint-pid1-20261222/docs/oneli_schematic_evidence_2026-10-15.md#L49). E3 (CE_N) connects to CHG_EN. R503 is 10 kΩ to VREG_S10B_1P8. R516 to ground is marked DNI. The PM8350C CTRL/GPIO drawing puts CHG_EN on **GPIO2, pin 134**. This agrees with the [board pin state](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-common-overlay.dtsi#L83-L121). The selected Android state drives high. It says nothing about the interval before the driver takes ownership.
- [INFERRED] With S10B valid, R503 fitted and the PMIC high impedance, CE_N should rise above the 1.3 V high threshold. The resistor cannot override a driven low. If S10B disappears, no independent high bias is established. U502 can be powered from battery or VBUS. See SG Micro pp. 5, 11 and 20.
- **Temperature** — D3 (TS) sits between R505 and R506, both 10 kΩ, from RGEN (U502 REGN) to ground. The calculated ratio is 50%, inside the normal window on p. 10. [INFERRED] On this circuit TS cannot sense a hot or cold cell. Gauge telemetry and charger die protection cannot provide an independent cell cutoff after a host stall. Separate pack protection is unverified.

**BRIDGE: CONNECTORS**, sheet 19, and PM8350BH CTRL/HAPTICS show three branches between BATT_FLIP and BATT_PLUS_BASE.

| Path | Evidence and consequence |
|---|---|
| R913 | 100 Ω directly between rails. [INFERRED] If populated, both switches off still permits current in either direction. A 0.5 V terminal difference would give 5 mA. This is a possible explanation for the small recorded current, not proof of its cause. |
| PM8350BH GPIO1 pin 114 | FLIP_BALANCE_EN_N via R908 to Q904. R909 pulls down, R910 is DNI. Q904 drives the common gates of Q902/Q903. R903 and R912 are 2 Ω each in series. [INFERRED] A high at GPIO1 turns on the resistive path via inversion. The suffix alone is misleading. This branch can conduct both ways. |
| PM8350BH GPIO3 pin 139 | FLIP_BATTPLUS_EN drives U900 EN. WS4695C-12 VIN is flip and VOUT is base. [Data sheet](https://www.ovt.com/wp-content/uploads/2022/03/OV-WS4695C_Rev0.91.pdf) pp. 2, 4, 9 specifies active high, internal pull-down and reverse blocking. R966 = 470 Ω gives a nominal 1000/470 ≈ 2.13 A forward limit. This is a discharge path, outside the USB-to-flip charging path. |

### Fault analysis

| Event | Consequence |
|---|---|
| U502 power-on reset, register reset or active watchdog expiry while CE_N stays low | CHG_CONFIG returns to 1, ICHG to 2040 mA and VREG to 4208 mV. With suitable input and a depleted pack, autonomous charging can begin before Linux intervenes. Actual current depends on input, battery voltage and regulation. Watchdog expiry retains IINDPM and several other fields. An input limit is not a battery current limit. See SG Micro pp. 20, 22–24, 39–42. |
| Linux stalls with charging active | An enabled charger watchdog reverts to defaults when it expires. Disabling it leaves the last configuration without software updates. Neither guarantees shutdown. A reboot of Linux alone does not imply a U502 reset or GPIO release. |
| SGM I²C access fails | Register disable and readback can both fail. A working PMIC control path could inhibit charging separately. This depends on a running controller. |
| Main or flip measurement is stale, or a bridge output remains asserted | The signed gap and temperature decisions cannot be trusted. CE_N inhibits U502 charging only. It cannot disconnect a bridge path. |

[Motorola's enable and disable functions](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/sgm4154x_charger_lite/sgm4154x_charger_lite.c#L911-L935) pull CE_N low on enable but clear only the register bit on ordinary disable. [INFERRED] This is consistent with the [December observation](../HARDWARE.md#batteries) of enable asserted and the charge bit clear. That observation alone does not prove the present pin voltage.

### What was observed

[oneli-local, 27 December](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8127288824) reported CE_N configured output low, both bridge controls input low. An input reading low does not guarantee a driven low. R503 cannot inhibit the charger against the reported output configuration. The current charger registers are unknown.

The [22 December diagnostic](https://github.com/Drzet/razr2022_nuc/blob/archive/claude/cover-hwinfo/docs/handoffs/oneli-flipdiag-runbook.md#L71-L79) recorded 138 samples with watchdog off, charge bit clear, 300 mA fast-charge setting, 500 mA input limit and zero flip current. It sampled a nearly full pack above the 4.208 V reset target. It cannot establish behaviour with a depleted pack. The watchdog expiry case applies only if armed.

Main current polarity is confirmed for Linux. Positive means charging and negative means discharging. The charging window showed net positive current with a rising charge counter. In the [matched discharge window](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8127826438) all 91 readings were negative (−608 to −136 mA over 906 s on USB SDP). The counter fell from 2246 to 2241 mAh despite status “Charging” and capacity 100% throughout. The reported integral was −46 mAh, versus −5 mAh from the counter. Use signed main current for the paired decision. USB presence, status and capacity cannot establish direction. The counter corroborates direction only. These observations concern the main pack. They do not demonstrate controlled flip discharge.

### Linux architecture and decision

[margay3](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts#L994-L1003) exposes the I²C bus with neither client bound. Retain observation only. Binding a client would displace existing i2c-dev telemetry. No powered trial is proposed.

A future design would give one kernel policy owner exclusive control of U502 and both bridge outputs. It would consume fresh, signed, pack-specific gauge data and main supply events, serialize transitions, preserve latched faults, and expose read-only status through power_supply. On missing data, reset, fault or teardown it would request hardware inhibit, both controlled paths off and explicit requalification before resuming. A software error handler only covers faults while the host can execute it.

The decision can change if board-specific evidence establishes independent protection for the NM40 current and temperature envelope during U502 reset and host loss, plus bounded bridge behaviour with a stalled host. An autonomous cutoff or a documented independent limiter and thermal interlock could supply this evidence. A pull-up, shorter polling, Android parity or a successful normal charge cannot establish it.
