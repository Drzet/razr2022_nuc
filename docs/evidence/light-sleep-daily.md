# Light sleep (s2idle) for daily use, 2 January 2027

`power-suspend` for [#139](https://github.com/Drzet/razr2022_nuc/issues/139). Read from the source of `margay6`, Motorola's source and two sister phones. **Nothing was run on oneli, nothing is released.** Counters, the failed night and why not `deep`: [audit of 31 December](power-suspend-audit.md). Runner: [power-suspend](../../tools/native-shell/optional/power-suspend/README.md).

## In short

1. **No watchdog of the hypervisor runs on `margay6`,** so none can restart oneli in sleep. The first sleep is not held up by it.
2. **Not on a charger.** Android never sleeps while one is plugged in. Asleep, neither the heat steps nor the stop at 60 °C of our own driver work.
3. **Today the power key, volume up and the alarm wake it,** by the source mobile data too. Hinge, fingerprint, text messages and plugging in do not.
4. **Two things have to be repaired before daily use with the modem:** our modem service can switch the modem off after a sleep, and ModemManager drops the modem at every sleep.
5. **No service of our own is needed to start the sleep.** KDE does it.

## 1. Watchdogs

| | On `margay6` | In light sleep |
|---|---|---|
| Hypervisor | **off.** `CONFIG_GUNYAH_WATCHDOG` is not set and nothing else starts it. The module of #228 refuses to start unless the status is 0, and it started on 1 January. That restart cleared it `[INFERRED]` | nothing to stand still |
| Watchcat, core 1 | only while the flip pack charges | the flip driver separates the pack and gives core 1 back before anything freezes, and refuses the sleep if that fails (`sleep_event`, priority 1, before core hotplug is locked) |
| The one of #235, next kernel | not there | takes itself off before sleep, **refuses the sleep if it cannot confirm that**, and starts again after waking. Right so: whether the hypervisor's count stands still in our sleep is `[INFERRED]`, and every message of the modem would start it again. Android leaves it on and relies on the standstill (`qcom_wdt_pet_suspend`, `WAKEUP_ENABLE`) |
| The kernel's own lockup detector | **on, and it restarts the phone** (`HARDLOCKUP_DETECTOR_BUDDY`, `BOOTPARAM_HARDLOCKUP_PANIC=y`) | **can raise a false alarm in a long sleep `[INFERRED]`,** see below |

**The false alarm.** In light sleep a message of the firmware wakes one core for a moment. The clock runs on in these moments, the other cores stand still. The detector asks every 4 s of that clock whether the neighbour core has moved, and calls it a hang after the third time (`watchdog_buddy.c`, `is_hardlockup`, `tick_freeze`). So about 12 s of such moments in one sleep could restart oneli, if the neighbour is not woken in between. That the clock runs on is known from laptops, where it ends services with a watchdog after waking ([Debian 1107785](https://lists.debian.org/debian-kernel/2025/07/msg00215.html)). A case like ours was not found. So:

- The first sleep, 30 s: the detector stays as it is.
- The one for the power key, up to 2 minutes, and the one of 600 s: on 28 December the processors were awake for up to 8 of 30 s, entering and leaving included, so 12 s are not out of reach. The runner sets `kernel.hardlockup_panic` to 0 for that time and back again. A false alarm is then a line in the log and no restart.
- Daily use: the same setting until the next kernel, if the 600 s show that it is needed.

**Left open:** if a driver hangs while going to sleep or waking, nothing but the detector and a long press of the power key helps. It was the same on 28 December.

## 2. Charging

| | |
|---|---|
| Android | `mmi_charger.c` holds a wake lock as long as a charger is in, full or not (2160, released only without one, 2240). An alarm of 70 s covers the moment in between (2236) |
| oneli, asleep | the firmware goes on charging with the last limit. `charge-heat` is frozen, the 10 s round of `oneli_main_chg` with the stop at 60 °C does not run reliably, and the flip pack is separated and does not charge |
| **So** | **no sleep with a cable, as Android.** The runner refuses it, KDE does not sleep on "AC power" |
| **Gap** | a charger plugged in while oneli sleeps does not wake it. It then charges without the heat steps until somebody presses the power key. Android wakes. Before daily use this needs the repair in section 6, until then: wake oneli, then plug in |

## 3. What wakes it

| | Today, by the source | Missing |
|---|---|---|
| **Power key** | yes, the interrupt is armed for it | KDE gets the press as well. If the key were set to "sleep", oneli would go back to sleep at once, [known in Plasma](https://discuss.kde.org/t/powerdevil-suspends-immediately-after-hibernate-when-woken-through-docks-power-button/50923). On oneli it is set to "screen off" with locking before (`PowerButtonAction=64`), so the screen may go dark and lock: press once more |
| Volume up | yes, `wakeup-source`. Volume down: no | as in Android for volume up |
| **Alarm** | yes, seen on 28 December. Alarms of KDE's clock come over the same chip | |
| **Hinge** | no. `oneli-fold` looks at the line 4 times a second and is frozen. After waking it sees the change and switches the screens | the line is an output of the sensor processor. Asking Linux for an interrupt on it makes it an input (`msm_gpio_irq_reqres`) and would stop that output. The wake-up controller knows the pin (GPIO115, number 95), so it can work, but only with its own change in `pinctrl`. **Later** |
| **Fingerprint** | no. The driver switches the sensor off in sleep (`fpc1264_tee_suspend`) | the sensor sits in the power key, so the press wakes it and the finger is read after that. Nothing to do |
| **Text message** | no. It reaches the processor, which wakes for a moment, and the programs stay frozen | Motorola wakes the phone for every message of this channel except those of the sensors (`qrtr.c` 981 to 983). Our kernel lacks that. Small patch, section 6. ModemManager has [the same wish open](https://gitlab.freedesktop.org/mobile-broadband/ModemManager/-/issues/694) |
| **Call** | as the text message. oneli has no calls yet | |
| **Mobile data** | yes, each packet that arrives (`ipa_interrupt.c`) | can be too often, the first sleep with data on shows it |
| Messages over Wi-Fi | no, Wi-Fi is switched off in sleep | Android keeps it listening. Later, a setting of `ath11k` that nobody has tried on this phone |
| **Plugging in** | no | section 2 |

Besides these, a sensor or sound processor can end the sleep by itself (`smp2p`), as on `diting`. The runner names who did.

## 4. What comes back

| | In sleep | After waking |
|---|---|---|
| Screens, touch | switched off | seen on 28 December for the screen. Touch gets its power and setup again |
| Wi-Fi | switched off as a whole, firmware loaded again | connects again within seconds, seen on 28 December. SSH and remote access are cut for the whole sleep |
| **Modem** | keeps running in the network | **1.** `oneli-modem` looks at the battery log every 10 s and takes lines up to 60 s old. After a longer sleep the last line is older, and if it looks before the log goes on, it **switches the modem off until the next restart** (`heat \|\| fail`). **2.** ModemManager removes the modem at a sleep that `systemd` starts and may not find it again. `diting`, same chip, lost mobile data that way and repaired it with one option |
| Bluetooth | its driver puts it to sleep | the keyboard connects again by itself. `liuqin` had a dead port |
| Sensors | the processor goes on | `diting` lost one request of a sound or sensor program with every sleep (`fastrpc`, patch 0085). Ours has the same code. To be seen as rotation or folding that stops |
| Sound | switched off | the loudspeakers are started again with the next sound. Not tried. After a pause of their bus they were silent once, repaired (LESSONS) |
| Flip pack | separated, the main pack carries everything | checked for about 15 s, then used again |

## 5. Daily use

**Who starts it: KDE,** "System Settings, Power Management, On Battery, when inactive: Sleep". It asks `systemd`, nothing of ours is in between.

- **Time.** Android sleeps as soon as the screen is off and no program holds it awake. KDE counts from the last touch and not from the lock. **Proposal: one minute after KDE's own time for the screen.** KDE locks before it sleeps.
- **After each waking** KDE counts again from zero and may light the screen. So every needless waking costs a minute of light. That is why the number of them decides.
- **The power key stays as it is set now, never on "sleep",** see above.
- "On AC Power": never.

`systemd`, two things. The first makes `deep` impossible:

```
# /etc/systemd/sleep.conf.d/oneli.conf
[Sleep]
SuspendState=freeze
AllowHibernation=no
```

and `sleep.target` and `suspend.target` are unmasked. The other three stay masked. Way back: mask both again.

**What holds it off.** Debian 13 has `systemd` 257, which keeps to every "block" lock, also those of the one who asks for the sleep ([notes of the release](https://lwn.net/Articles/1001657)). KDE looks at the same locks before it starts.

| | How | To do |
|---|---|---|
| Charger | KDE's "AC" profile | the setting above |
| Dock with power | the same | |
| Dock or monitor without power, USB device | nothing today, and #44 (reset when docking) is open | a rule for `udev` that holds `systemd-inhibit --what=sleep` while a hub or monitor is there. No program of ours |
| Music, video | players and browsers ask KDE for it while they play `[INFERRED]` | one look while music plays: `systemd-inhibit --list` and KDE's battery window. Add only what is missing |
| Downloads | browsers the same `[INFERRED]`, package updates hold a lock | |
| Calls | no calls yet | the program that makes them |
| SSH, Claude with remote access | nothing today | start it with `systemd-inhibit --what=sleep --why="remote access" …` |

**Once asleep, remote access is gone** until somebody wakes oneli. There is no way in from outside.

**If a lock ends while nobody touches oneli,** for example at the end of the music, KDE does not try again before the next touch `[INFERRED from its source]`. The phone then stays awake that night, as today.

**Order:** first sleep (runner) → modem repairs → plug-in repair with the next kernel → a day with KDE's setting. Without the modem the setting can be tried before the next kernel, if the owner wakes oneli before plugging in.

## 6. For the next kernel

| | What | Why | Whose files |
|---|---|---|---|
| 1 | `CONFIG_PM_DEBUG=y`, brings `PM_SLEEP_DEBUG` along | names who woke it (`pm_wakeup_irq`), and can stop before each step (`pm_test`) | `kernel` |
| 2 | `qcom_battmgr`: end the sleep when USB or wireless power comes or goes. Not for the other messages of the battery | heat steps and the stop at 60 °C need the programs awake, as in Android | `upstream`, `kernel` |
| 3 | `qrtr`: end the sleep for messages of the modem, not of the sensors | text messages and calls, and the modem's own requests to `rmtfs`, which wait while it is frozen. Motorola does it | `kernel`, `cellular` |
| 4 | Lockup detector and light sleep | only if the 600 s show the false alarm. Then a repair, or `BOOTPARAM_HARDLOCKUP_PANIC` off, because #235 covers the complete hang | `kernel`, `upstream` |
| 5 | `fastrpc`, patch 0085 of `diting` (GPL-2.0, royka1) | only if sensors stop after sleeps | `kernel` |

**Not proposed:** `DPM_WATCHDOG` (a restart out of a hanging driver) needs `EXPERT`, which changes other settings, and Motorola leaves it off. Patches 0093 and 0110 of `diting`, reasons in the audit. Wi-Fi that listens in sleep and the hinge: later, each a piece of work.

**Without a kernel:** in `oneli-modem`, wait for a fresh line after a sleep before giving up, and `ModemManager --test-quick-suspend-resume` as on `diting`. Both are files of `cellular`.

## Sources

| | |
|---|---|
| `margay6` | Drzet/linux [`d5df204919b0`](https://github.com/Drzet/linux/tree/d5df204919b0b0b39c66866653577ba068ed6179): `kernel/power/suspend.c`, `kernel/time/tick-common.c`, `kernel/watchdog.c`, `kernel/watchdog_buddy.c`, `drivers/base/power/wakeup.c`, `drivers/power/supply/oneli_flip.c`, `qcom_battmgr.c`, `drivers/misc/fpc1264_tee.c`, `drivers/pinctrl/qcom/pinctrl-msm.c`, `drivers/net/ipa/ipa_interrupt.c`, `net/qrtr/af_qrtr.c`, `drivers/net/wireless/ath/ath11k/core.c`. Settings: [`margay5-running.config`](margay5-running.config), from which `margay6` differs only by its named additions |
| Motorola | kernel-msm [`9511d6b2dc46`](https://github.com/MotorolaMobilityLLC/kernel-msm/tree/9511d6b2dc469e5bd836992e3bdd6d19ace112e0) (`net/qrtr/qrtr.c`, `qcom_wdt_core.c`), modules [`e9dd9c32c69e`](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/mmi_charger/mmi_charger.c) |
| `diting` | royka1/diting-ubuntu `e6dca265ed0d`, `KNOWN_ISSUES.md`, `10-diting-modemmanager.conf`, patch 0085 |
| KDE, `systemd` | PowerDevil branch `Plasma/6.3` (`suspendsession.cpp`, `powerdevilpolicyagent.cpp`, `powerdevilcore.cpp`), `systemd` v257 (`sleep.c`), read as a summary and not line by line |
