# cat5 does not see the phone after the wall charger · [#101](https://github.com/Drzet/razr2022_nuc/issues/101)

**Who tells the controller that a computer is there:** only the connector driver. There is no other way.

1. The power firmware (ADSP) reports "connected", at first often without saying what is connected. The type follows in a second message (`0010`, seen on the phone on 18 December).
2. `ucsi_partner_change()` sets the USB role from that type. Computer and charger both give "device", unplugging gives "none".
3. `dwc3_qcom_set_role_notifier()` switches the controller's cable signal on for "device" and off for "none" (`UTMI_OTG_VBUS_VALID`). The real voltage on the cable is not wired to the controller ([Qualcomm's text for that change](https://lkml.org/lkml/2025/9/7/240)). Without the signal the phone is invisible, cat5 logs nothing.

**What that says about 29 December**

- `usb_role` = `device` proves nothing: the controller answers `device` for "none" as well (`dwc3_usb_role_switch_get`). `data_role` keeps its last value.
- "Device both times, so nothing changes" does not explain it: if the unplugging is missed, the signal stays on and cat5 finds the phone, as after a start. `not attached` means the signal went off, and was not switched on again. [INFERRED]
- Sleep is not it: the controller never sleeps unless told to, so `power/control` changed nothing.

**Suspect** [INFERRED]: the second message gets lost. If the type arrives after Linux has read the status and before it confirms, the confirmation covers it too, and no message follows. That is a matter of milliseconds, so it happens only sometimes, and plugging in again helps. Linux 5.11 to 5.15 compared the status before and after the confirmation for that reason. Since 5.16 it looks again after one second, but only for a lost unplugging. Mainline and perpetua have nothing more today. The tablet liuqin, with the same chip, saw the firmware merge a connection with later changes ([0725](https://github.com/Seeker0472/liuqin-nixos/tree/HEAD/pkgs/kernel/patches), after sleep) and goes by the status there.

## On the phone, in the failed state, cat5's cable plugged in

`sudo sh usb-state` only reads and ends with one letter:

| | Meaning | Then |
|---|---|---|
| A | Linux was never told that a cable is in | the patch does **not** help. First lead: Linux drops the content of the firmware's message and asks again (`pmic_glink_ucsi_notify`), the answer may have moved on [INFERRED] |
| B | Linux knows the cable, nobody told the controller | the suspect, the patch fits |
| C | the controller was told and does nothing | the fault is in the controller or its transceiver |

`usb-state log`, once after a start, records the connector's messages until the next restart. Then the readout shows the lost message itself. `usb-state wake` tells the controller by hand and brings cat5 back without a restart if it is B, perhaps also with A. It changes something, so run the readout first.

## The patch, for the next kernel, only after a B

`ucsi-late-partner-type.patch`: the look after one second also takes the type, and repeats up to ten times while the type is unknown. Also for a dock that was there at the start. And "not connected" while a partner is still registered counts as unplugged, the other half of `0010`, as on liuqin. No setting changes.

Compiled with the phone's configuration. `test/emulate` runs our connector driver in QEMU against a pretended firmware: without the patch a lost type leaves the role at "none" for good, with it the role comes after about a second, for computer and dock. **That shows the gap in the driver, not that the phone falls into it.** Not tested on the phone.

Left out on purpose: keeping the cable signal always on. It would hide every case, but the phone would pull the data line up before the charger is recognised, which can make a charger look like a computer. [INFERRED]

`test/emulate KERNEL OUTPUT` needs margay4's source and an arm64 kernel with `USB`, `USB_ROLE_SWITCH`, `TYPEC`, `POWER_SUPPLY`, `DYNAMIC_DEBUG` and modules. `test/test-state` checks the readout against stand-in files.
