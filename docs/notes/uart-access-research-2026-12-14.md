# oneli UART access: web and repo check, 14 December 2026

> Copied from the Claude project on 22 December 2026, unchanged except for this note. It adds the pad locations that [the schematic evidence](../oneli_schematic_evidence_2026-10-15.md) lists as unknown. Still not tested on hardware. The board images it names carry a third-party watermark and are not in this repo.

## Already known (from Drzet/razr2022_nuc, docs/oneli_schematic_evidence_2026-10-15.md)
- Debug UART: TX = GPIO26 (ball D24), net SDM_DBG_UART_TX; RX = GPIO27 (ball C24), net SDM_DBG_UART_RX.
- Physical access points: found in the boardview on 14 Dec (see "Boardview finding" below), not yet tested on hardware. Voltage: not measured.
- USB SBU1/2 go to the DP AUX switch (WAS7227Q), so a Pixel-style SBU cable is not expected to work (inference).

## Boardview finding, 14 December (owner's screenshots of the DZKJ viewer)
- The net on SoC ball D24 lists only two pads: D24 and pad "1".
- The net on ball C24 also lists only two pads: C24 and pad "1".
- Both pad "1" points are the two small round gold pads at the corner of the small tab that carries the horizontal connector, on the face opposite the SoC. Viewed with the tab pointing up: LEFT = C24 (phone RX), RIGHT = D24 (phone TX).
- Not confirmed: the net names (not shown in the screenshots), the part references of the pads, and the signal on real hardware.

## Image check, 14 December (other session, from the project images and screenshots)
- Side placement is consistent: the SoC with the stacked Samsung LPDDR is on side 2 (`motherboard_side2_full.png`). The pads are on side 1 (`motherboard_full.png`), at the top-left corner of the top-centre tab, whose other face carries a vertical connector.
- Each net lists exactly two members (ball and pad "1") with no component code. The pads are bare test points wired directly to the SoC, with no series resistor or protection.
- Estimated pad size is about 0.5 mm, with a very small gap between them (inferred against neighbouring 0402 parts). That calls for about 0.1 mm enamelled wire under magnification, or a two-pin pogo fixture. Avoid bridging.
- Lead: the stock LinuxLoader has a fastboot-menu item "Switch console" and strings `Console [UTAG]: %s`, `Console [NULL]: %s`, `Console [default]`. If this enables the serial console on retail units, the wiring can be proven with stock firmware before any custom kernel. Not tested.
- Ground: pick a pad on the boardview GND net (the screw-boss rings are likely candidates) and confirm it before use.

## Next step
- Get the "XT2251 Layout" (boardview) from DZKJ, search both SDM_DBG_UART nets, list every test pad, resistor and connector pin on them.
- Check in the schematic whether any series part on those nets is unfitted.
- Measure before connecting. 1.8 V is expected for Qualcomm GPIO but not measured. First connect ground and phone TX to adapter RX only.

## Wider schematic search, 14 December (evening)
- DZKJ (dzkj16888.com): XT2251 layout listed; Windows app; free trial (3 or 7 days, sources differ); one reseller shows $12.4 for 3 months, $35 for 1 year.
- W2R: schematic, boardview and layout for XT2251, subscription needed: https://w2rsolutions.in/blog/post/moto-razr-2022-xt2251
- androidnovo: 36.6 MB "XT2251-1 schematic", no access requirement shown, contents unverified: https://www.androidnovo.com/index.php?a=downloads&b=file&id=9718
- Borneo also advertises XT2251 schematic and layout.
- No FCC internal photos found for XT2251. No public UART test point found.

## Sources seen
- DZKJ listing with XT2251 layout: https://dzkjtools.com/index.php?c=list&order=posttime&page=76&sortid=0
- WekiHome teardown video: https://www.youtube.com/watch?v=1govCly6gkw
- Not found: any public report of UART access on a physical oneli (search was not exhaustive; paid files not opened, videos not watched).
