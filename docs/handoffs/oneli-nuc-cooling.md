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
