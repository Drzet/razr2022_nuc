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

**For `on-phone`:** the format is `schema` 3: `boot`, `kernel`, `build`, `start`, `end` and `pieces`, each with `is`, `t` and `data`. Tell #139 if a part says `unreadable` on the phone.

## One quiet window, for `on-phone` after the owner's yes

Reads only: two readings, four hours apart, nothing in between. No setting, no service that stays, no sleep. One folder, `/var/lib/oneli-quiet`, only for root.

1. **Start, once:**

   ```
   sudo sh -ec 'd=/var/lib/oneli-quiet; [ ! -e "$d/1" ] || { echo "STOP: a capture is there already: $d/1"; exit 1; }; mkdir -p -m 700 "$d"; curl -fsSLo "$d/power-snapshot" https://raw.githubusercontent.com/Drzet/razr2022_nuc/2d13fcfb3f6b338f5a1aa6a90ba1fad0a12672e9/tools/native-shell/optional/power-suspend/power-snapshot; echo "ca096b01e00cc37ce053ea05791dbd8aa4192048c0743b28feea593eaff1e2f9  $d/power-snapshot" | sha256sum -c --quiet -; systemd-run --unit=oneli-quiet --collect /usr/bin/python3 -IB "$d/power-snapshot" capture 14400 "$d/1"'
   ```

2. Close the Claude app, Remote Control and SSH. Unplug everything. Lock the phone. The first reading comes when both screens have been dark for a minute. It waits up to 30 minutes for that. The terminal may be closed.
3. **After four and a half hours at the latest, post this:**

   ```
   sudo cat /var/lib/oneli-quiet/1/status /var/lib/oneli-quiet/1/public.txt
   ```

- `status` ends with `DONE, quiet in both readings`, `DONE, NOT QUIET`, or why it failed. Quiet means: `DSI-1` and `DSI-2` were both there and off in the reading itself, and no cable. A missing one is not quiet.
- **Whether a screen was on in between is not known.** The 10 s log knows only the lock, and a locked screen can be lit.
- **The window of 31 December** ended in `FAILED`, because times in microseconds looked like a serial number to the filter. Both readings are good. This prints their public summary, without a new run:

  ```
  sudo sh -ec 'd=/var/lib/oneli-quiet; curl -fsSLo "$d/power-snapshot-2" https://raw.githubusercontent.com/Drzet/razr2022_nuc/2d13fcfb3f6b338f5a1aa6a90ba1fad0a12672e9/tools/native-shell/optional/power-suspend/power-snapshot; echo "ca096b01e00cc37ce053ea05791dbd8aa4192048c0743b28feea593eaff1e2f9  $d/power-snapshot-2" | sha256sum -c --quiet -; /usr/bin/python3 -IB "$d/power-snapshot-2" compare --public "$d/1/first.json" "$d/1/second.json"'
  ```

- Stop it: `sudo systemctl stop oneli-quiet`. Take it away: `sudo rm -r /var/lib/oneli-quiet`, also before another try.
- `public.txt` has no names that identify the phone. The two `.json` files are private and stay there.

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
