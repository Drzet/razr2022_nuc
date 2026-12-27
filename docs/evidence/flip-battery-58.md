# Oneli flip battery · [issue 58](https://github.com/Drzet/razr2022_nuc/issues/58)

27 December 2026 · Source comparison by `flip`

Motorola published the charger, gauge and charge manager sources. The public Oneli overlay is from Android 12. [oneli-local’s comparison](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8127082603) covers the installed PVT overlay (entry 3) and selected branches and constants in both slots of build U2SLS34.1-42-14-11. The charger logic, ESR defaults, thresholds, recovery paths and GPIO polarity agree where checked. This was a file comparison. It establishes neither live pin levels nor measured response times.

## What determines the switch choice

[Oneli wiring and limits](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-common-overlay.dtsi#L225-L274) · [Motorola callback](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/sgm4154x_charger_lite/sgm4154x_charger_lite.c#L2817-L2935) · [USB input](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/sgm4154x_charger_lite/sgm4154x_charger_lite.c#L789-L804)

PM8350B GPIO1 and GPIO3 are active high in the overlay. PM8350C GPIO2 is the separate active-low charger enable. The software names do not establish the physical current paths through U900.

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

The extra isolation rule requires all three conditions together — charger online, input current above zero after conversion to mA, and main current at least zero. The [flip gauge](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/bq27426_fg_mmi/bq27426_fg_mmi.c#L1357-L1361) and Oneli inversion flag give positive charging current. [Main GLINK](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/qti_glink_charger/qti_glink_charger.c#L589-L601) passes the firmware value through with unit conversion. The firmware sign is unverified.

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
