# Sleep counters and light suspend

For [#139](https://github.com/Drzet/razr2022_nuc/issues/139). What the counters mean and why this way: [audit](../../../../docs/evidence/power-suspend-audit.md). **Nothing here has run on the phone. `suspend-session` is not released.**

| | |
|---|---|
| `power-snapshot` | reads the power counters and compares two readings. Changes nothing |
| `suspend-session` | one session of s2idle with the clock's alarm. Does nothing without a release line |
| `test-power` | both against a made-up phone. No hardware |
| `candidate/` | one patch, only shows two numbers more. In no recipe |

## power-snapshot

```
sudo ./power-snapshot measure 1800 ~/idle
sudo ./power-snapshot compare --public ~/idle/first.json ~/idle/second.json
```

- Two readings and one wait between them. It never reads in between, so it does not keep the phone awake.
- The files are private and stay on the phone. `--public` leaves out names that could be an address or a serial number. Read it before you post it.
- Without `sudo` everything from debugfs is reported as `denied`.
- **Batteries:** minus means the pack gives current. Main and flip are read from their own counters. A total only if both are valid at both ends, without a cable, and from 10 mAh on.
- **It gives no number** if the phone was restarted, a counter went back, or a sleep is longer than the time that passed. A missing or empty file is never a zero.
- It opens only the files in its list. `debug/gpio` and `af00000` are not among them, and the test fails if one is opened.

**For `on-phone`:** the format is `schema` 1: `boot`, `kernel`, `build`, `start`, `end` and `pieces`, each with `is`, `t` and `data`. Tell #139 if a part says `unreadable` on the phone.

## suspend-session

| | |
|---|---|
| `sudo ./suspend-session check` | only reads. What is ready, and the release line |
| `sudo ./suspend-session run` | the whole session, about 5 minutes in stage 1. Asks for the wall charger at the end |
| `sudo ./suspend-session result` | how it ended, also after a restart |

- **Release:** the coordinator puts the line from `check`, with the stage, into `released-session` in this folder. It holds for exactly these two files, this kernel and this stage.
- **It does not start** with another kernel than `margay5`, a cable, the modem on, a running watchdog, a flip pack that charges or has no reading, below 30 %, from 43 °C, if something forbids sleep, or if the last session has no end.
- **The modem:** `margay5` starts it by itself. Before the session, once: `sudo systemctl disable oneli-modem.timer` and restart. Afterwards: `sudo systemctl enable oneli-modem.timer` and restart. Both belong to the release.
- **First the alarm awake.** If it does not fire, there is no sleep.
- **After each sleep** it compares: alarm, time, kernel's counters and log, Wi-Fi, processors, input devices, screens, services, both packs. The first difference ends the session.
- `PASS` all good · `FAIL` sleep or something after it was wrong · `STOP` ended for another reason, for example no charger. A phone that did not come back is a `FAIL` in `result`.
- Never deep. The sleep targets stay masked. Nothing to take back.
- Records: `/var/lib/oneli-suspend`, private. The `…-summary.txt` files are without names.
