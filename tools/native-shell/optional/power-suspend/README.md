# Sleep counters and light suspend

For [#139](https://github.com/Drzet/razr2022_nuc/issues/139). What the counters mean and why this way: [audit](../../../../docs/evidence/power-suspend-audit.md). **Nothing here has run on the phone. `suspend-session` is not released.**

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

**For `on-phone`:** the format is `schema` 2: `boot`, `kernel`, `build`, `start`, `end` and `pieces`, each with `is`, `t` and `data`. Tell #139 if a part says `unreadable` on the phone.

## suspend-session

| | |
|---|---|
| `sudo ./suspend-session check` | only reads. What is ready, and the release line |
| `sudo ./suspend-session run` | the whole session, about 5 minutes in stage 1. Asks for the wall charger at the end |
| `sudo ./suspend-session result` | how it ended, also after a restart |

- **Release:** the coordinator puts the line from `check`, with the stage, into `released-session` in this folder. It holds for exactly these two files, this kernel and this stage.
- **It does not start** with another kernel than `margay5`, a cable, the modem on, a running watchdog, a flip pack that charges, any missing value of either pack, below 30 %, from 43 °C, if something forbids sleep, if the battery monitor does not run, or if the last session has no end. **All of it is checked again directly before each sleep**, and if that takes longer than 10 s there is no sleep.
- **The modem:** `margay5` starts it by itself. Before the session, once: `sudo systemctl disable oneli-modem.timer` and restart. Afterwards: `sudo systemctl enable oneli-modem.timer` and restart. Both belong to the release.
- **The alarm:** tried awake first. It is set only if the clock has none, last of all before the sleep, and cleared only if it still reads the same, also after Ctrl-C in the middle. That is no lock: another program can change it in the moment between the look and the clearing, or between the look and the sleep. An alarm that a program sets through the kernel's own timers is not visible here. It would show as an early wake.
- **After each sleep** it compares: alarm, time, kernel's counters and log, Wi-Fi with an answer from the router, processors, input devices, screens, services, both packs. The first difference ends the session.
- `RETURNED` it came back and both packs charge **at the same moment**, looked at once more after your answer about the picture. **Not "all good":** the line names the share of time the processors stopped, what the owner saw, and what was not tested · `FAIL` sleep or something after it was wrong · `STOP` ended for another reason, for example no charger, a pack that is full or off, or processors that ran for more than half of the time. A phone that did not come back is a `FAIL` in `result`.
- Never deep. The sleep targets stay masked. Nothing to take back.
- Records: `/var/lib/oneli-suspend`, private. The `…-summary.txt` files are without names.
