# USB · Round 50 · Source review

**Hold GPIO7 changes.** The Round 49 synthetic tree links PTN3222 reset to PM8350C pin 7, active low. The real diagnostic tree lacks its explicit default pinctrl link. Graph checks establish connectivity only.

[INFERRED] Pin control can apply a cached high before driver acquisition asserts physical low and votes the rails. Neither the initial level nor off-rail tolerance is established. Keep the driver sequence. Do not guess a forced level, add a hog or change rail votes. Check PTN3222BUK electrical limits, supply sequencing and pad wiring before deciding. The driver also ignores some GPIO return values.

Native handoff and a bound controller precede gadget testing. No observed electrical failure or USB enumeration on native Linux.

[Full review at 91867987](https://github.com/Drzet/razr2022_nuc/blob/9186798746d5cc8c895fca7280a26dd2ee4af20e/docs/handoffs/2026-10-13-usb-tenth-round.md#L1-L49) · [Earlier evidence](history-usb-through-r50.md) · [Current assignments](https://github.com/Drzet/razr2022_nuc/blob/main/docs/NEXT_TASKS.md)
