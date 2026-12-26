# From phone to NUC · notes, nothing built

The goal: the board out of its case, with a cooler and without batteries. Desk research of 24 December. **Nothing here was measured on or fitted to the phone. Do not disconnect a battery because of this page.** The full notes with all sources are on the tag `archive/claude/native-build`.

## Cooling

| | |
|---|---|
| Heat to remove | about 10 W for the chip under CPU load ([GSMArena's figure](https://github.com/Drzet/razr2022_nuc/blob/ff11fd04c5c91d76973b54996481bac33ea8186e/docs/handoffs/oneli-nuc-cooling.md)). The whole phone took about 7 W with 4 build jobs, slowed down at 95 °C |
| Goal | below 80 °C in the same 4-job build. The memory on top is rated for 85 °C |
| Contact | only the memory package, 12.6 x 14.0 mm. It sits on top of the processor, all heat goes through it |
| Free space around it | 1.3 to 1.5 mm to the next parts, taller coils from 2.3 mm on the right |
| Screw holes | two, 21 mm apart, both on the right side. Alone they press unevenly |
| Behind it | capacitors, no hard support |
| Other hot parts | power chip 13 mm to the right: thermal pad. PM8350C, PM8450 and the flash memory are on the other side: airflow or pads |

**Candidate: heatpipe assembly of the ASUS UL30VT** (13N0-HAA0101). One copper contact in the middle, very likely for its processor, and two aluminium plates that may have to be trimmed. The copper is probably larger than the memory, so a copper shim of about 12 x 13 mm is needed. **Measure first:** the copper, its height below the pipe, its four holes. The fan (5 V, 0.4 A) is fed from the supply, not from the phone.

## Power without the batteries

**Chosen way:** feed the pads of an old battery's protection board, where the cell was. Connector, ID and temperature sensor then stay the original ones.

`68 W charger → charger board with 18650 → fuse → protection board of the pack → phone`, dock **without** a charger.

- The dock worked fully from the phone alone (owner, 24 December).
- **The danger is the phone's own charger.** It charges without Linux, by the ADSP, up to 4.40 V or more. A 4.2 V cell must not get that. The owner left out the blocking diode, because in the NUC nothing can feed the USB port. **The cable to cat5 does feed it:** flash and use SSH over USB only attended and with the cell not full.
- For permanent use the cell needs its own protection board for 4.2 V. A 1S board, never a 2S one.
- Use a genuine high-current cell. A TP4056 board (1 A) is too weak.
- **USB alone is not enough:** about 7 W arrived through the dock, with 8 jobs the battery had to help. Starting without a battery is unproven.
- **The flip battery stays unused.** It stores little and needs Motorola's switching rules.

**Order:** build the supply and test it on a dummy load (never above 4.35 V, not below 3.9 V at 5 A). Read the ID lines in the schematic. The only working battery is cut last.

Not known: overcurrent limit of the protection board, how the level behaves without a cell, how the firmware reacts to a foreign ID.
