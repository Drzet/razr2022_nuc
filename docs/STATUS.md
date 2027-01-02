# What works · 1 January 2027

**On the phone: kernel `margay6`** (`7.3.0-rc6-margay6`, recipe `1aa09287ba6a`, kernel `51679c202b55`), Debian 13 with KDE Plasma. Way back: `margay5` (image `4570946c`, recipe `46eccaf7ed0e`). This is the only status file.

`margay6` was started from RAM first and then installed on 1 January 2027. `boot_a` was read back and the read-only checks passed: flip services, gauges, clocks, memory service, kernel log. The modem was on in the start from RAM, as before. It has no long trial, by the owner's wish. What the table below says of `margay5` was not tested again.

"Since" names the day or the first kernel that had it. The kernels in order: `iris2`, `iris3-cover2`, `in1` to `in3`, `margay1` to `margay3`, from 22 to 26 December, then `margay4`, `margay4-paired` and `margay5` until 31 December, `margay6` on 1 January. Everything was seen on one phone, the owner's.

| Part | State | Since |
|---|---|---|
| Start, storage, Debian | works. After power-off with a charger attached the phone starts in charging mode, the power key then starts Linux | 18 Dec |
| Inner screen | works, 60 Hz. Thin lines through text are gone | in1, lines `margay3` |
| Inner screen automatic brightness | Owner reports satisfactory normal use after the [sensor-only update](https://github.com/Drzet/razr2022_nuc/pull/244) at `834c29eb`. [Controls and removal](../tools/sensors/brightness/README.md) | 2 Jan 2027 |
| Outer screen | works. Came on with a monitor although the phone was open, repaired 27 Dec, to be watched ([#42](https://github.com/Drzet/razr2022_nuc/issues/42)) | iris3-cover2 |
| Touch, both screens | works. Once two seconds without touch on the inner one (24 Dec) | in1 |
| Folding | works: closing locks and changes to the outer screen, opening goes back in about 3 s. `oneli-fold off` switches it off | 25 Dec |
| Rotation | works, with a lock button in the taskbar | 25 Dec |
| Monitor over the dock | works, 2560x1440 at 60 Hz, two lanes. 1366x768 is slanted, use 1360x768 | 18 Dec |
| Dock: USB 3, Ethernet, storage | works. Sometimes only half of the dock appears, replugging helps. **Fault:** reset when docked while USB data is waiting ([#44](https://github.com/Drzet/razr2022_nuc/issues/44)) | 19 Dec |
| Graphics | works, Adreno 730 with Mesa. No lost answer of its controller since in3 | 18 Dec |
| Desktop | works. KWin crashed twice, cause repaired 28 Dec, to be watched ([#41](https://github.com/Drzet/razr2022_nuc/issues/41)) | 19 Dec |
| Video decoding | works: H.264 and HEVC 8 bit, bit exact. VP9 seen working. Open: 60 pictures a second in a stream, 10 bit, Vivaldi's green. No encoding | iris2 |
| Wi-Fi | works, 5 GHz. Delay and losses repaired by a setting on 26 Dec. Saves power while the screen is locked. Not shown: speed, days of use | 20 Dec |
| Bluetooth | keyboard works. Sound over Bluetooth not tried | 18 Dec |
| Loudspeaker | works, with compressor and limiter. No speaker protection, so the level stays limited. On the owner's phone the top one is defective | `margay3` |
| Microphones | three, each heard on its own | 25 Dec, desktop `margay2` |
| Sound over DisplayPort | heard once, both channels, on `margay1`. From the desktop and while unplugging not tried | 26 Dec |
| Cameras | both rear ones, 30 pictures a second, upright, exposure steady. **Quality poor:** greenish checkerboard on white, one fixed focus, muted colours ([CAMERA](CAMERA.md)). The inner one does not answer, parked | in1 |
| Fingerprint | unlocks the screen, `sudo` and admin windows. 15 touches with other fingers, none accepted: **no measured rate**. **Fault:** fails now and then ([#105](https://github.com/Drzet/razr2022_nuc/issues/105)). The password always works | in1 |
| Clock | runs. Not yet shown after a power-off without network | in2 |
| Battery, charging | the phone's own firmware charges the main battery, with the values and messages of Android since 1 January ([list](../tools/native-shell/optional/upstream-main-charger/ANDROID.md)), and less current when it gets warm, by Motorola's own steps. Up to 9 V from a USB-C charger with PPS, 500 mA from a computer. The percentage leaves out the flip battery. Motorola's 80 % limit is not active. **Faults:** one power bank with PD stays at 5 V ([#217](https://github.com/Drzet/razr2022_nuc/issues/217)). On USB-A cables the firmware now and then guesses the other side wrong: a charger then gives 100 mA, a computer no data. Plug in again ([#142](https://github.com/Drzet/razr2022_nuc/issues/142), [#101](https://github.com/Drzet/razr2022_nuc/issues/101)) | 16 Dec, as in Android `margay6` |
| Flip battery | used by itself together with the main one, seen on `margay5`. Charges by itself since `margay4-paired`, there it stopped after about 75 s each time. Repaired in `margay5`: three charges on 31 December without a stop. Its percentage can jump ahead ([#58](https://github.com/Drzet/razr2022_nuc/issues/58)) | `margay4-paired`, 30 Dec |
| Drain, screen off | about 85 mA from both batteries together, about 0.35 W, over 4 h with Wi-Fi saving and memory on demand, Claude closed. The chip reaches no deep sleep. Memory stays at 1555 MHz ([#138](https://github.com/Drzet/razr2022_nuc/issues/138#issuecomment-8261765196)) | `margay5`, 31 Dec |
| Memory on demand | works, switched on by hand on 31 December. On again after the restart of 31 December, 19:17 `[INFERRED: by its timer]` | `margay5` |
| Temperature | chip, board and both batteries logged. The chip slows down at about 95 °C. **No limit by case temperature, so no long full load** | iris3-cover2 |
| Suspend | **does not wake up**, switched off | |
| Volume keys, torch, vibration, flash | both volume keys, and a torch button with 200 mA ([#71](https://github.com/Drzet/razr2022_nuc/issues/71)). Vibration and camera flash not started | volume up and torch: `margay4`, 29 Dec |
| Modem, eSIM | mobile data works: 4G 39 Mbit/s, 5G 59 Mbit/s, on an eSIM added from Linux. On `margay5` the modem starts by itself and data goes on, off and on again. A plan can be deleted in a [window](../tools/esim-window/README.md) and moved to another phone, so the eSIM may be empty now. Not shown: data while charging, the modem's clean stop. Text messages not tried, no calls | 30 Dec, `margay5` |
| GPS, NFC | not started | |

Kernel log: `invalid ipcrouter packet` now and then, no damage seen ([#43](https://github.com/Drzet/razr2022_nuc/issues/43)).

Open work: [NEXT_TASKS](NEXT_TASKS.md) · Facts about the phone: [HARDWARE](HARDWARE.md) · Traps: [LESSONS](LESSONS.md)
