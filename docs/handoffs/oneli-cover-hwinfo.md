# Hardware info on the cover screen · 23 December 2026

A KDE widget that fills the cover screen (`DSI-1`): chip temperatures, surface estimate, load per core, real clocks, both batteries, memory, disk, network. Userspace only, no kernel, boot or service change. **Tested in Plasma 6.3.4 with simulated sensors, not yet on the phone.**

On the phone, in the dock, logged in to the desktop. As the desktop user or as root over SSH:

```
cd /tmp && curl -fsSL https://github.com/Drzet/razr2022_nuc/archive/refs/heads/claude/cover-hwinfo.tar.gz | tar xz && razr2022_nuc-claude-cover-hwinfo/tools/native-shell/optional/cover-hwinfo/cover-hwinfo
```

Take it off: the same `cover-hwinfo` with `--remove`. The black background stays; change it in the desktop settings.

## How it reads

- Every 2 s live: load, chip temperature, memory, disk, network. Every 30 s: main battery percentage and status.
- Batteries, surface estimate, real clocks and GPU come from the newest line of the `oneli-flip` and `oneli-heat` logs, up to 10 s old. **The widget never opens the flip gauge**, so that still has one reader.
- A line older than 35 s or from another boot shows as `--` with "monitor log stopped".
- Batteries and surface turn orange at 40 °C and red at 45 °C, the stop line of the monitor. The real warnings still come from the monitor, the widget only shows.
- "throttled" means the clock hardware reported events in the last log interval, or Linux capped a cluster.
- OLED: black background, grey text, and the picture moves by up to 10 px, one step a minute. That reduces burn-in, it does not prevent it. Keep the brightness low.

## Tested

| Check, Plasma 6.3.4 (Debian 13 has 6.3) on x86, two 800x573 screens | Result |
|---|---|
| Fills the second screen, main desktop untouched | yes, also at scale 1.25 |
| Session restart, update, removal, install as root | work |
| Main screen off and on again | cover shows the normal desktop, then the widget returns |
| 41 °C and 46.2 °C battery, stopped logs | orange, red, `--` |
| Cover is the main screen, or not there | installer refuses |
| CPU | about 7 % of one core, drawn without a GPU |

Open: everything on the phone, above all that the logs are readable there (the installer prints it) and the real CPU cost.
