# margay5: modem, mobile data, flip pack and both gauges in one kernel

`margay4-paired`, the [gauges](../margay4-gauges/README.md), and the modem of the [data test](../../../../docs/evidence/cellular-data-plan-2026-12-30.md#result). Why and how: [plan](../../../../docs/evidence/cellular-permanent-plan-2026-12-30.md). Way back: `margay4-paired`.

| On cat5, in this folder | |
|---|---|
| `./run build` | only the build |
| `./run ram` | one start from RAM. About 5 minutes at cat5, then it says when to unplug. Asks for the APN once |
| `./run result` | after that, cat5 connected again |
| `./run install`, `finish` | writes `boot_a`, checks it. Only after a pass and a release |
| `./run back` | from any of these steps |

The coordinator releases with the full number of `./check-recipe source`: it alone in `released-build`, `ram NUMBER` in `released-starts`, `recipe NUMBER` in `released-boot_a`. The number covers the files for the phone too. After a change of those the kernel is not built again.

## On the phone

| | |
|---|---|
| Mobile data | KDE's network menu. Off after the installation |
| `oneli-modem status` | is the modem on, and if not, why |
| `sudo oneli-esim list`, `add`, `use N`, `delete N` | plans. `delete` tells the operator and needs Wi-Fi |

- `oneli-modem.timer` starts the modem 30 s after the start, so it never holds up Debian. `oneli-nfc`, `oneli-tqftpserv` and `oneli-rmtfs` come before it, `ModemManager` after it and goes with it.
- **It starts once.** After 43 °C, a crash or a stop the modem stays off until the phone restarts.
- **Every start begins with the same copies.** What the modem learns is forgotten, the phone's own partitions stay closed.
- All of it asks for the modem's node in the device tree. In `margay4-paired` nothing of it runs.

## Tests without a phone

`test-phone`, `test-run`, `test-build`, `test-gauge`. The first ones take a few minutes.
