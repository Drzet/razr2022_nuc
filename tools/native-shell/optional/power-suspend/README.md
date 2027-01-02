# Sleep counters and light suspend

For [#139](https://github.com/Drzet/razr2022_nuc/issues/139). What the counters mean: [audit](../../../../docs/evidence/power-suspend-audit.md). Watchdog, charging, waking and daily use: [light sleep](../../../../docs/evidence/light-sleep-daily.md). **Nothing here has run on the phone. `suspend-session` is not released.**

| | |
|---|---|
| `power-snapshot` | reads the power counters and compares two readings. Changes nothing |
| `suspend-session` | one session of s2idle with the clock's alarm. Does nothing without a release line |
| `test-power` | both against a made-up phone. No hardware |
| `fixtures/` | `ddr_stats` of the owner's phone, 30 December, from #138 |
| `candidate/` | one patch, only shows two numbers more. In no recipe |

## power-snapshot

```
sudo ./power-snapshot measure 1800 ~/idle
sudo ./power-snapshot validate 7200 ~/counters
sudo ./power-snapshot --counter ~/counters/counter.json measure 3600 ~/idle
sudo ./power-snapshot compare --public ~/idle/first.json ~/idle/second.json
```

- Two readings and one wait between them. It never reads in between, so it does not keep the phone awake.
- The files are private and stay on the phone. `--public` leaves out names that could be an address or a serial number. Read it before you post it.
- Without `sudo` everything from debugfs is reported as `denied`.
- **Batteries:** minus means the pack gives current. Each has its own counter. Main moves by up to 24 mAh at once as seen so far, flip by 1. Both ends, difference, time and what these steps leave open are always shown. Energy only from 125 mAh on, without a cable at the ends or in between, and only with `--counter`: `validate` has to have checked **both** counters, awake, on the same kernel. The currents shown are of the second reading, not of the time in between.
- **Memory:** every line of `ddr_stats` by itself, no sum and no word about sleep. It says if a line grew by the same as all clocks together.
- **For #137:** all columns of the idle states with their description, soft interrupts, the USB controller's runtime state and everything it asks for, the processors' latency limits. A missing file is named, never 0.
- **The private file** also holds the debugfs text as it was.
- **Conditions** that changed between the readings are named: screens, processors, radios, Wi-Fi saving, USB, flip pack, requests held since the start.
- **It gives no number** if the phone was restarted, a counter went back, or a sleep is longer than the time that passed. A missing or empty file is never a zero.
- It opens only the files in its list. `debug/gpio` and `af00000` are not among them, and the test fails if one is opened.

**For `on-phone`:** the format is `schema` 3: `boot`, `kernel`, `build`, `start`, `end` and `pieces`, each with `is`, `t` and `data`. Tell #139 if a part says `unreadable` on the phone.

The quiet window of 31 December was run with `power-snapshot capture`: [#138](https://github.com/Drzet/razr2022_nuc/issues/138#issuecomment-8261765196). It is not repeated.

## suspend-session

**One session of light sleep on `margay6`. Not released.** On oneli, in a terminal:

```
sudo sh -ec 'd=/usr/local/lib/oneli-suspend; mkdir -p $d; for f in power-snapshot suspend-session released-session; do curl -fsSLo $d/$f https://raw.githubusercontent.com/Drzet/razr2022_nuc/main/tools/native-shell/optional/power-suspend/$f; done; exec python3 -IB $d/suspend-session run'
```

The result again, also after a restart:

```
sudo python3 -IB /usr/local/lib/oneli-suspend/suspend-session result
```

| Stage | Sleeps | Shows | Time |
|---|---|---|---|
| 1 | 30 s, the alarm wakes it. Then one that **the owner ends with the power key**, after 2 minutes the alarm does | that `margay6` comes back with its new drivers, and the key | about 10 minutes |
| 2 | then 600 s | who ends a longer sleep, how often the battery's firmware reports, the lockup detector | about 20 minutes, stage 1 included |

- **Before:** unplug everything, save your work, end remote access. It asks for the wall charger at the end, five minutes time. Wi-Fi and SSH are cut in every sleep.
- **Release, for the coordinator:** `./suspend-session line 1` prints the line for stage 1, anywhere and without the phone. It goes into `released-session` in this folder. It holds for exactly these two files and this kernel. Line 2 includes stage 1. Without the file the command above ends with an error of `curl`.
- **It does not start** with another kernel, a cable, a running watchdog, a flip pack that charges, a missing value of either pack, below 30 %, from 43 °C, if something forbids sleep, if the battery monitor does not run, or if the last session has no end. It names everything that is in the way. **All of it is checked again directly before each sleep.**
- **After the power key** the screen may go dark and lock again, because KDE gets the same press and the key is set to "screen off". Press once more and unlock.
- **The modem may be on.** Its loss after a sleep is told and is no fault of the sleep: our own service can switch it off, see [light sleep](../../../../docs/evidence/light-sleep-daily.md#4-what-comes-back). A restart brings it back.
- **The alarm** is tried awake first. It is set only if the clock has none and cleared only if it still reads the same.
- **After each sleep** it compares: kernel's counters and log, Wi-Fi with an answer from the router, processors, touch and keys, screens, services (flip, charging, fold, sensors, Bluetooth), both packs. The first difference ends the session.
- **Woken too early** ends nothing. The result names the interrupts that may have done it.
- `RETURNED` it came back and both packs charge at the same moment. The line says what was seen and what was not tested · `FAIL` sleep or something after it was wrong · `STOP` ended for another reason, for example no charger, a full pack, or processors that ran for more than half of the time. A phone that did not come back is a `FAIL` in `result`.
- **In every sleep but the first** `kernel.hardlockup_panic` is 0, and then as before. After a restart it is back by itself. Otherwise no setting is touched. Never deep, the sleep targets stay masked.
- **If it stays dark:** power key once, wait a minute, then hold it until oneli restarts.
- Records: `/var/lib/oneli-suspend`, private. The `…-summary.txt` files are without names.
