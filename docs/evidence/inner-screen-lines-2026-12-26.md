# Thin lines through text on the inner screen, not on HDMI · 26 December 2026

Owner's photo of KDE's crash window, 15:51, on `margay1`: thin horizontal lines through several text rows. They begin at the text and run to the right edge of the screen. The same desktop over HDMI is clean (owner).

- **Difference of the two ways [source]:** the inner panel gets a compressed picture (DSC 1.1, 10 bit at 8 bits per pixel, slices of 1080 x 12), HDMI does not.
- **Known:** the panel keeps its own QP ranges, whatever the parameters say that we send. `dsc_table` 0 (VESA) garbles busy areas, 1 (now) and 2 looked clean on 24 December. Table 1 is from Motorola's public driver, a 2022 branch that is not this phone's ([handoff](../handoffs/oneli-inner-display.md)).
- **Likely [INFERRED]:** table 1 is nearly right, but not in every range. Encoder and panel then part in a line with much detail, and the error runs on to the end of the slice, so to the right edge.
- **Against it, not excluded:** errors on the link to the panel. Then the lines would change with every new picture and not depend on the text.
- Not a sign of a broken panel: the lines follow the text.
