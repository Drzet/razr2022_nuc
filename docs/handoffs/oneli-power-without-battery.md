# Oneli as a NUC · running without its batteries

**24 December, desk research. Nothing was measured or opened for this. Do not disconnect a battery on the strength of this note.**

**Answer: very likely possible, by feeding the battery connector with about 3.9 V. Not proven on this phone.** USB alone is not a suitable replacement.

## Current plan · 24 December, 01:40. It replaces the recommendations further down where they differ

The owner does not buy a second NM50. Three ways to feed DC were compared:

| Feed | Verdict |
|---|---|
| **Through the pack's own board (BMS)** | **Chosen.** Connector, ID, temperature sensor and possibly the main gauge stay. An open-hardware project does exactly this, tested among others with a **Motorola Edge 30**: [phone harness](https://docs.nura.eco/phone-harness/main/connecting-devices.html) of postmarketOS, now Nura |
| Directly to the battery connector or `B_PLUS` | Possible in principle, no gain. Connector, ID, sensor and perhaps the gauge would have to be replaced |
| Into the charger input (USB side) | No. Start without a battery is unproven, a higher voltage there must be negotiated, and on the shared line it would also reach the dock |

**How the harness does it** ([firmware notes](https://docs.nura.eco/phone-harness/main/firmware_notes.html)): a USB-C **PPS** supply is asked for the battery voltage itself, 4.2 V for one cell, up to 5 A. No converter. Two LM73100 follow as switch and **ideal diode**: they open at once when the phone side is higher, so the phone cannot charge into the supply. A large capacitor steadies the rail. Up to 35 W tested.

**Consequences**

- The ideal diode removes the charging danger in hardware. It is required, software alone is not enough: the ADSP charges without Linux.
- **Simplest use: charger on the battery feed, dock without a charger.** Then there is no USB supply and nothing to charge. The phone has to supply the dock.
- **Owner, 24 December, 01:47: the dock works fully from the phone, without a charger.** So the simplest form is open. The power that the dock takes from the phone is not measured and adds to the feed.
- What the phone does when it tries to charge and the diode is open is not known for Oneli. Test it last.
- As a second barrier Motorola's own driver can stop charging: message owner 32782, opcode 0x10001, property 13 `CHG_DISABLE` or 12 `CHG_SUSPEND` (`qti_glink_charger.c` and `.h`, e9dd9c32). Linux has nothing for it. Not tried, needs a small driver and Astra's release.
- **The only NM50 is the working one.** Cutting it cannot be undone without buying a pack. Therefore the supply is built and tested on a dummy load first, the pack is cut last.
- Not known: overcurrent limit of this pack board, whether it needs waking, how the gauge's level behaves, whether the 68 W charger offers PPS at 4.2 V with enough current.

### Preferred supply: 18650 as buffer with its own charger (owner's idea, 24 December, 01:56)

`68 W charger -> charger with power path + 18650 -> fuse -> diode -> pack board -> phone`, dock without a charger

- **The diode is what makes a 4.2 V cell acceptable.** The phone would charge it to 4.40 V. The diode must sit between the cell and the pack board, without a way around it. The earlier "no ordinary 18650" stays true without the diode.
- **Not any 18650:** a genuine high-drain cell, for example Molicel P28A or Samsung 25R (20 A).
- **Not a TP4056** (about 1 A, 4 W). An IP2312 module gives 3 A, but the load hides the end of charging and it has a charging time limit, so it may stop while the phone runs.
- **BQ25895 type module:** feeds the load first, the rest goes to the cell, the cell helps at peaks. Input 3.9 to 14 V, 3.25 A at most, so about 13 W from 5 V. System output 3.5 to 4.5 V, cell path up to 9 A, 4.208 V charge voltage and 2 A by default. [TI](https://www.ti.com/product/BQ25895). To check on the module that is bought: that the system output is brought out, and its input limit without software.
- Separate protection board for the cell (4.25 to 4.30 V, 8 A or more). The NM50's board does not protect a 4.2 V cell.
- Cell away from the heatsink, charging allowed only up to 45 C for the 25R. About 10 Wh, roughly an hour at 7 W.
- Better than the 5 V supply below: no mains wiring, covers peaks, survives a power cut. Worse: a lithium cell stays in the system. Same rule: test on a dummy load, cut the NM50 last.

**Diode left out, owner's decision of 24 December, 02:15.** In the NUC the dock never gets a charger and its power port is not brought out, so nothing can charge the cell through the phone. Saves 0.3 to 0.4 V and about 1 W at 3 A.

- **Separate 1S protection board, corrected at 02:18 after the owner's question:** not needed for the first test with the cell alone. No charger is connected, and the NM50 board lies between cell and phone; such boards normally cut off at deep discharge and short circuit [general knowledge, not checked on this pack]. The fuse covers the wiring before it.
- **For permanent use it is needed,** because the external charger sits directly on the cell: if that fails, only a cut-off made for 4.2 V (about 4.25 to 4.30 V) stops it. It may already be on the charger module.
- **The USB cable to cat5 also brings 5 V.** Flashing and USB SSH therefore can charge the cell. Only attended, with the cell not full, or with the cell path protected by a diode for that time.
- Owner has: 3200 mAh 18650 (model not known), 1S and 2S charger boards, multimeters. 2S boards must never be used on one cell.

### Cell that the phone may charge itself · search of 24 December, 02:25

- **4.40 V may not be enough.** A seller lists the NM50 with **4.48 V** ([listing](https://www.amazon.com/ERYNK-Rechargeable-Compatible-Motorola-XT2251-1/dp/B0FHHNNT84)). 4.40 V is the limit in Motorola's Linux driver, which does not run here, the ADSP uses its own. Highest value seen under Linux: 4.316 V at 96 %, still charging. Read `voltage_max` before choosing a cell.
- Common 18650 end at 4.20 V, a few at 4.35 V (LG E1). None found for 4.40 V.
- Phone packs fit by voltage, seller's data: Galaxy A50 4000 mAh, nominal 3.85 V, 10.99 GBP; Galaxy S21 Ultra 5000 mAh, 4.45 V, 23.99 GBP. Both need the cell cut off and put on the NM50 board. A complete NM50 is offered at 19 GBP.
- **Such a cell gives the same arrangement as the present NM50:** charged through the phone, limited by the dock. The present pack does that already for nothing.

### Fallback: supply without a cell · 24 December, 01:49

The 68 W charger offers fixed voltages only (owner), so it cannot give 4.2 V directly. Proposal, not built:

`5 V / 10 A supply, adjusted to 4.5 V -> Schottky diode -> large capacitor -> pack board -> phone`

- **Mean Well LRS-50-5:** adjustable from 4.5 to 5.5 V, 10 A, overvoltage cut-off 5.9 to 7.3 V, about 14 to 17 GBP in UK shops.
- **Schottky diode, 30 A class, on a small heatsink.** It lowers the voltage and blocks charging current. Expected 0.25 V at small and 0.4 V at 4 A, so about 4.25 to 4.1 V at the pack board. **Estimated, must be measured.** 100 Ohm across the output keeps a small load, otherwise the voltage creeps up towards 4.5 V. Fuse in the output line.
- Why not the 68 W charger with a trigger board and a step-down module, about 10 GBP: when such a module fails, 9 to 20 V can reach the phone. The 5 V supply can at worst rise to its own cut-off. That is lower but not harmless either.
- LRS-50-5 has open mains terminals. Earth, cover, fused plug.
- Pass on the dummy load: never above 4.35 V without load, not below 3.9 V at 5 A, 30 minutes without excessive heat.

## Evidence

| Point | Source | Strength |
|---|---|---|
| Qualcomm's development board for SM8450 with PM8350, PM8350B and PM8350C runs from 12 V without a battery. A step-down converter makes **3.9 V** for the system. The battery is optional | [Lantronix HDK8450 user guide](https://www.lantronix.com/wp-content/uploads/pdf/PMD-00133A_hdk8450_sm8450p_processor_user_guide-3.pdf), 3.4.1 and 3.4.2 | Strong for the PMIC family, not for Motorola's board and firmware |
| In oneli's schematic `B_PLUS` feeds the PMIC inputs directly | [schematic evidence](../oneli_schematic_evidence_2026-10-15.md), section 2 | Reference design |
| Qualcomm boards without a battery carry an **ID resistor of about 10 kOhm**. The firmware then assumes a made-up battery with fixed level and state, so that nothing shuts down | [Linux list, May to July 2026](https://patchew.org/linux/20260518-add._5Fdc._5Fin._5Fsupport-v1-0-31fbaa329879@oss.qualcomm.com/) | Qualcomm's firmware. Motorola's may differ |
| The boot firmware reads the ID as well: `Battery ID: 9843Ohm`, `debug board connected`, on another Qualcomm board | [RUBIK Pi 3 log](https://github.com/qualcomm-linux/meta-qcom-3rdparty/pull/76) | Other chip |
| The HDK has switches for 7.5 kOhm (ID) and 100 kOhm (temperature sensor) | HDK guide, table 3-5 | A hint for values, not oneli's |

## Options

| | Verdict |
|---|---|
| **A. Regulated 3.9 V at the main battery connector**, with ID and temperature resistor | **Target.** The way Qualcomm does it |
| B. USB-C only, no battery | Not suitable. About 7 W arrived on 24 December, the battery had to help with 8 jobs. Behaviour without a battery is unknown |
| C. Keep a healthy main battery, away from the heat, with a limited charge level | Fallback. The power path stays as it is. The charge limit is not available under Linux yet as far as known |

**Owner's proposal, 24 December, 00:53, now the preferred form of A:** take the small protection board with its cable from an old NM50 pack and feed 3.9 V into the pads where the cell was. Connector, ID and temperature sensor are then the original ones. From general knowledge of such packs, not checked on an NM50:

- The phone sees a real pack, **so it will try to charge.** Its overvoltage cut-off acts only above the normal charge voltage and does not replace protection of the converter.
- The level comes from the phone's gauge, which expects a cell. It may drift to 0 % and make Linux shut down. The fixed level of the 10 kOhm resistor is lost.
- The protection may stay off after the cell was removed until a charge voltage appears at the connector side once. Its overcurrent limit is unknown.
- The board and cable drop some voltage under load. Measure at the phone's side.
- Needs a second pack, so that the working one stays. The temperature sensor stays at room temperature, away from the heatsink.

**Another cell on the old pack board (owner's question, 00:56):**

- **No ordinary 18650 or LiPo.** They end at 4.20 V. Motorola's device tree allows 4.40 V, and under Linux 4.298 V was read at 97 % while still charging (note of 16 December). The pack's own cut-off is made for the higher voltage and would not protect such a cell.
- Possible only with a new cell for at least the pack's printed charge voltage, that takes up to 4 A of charge (`mmi,max-fcc-ma`), with the temperature sensor on that cell. The gauge profile stays that of the NM50.
- **A complete new NM50 is simpler** and is option C: nothing to cut, charging stays as designed, peaks are buffered. It does not raise the 7 W from USB, so long heavy load still drains it.
- Never a cell and the 3.9 V supply on the same pads.

## USB input: dock against the same charger directly, 24 December, 00:58 to 01:04

Same 68 W charger, same boot, battery at 39 to 46 %, average after settling:

| | Through the dock | Charger directly |
|---|---|---|
| USB voltage | **4.37 V** | **8.6 to 8.7 V** |
| Into the battery | about 1.05 A | **about 1.9 A**, at first 2.3 A |

- **Linux and the phone do get a 9 V supply.** The limit is on the way through this dock: the dock, its cable, or what the phone and this dock agree on.
- The reported USB current is not usable: 397 mA at 8.6 V is 3.4 W, while the battery alone took about 7.6 W. So the 7 W through the dock is only roughly supported, by battery current plus an assumed 2 to 3 W for the phone.
- Directly, about 7.6 W went into the battery and about 1.5 W into the phone (383 mA between the plugs), so **at least about 9 W**. That is not a measured maximum and not yet the 15 W of the design.

- 01:09, charger on the dock first, then the phone: 4.42 V and 984 mA into the battery, no change. The plug order is not the reason. Linux does not show what the dock offers (`ucsi-source-psy`: 0).
- **Choice of dock depends on the power route.** With a battery (option C) it should pass 9 V on. With the 3.9 V supply (option A) its power is not needed and is the charging risk.

## Flip battery as a third route? (owner, 24 December, 01:10)

**Possible with new software, but it does not solve the power problem.** It stores little and brings no power in.

- Gain: 418 mAh by its gauge on 22 December (712 mAh by design), against roughly 1500 mAh usable in the main pack. About a quarter more time on battery, some 14 minutes at 7 W.
- Motorola's rule (`sgm4154x_charger_lite.c`, e9dd9c32), delta = flip minus main open-circuit voltage: switches **off** if the flip pack is lower than the main pack, or while the charger supplies current, or above 800 mV difference. Small switch only from 400 to 800 mV, both below that. Overcurrent and overvoltage act on the switches too. It depends on a driver that keeps running.
- Linux has nothing for this: the lines are not claimed, the charger is idle, the pack rests at 4.29 V. A fixed "on" without that supervision lets the packs charge each other without control.
- The flip pack paused the build at 43 °C while it was idle. Current through it adds heat there.
- For a NUC it stays unused. For use as a phone it is a project for the pack package, with Astra's release.

**Correction on the main gauge:** by the pack package it is a BQ27426 run by the ADSP. Whether that chip sits on the phone or on the pack's own board is not known. The note above says "the phone's gauge", that is not proven.

## Requirements for A, my design values

- 3.9 V at the connector under load. 15 W are 3.8 A, peaks are higher: a converter for **8 A**, short thick wires, voltage sensed at the connector, capacitors close to it. Never above the pack's limit, 4.40 V in Motorola's device tree (`mmi,max-fv-mv`).
- **The main danger is the phone's own charger.** The dock brings USB voltage, and PM8350B may then try to charge the "battery", that is push current into the converter. Many converters cannot take that and their output rises. Before dock and supply are used together it must be proven that charging is off, or the supply must be protected against it.
- **Flip battery:** idle under Linux, 0 mA. It has its own switches to `BATT_PLUS_BASE` (U900, Q902, Q903). Their state without the pack and at first power is not known.
- Behaviour of ABL, XBL and ADSP with a foreign ID is unknown. Motorola packs may also carry an identification chip. Stock software reads a battery serial number, the source of it is not known.

## Order of work

1. Schematic: main battery connector, pins, ID and temperature lines. **Owner, screenshot. No risk.**
2. Read the ID that the firmware sees, if Linux shows it.
3. Choose supply and protection, test it on a dummy load. No phone.
4. First start from a current-limited laboratory supply, nothing on USB-C, on Astra's and the owner's decision.
5. Only then the dock, with the battery current watched.

