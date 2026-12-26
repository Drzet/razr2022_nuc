# Thin lines through text on the inner screen, not on HDMI · 26 December 2026

Owner's photo of KDE's crash window, 15:51, on `margay1`: thin horizontal lines through several text rows. They begin at the text and run to the right edge of the screen. The same desktop over HDMI is clean (owner).

- **Difference of the two ways [source]:** the inner panel gets a compressed picture (DSC 1.1, 10 bit at 8 bits per pixel, slices of 1080 x 12), HDMI does not.
- **Known:** the panel keeps its own QP ranges, whatever the parameters say that we send. `dsc_table` 0 (VESA) garbles busy areas, 1 (now) and 2 looked clean on 24 December. Table 1 is from Motorola's public driver, a 2022 branch that is not this phone's ([handoff](../handoffs/oneli-inner-display.md)).
- **Likely [INFERRED]:** table 1 is nearly right, but not in every range. Encoder and panel then part in a line with much detail, and the error runs on to the end of the slice, so to the right edge.
- **Against it, not excluded:** errors on the link to the panel. Then the lines would change with every new picture and not depend on the text.
- Not a sign of a broken panel: the lines follow the text.

## Agent's answer, reviewed by Astra · 17:55

`claude/inner-lines` `caeec50`, [handoff](https://github.com/Drzet/razr2022_nuc/blob/caeec50/docs/handoffs/oneli-inner-lines.md). Table 1 belongs to Motorola's newer panels (NT37703 and later), the ordinary one, here 3, to ours. His model of encoder and panel gives lines from the text to the right edge with 1, none with 3.

- **Read in the source:** the display driver hands the ranges to the encoder at every picture (`dpu_encoder_prepare_for_kickoff`), so the trial needs no restart. The helper module checks panel, slice and depth, takes the device's lock, writes 15 ranges and puts the old ones back when it is unloaded. Nothing goes to the panel.
- `test-lines` run once: pass. Not repeated: his sources in Motorola's trees.
- **RELEASED: one test**, `inner-lines go` from `astra/margay2` `a0d86f8e`.

## Result on the phone · 17:50

Owner, `inner-lines go`, `margay1` or `margay2` by the script's check: **A, table 1 (today): LINES. B, table 3: clean. C, table 4: clean.** The driver's own ranges were put back.

- **The cause is found:** the lines come from our ranges. They go away with either of the other two, without a new start of the panel.
- **Decision: table 3.** The eye does not separate 3 from 4. Motorola's sources give 3 for a panel without the NT37703 flag, and 4 only for a later revision of DSC.
- *Open point:* his model expected faults on this page with 4 if the panel has 3 (42 of 200 slices). The owner saw none. So the model overstates them, or they are too fine to see. It does not change the choice.
- `0001-inner-panel-own-ranges.patch` applies to the 99 patches of `margay2` (dry run). **It goes into the next kernel, no build for it alone.** Until then the lines stay.
- The page has no control to close it in full screen. To mend if the test is ever used again.

## Second run · 17:54

The owner repeated it and turned the phone to landscape and back at each picture: **A, table 1: LINES. B, table 3: clean. C, table 4: LINES.**

- **Table 3 is now shown by the test itself**, not only by the sources: clean in both runs, the only one of the three.
- This is what the model expected (faults with 4 if the panel has 3). The open point above is settled: C was judged clean in the first run, the lines were missed or not drawn then. Which of the two is not known.
