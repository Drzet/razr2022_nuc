# What works · 26 December 2026

**Installed on the phone: kernel `margay3`** (`7.3.0-rc6-margay3`, image `a5dfb305`), Debian 13 with KDE Plasma. Way back: `margay2`. This is the only status file.

"Since" names the day or the first kernel that had it. The kernels in order: `iris2`, `iris3-cover2`, `in1` to `in3`, `margay1` to `margay3`, from 22 to 26 December. Everything was seen on one phone, the owner's.

| Part | State | Since |
|---|---|---|
| Start, storage, Debian | works. After power-off with a charger attached the phone starts in charging mode, the power key then starts Linux | 18 Dec |
| Inner screen | works, 60 Hz. Thin lines through text are gone | in1, lines `margay3` |
| Outer screen | works. **Fault:** comes on with a monitor although the phone is open ([#42](https://github.com/Drzet/razr2022_nuc/issues/42)) | iris3-cover2 |
| Touch, both screens | works. Once two seconds without touch on the inner one (24 Dec) | in1 |
| Folding | works: closing locks and changes to the outer screen, opening goes back in about 3 s. `oneli-fold off` switches it off | 25 Dec |
| Rotation | works, with a lock button in the taskbar | 25 Dec |
| Monitor over the dock | works, 2560x1440 at 60 Hz, two lanes. 1366x768 is slanted, use 1360x768 | 18 Dec |
| Dock: USB 3, Ethernet, storage | works. Sometimes only half of the dock appears, replugging helps. **Fault:** reset when docked while USB data is waiting ([#44](https://github.com/Drzet/razr2022_nuc/issues/44)) | 19 Dec |
| Graphics | works, Adreno 730 with Mesa. No lost answer of its controller since in3 | 18 Dec |
| Desktop | works. KWin crashed twice, cause repaired 28 Dec, to be watched ([#41](https://github.com/Drzet/razr2022_nuc/issues/41)) | 19 Dec |
| Video decoding | works: H.264 and HEVC 8 bit, bit exact. VP9 seen working. Open: 60 pictures a second in a stream, 10 bit, Vivaldi's green. No encoding | iris2 |
| Wi-Fi | works, 5 GHz. Delay and losses repaired by a setting on 26 Dec. Not shown: speed, days of use | 20 Dec |
| Bluetooth | keyboard works. Sound over Bluetooth not tried | 18 Dec |
| Loudspeaker | works, with compressor and limiter. No speaker protection, so the level stays limited. On the owner's phone the top one is defective | `margay3` |
| Microphones | three, each heard on its own | 25 Dec, desktop `margay2` |
| Sound over DisplayPort | heard once, both channels, on `margay1`. From the desktop and while unplugging not tried | 26 Dec |
| Cameras | both rear ones, 30 pictures a second, upright, exposure steady. **Quality poor:** greenish checkerboard on white, one fixed focus, muted colours ([CAMERA](CAMERA.md)). The inner one does not answer, parked | in1 |
| Fingerprint | unlocks the screen, `sudo` and admin windows. 15 touches with other fingers, none accepted: **no measured rate**. The password always works | in1 |
| Clock | runs. Not yet shown after a power-off without network | in2 |
| Battery, charging | main battery read and charged by the phone's own firmware. The percentage leaves out the flip battery, 19 % of the total. Motorola's 80 % limit is not active | 16 Dec |
| Flip battery | read every 10 s, never charged or used by Linux | iris3-cover2 |
| Temperature | chip, board and both batteries logged. The chip slows down at about 95 °C. **No limit by case temperature, so no long full load** | iris3-cover2 |
| Suspend | **does not wake up**, switched off | |
| Volume keys, torch, vibration, flash | volume down only. Volume up and the torch are in `margay4`, built and started once from RAM on 28 December, not installed. Volume up and the torch button work there, the torch with a repair that needs one more build ([#71](https://github.com/Drzet/razr2022_nuc/issues/71)). Vibration and camera flash not started | |
| Modem, eSIM | in trials: modem runs, Linux reads the eSIM. No data yet, nothing installed | 30 Dec |
| GPS, NFC | not started | |

Kernel log: `invalid ipcrouter packet` now and then, no damage seen ([#43](https://github.com/Drzet/razr2022_nuc/issues/43)).

Open work: [NEXT_TASKS](NEXT_TASKS.md) · Facts about the phone: [HARDWARE](HARDWARE.md) · Traps: [LESSONS](LESSONS.md)
