# Oneli as a NUC · cooling with an ASUS UL30VT assembly

**24 December, desk research on the owner's question. Nothing fitted or measured.**

**Enough capacity, very likely. The contact to the chip decides.**

| | Value | Source |
|---|---|---|
| UL30VT processor and graphics chip | 10 W and 14 W | [Tech Report](https://www.techreport.com/articles.x/17939), same chips in the sister model UL80Vt |
| Fan | KSB0505HB, 5 V, 0.4 A | [part listing](https://notebookparts.com/products/asus-ul30v-ul30vt-ul30vt-a1-fan-heatsink-13n0-haa0101) |
| Snapdragon 8+ Gen 1, CPU load | 9.88 W | [GSMArena](https://www.gsmarena.com/testing_the_snapdragon_8_gen_1_plus-review-2426p2.php) |
| Oneli, whole phone, 4 jobs, slowed at 95 C | about 7 W | `oneli-native-build.md`, section 5 |

- **Not verified:** whether the assembly covers both laptop chips. For the processor alone it is made for 10 W, then the reserve is small.
- The memory sits on top of the processor (`motherboard_side2_full.png`, Samsung K3LK7K7). All heat to the cooler goes through it.
- To solve: shield over the chip, flat copper contact that touches only the memory package, light and even pressure with support behind the board, insulation from the parts around it. Power and charging chips need pads or airflow.
- Fan supply from the charger side, not from the phone.

**Test:** same 4-job build as on 23 December. Then: chip up to 95.5 C, 3644 and 6642 slowdown events on CPU4 and CPU7. Goal: chip below 80 C and no events. The goal is my choice.

## Measured on the owner's two board pictures, 24 December

Scale from the memory package, 14.0 x 12.4 mm for this Samsung 496-ball type ([TechInsights, sister part](https://www.techinsights.com/ja/node/52200)). The pictures then give 12.6 x 14.0 mm. Accuracy about 0.3 mm in the plane. **Heights cannot be read from the pictures.**

- Contact area: the memory, 12.6 x 14.0 mm. The processor below is about 15 x 14 mm.
- Free space around it before the next part: about 1.3 mm left, 1.4 mm right, 1.5 mm to the solder line of the shield above. Taller coils from 2.3 mm on the right. A larger laptop platform therefore needs a raised copper piece of about 12 x 13 mm.
- Two screw holes beside the chip, 21 mm apart, both on its right side (6 to 7 mm from its middle). Alone they press unevenly.
- Behind the chip, on the other side, sits a field of capacitors. No hard support there.
- Power chip, probably PM8350BH (label hard to read), 13 mm right of the chip's middle: thermal pad. PM8350C, PM8450 and the flash memory are on the other side and need airflow or pads.
- The memory is rated for 85 C ([part data](https://www.fusionww.com/shop/product/4266964/K3LK7K70BM-BGCP)). That supports the goal of 80 C.
- The owner's cooler has two platforms, so it was most likely made for both laptop chips.

## The assembly itself, from a seller's picture (13N0-HAA0101), 24 December

Picture of the upper side, no ruler. Sizes assume a heatpipe 8 to 10 mm wide and are rough.

- One flat heatpipe, one bend of about 90 degrees, fins at the end. The fan is a separate part.
- **Middle position: small copper block, roughly 14 to 17 mm by 13 to 15 mm, with a frame of four screw arms.** Best candidate for the Snapdragon: about the size of the memory, pressure from four sides.
- Position near the bend: clamp with two arms on a large thin plate, about 30 to 40 mm from the middle one. Too far away for the power chip, which is 13 mm from the Snapdragon.
- End of the pipe: another thin plate. The thin plates may hit the phone board and can be trimmed, the pipe cannot.
- The four screw arms will not match the phone's two holes. A carrier plate or frame is needed.
- To measure: copper block, its height below the pipe, distances of the four holes.

**Correction from a picture of the underside, 24 December, 11:12.** There is one copper contact, not two. The other two are thin grey plates, aluminium or plated metal.

- Copper, middle, four screws: a thin plate with side tabs, not a thick block. Roughly 14.5 x 13 mm to 18 x 16 mm for a pipe 8 to 10 mm wide. The laptop's processor, most likely.
- Grey plate near the bend, two spring arms, T-shaped: probably graphics chip with its memory. Grey plate at the end, one screw: probably chipset or memory. Both inferred from shape.
- The pipe is only the thickness of the copper plate above the chip. **A copper shim is therefore likely to be needed,** so that the pipe clears the neighbours.
- The pipe runs away from the chip on both sides. Best direction by the pictures: along the long side of the board, **fins to the left, short end to the right** over the charger chip. The grey plates then start 27 to 34 mm left and 34 to 43 mm right of the chip's middle, the board ends at 32 and 39 mm. They may just clear it. Trim the plates if not.

**Scale from the laptop's processor (owner's idea, 24 December, 11:22).** SU7300: BGA956, die 107 mm² ([Notebookcheck](https://www.notebookcheck.net/Intel-Core-2-Duo-SU7300-Notebook-Processor.33844.0.html)). Package 22 x 22 mm by Intel's data for sister types with the same socket and die ([SL9400](https://ark.intel.com/products/36689)).

- A plate of exactly 22 mm would give a pipe 12 mm wide. The nearest usual size is an 8 mm pipe pressed flat, about 11 mm wide. **Then the copper is about 20 x 18 mm.** A 6 mm pipe (8 mm wide, copper 14.6 x 13 mm) is not excluded, the plate only has to cover the die.
- With 20 x 18 mm the copper stands out 2 to 4 mm around the memory. The shim is then needed.
- Grey plates then start about 37 mm left and 47 mm right of the chip's middle and clear the board (32 and 39 mm).
