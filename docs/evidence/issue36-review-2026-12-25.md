# Issue 36, check of the verdicts · Astra, 25 December 2026

| Point | Verdict there | Checked |
|---|---|---|
| KWin crash | same as KDE bug 514082, no backport now | **Agreed.** The KDE bug has the same address in Qt's `doActivate` with the same sensor plugin, on x86. So not the camera, not our kernel |
| Preview upside down | rotation 90 should be 270 | **Agreed for both rear cameras, for a simpler reason** (below). Not for the inner camera |
| Ultrawide black at 1920x1080 | libcamera picks a mode that is too small | **Agreed.** 0.4.0 compares the sensor size, 0.6.0 the output size [read in both] |
| Package holds | the setup script should set them | **Agreed** |

## KWin: additions
- In the KDE bug the crash came inside `start()` of the sensor, while KWin was switching it on. Ours came on a later reading. KDE closed it without a cause ("works for me"). Two more reports are marked as duplicates, one after folding a 2-in-1. **So it can come back here, on a phone that folds and rotates.**
- The backport removes the connection that gets damaged, not what damages it. That stays the reason to wait. Threshold: a second crash with the same fields damaged.
- Not read: KWin commit `b12f2eb` (a limit of my own reading service, not of the site). Its size is the other review's statement.

## Rotation
- The comparison with the PinePhone Pro proves little: front cameras in the kernel have 90 there and 270 on the Fairphone 5.
- It is not needed. The owner sees the picture turned by 180 degrees, and the software passes the angle through. 180 degrees more in the device tree therefore turns it upright, whichever way the angle is counted. Motorola gives both rear cameras the same mounting (roll 90, yaw 180), so both change.
- **Inner camera:** not in in3's device tree. Leave its value until there is a picture.
- Proof is a look at the preview, both rear cameras, phone upright.
