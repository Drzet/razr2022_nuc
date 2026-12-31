# A window for the eSIM

[`lpa-gtk`](https://codeberg.org/lucaweiss/lpa-gtk) 0.4 by Luca Weiss, for the installed `margay5`. No kernel change. On the phone, in this folder, as the desktop's user:

| Command | Does |
|---|---|
| `bash esim-window install` | packages, source at `35e272af3840`, build, "eSIM Manager" in the menu. Asks for the password |
| `bash esim-window remove` | all of it away. Plans and packages stay |

- **All changes are made by `oneli-esim`,** the window only asks for them: pieces of 255 bytes, ModemManager's rest, the modem's new card, the APN, telling the operator.
- **Never both at once.** They share one lock. The window then says that `oneli-esim` is working in a terminal, or the other way round.
- **Codes and card numbers** go through a pipe, into no command line, process list or log. The window shows the card number, and the chip's number under "View eUICC Chip Info". Look out with screenshots.
- **`esim-root`** is the only part that runs as root. A `sudo` rule allows it without a password, so any program of this user could switch or delete a plan.
- **Differs from the original** (`window.patch`): it does not stand still while it works, says how it ended, takes a confirmation code and an APN. No "Disable": switch mobile data off instead.
- **QR codes, ours too:** by camera or out of a picture. The code only goes into the field, nothing is loaded before "Continue". The main lens is fixed at about 1 m ([CAMERA](../../docs/CAMERA.md)): show the code large on another screen, or take a screenshot of it and use "QR code from a picture".

`test-root` runs `esim-root` and `margay5`'s `oneli-esim` against the stand-in chip of `margay5`'s tests.

**On the phone, 31 December, by the owner:** installed, his plan deleted in the window, then installed on another phone (Moto 60). Not reported: adding or switching a plan in the window, and the QR scanner with the real camera.
