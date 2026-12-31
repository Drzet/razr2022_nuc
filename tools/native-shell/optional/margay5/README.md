# margay5: modem, mobile data, flip pack, both gauges and memory on demand in one kernel

On `margay4-paired`, which is also the way back. Why and how: [plan](../../../../docs/evidence/cellular-permanent-plan-2026-12-30.md).

| Patches | What | By |
|---|---|---|
| `0013` to `0015` | [gauges](../margay4-gauges/README.md) of both packs | `flip`, `0015` `cellular` |
| `0016` | the flip pack charges without stopping itself, new reader with fewer messages ([#58](https://github.com/Drzet/razr2022_nuc/issues/58)) | `flip` |
| six in [`cellular/`](../cellular) | modem and data path, as in the [data test](../../../../docs/evidence/cellular-data-plan-2026-12-30.md#result) | `cellular` |
| `0017` to `0021` | [memory at the speed that is needed](../../../../docs/evidence/memory-speed-plan-2026-12-30.md) ([#76](https://github.com/Drzet/razr2022_nuc/issues/76)), was `margay6` | `kernel` |

| On cat5, in this folder | |
|---|---|
| `./run build` | only the build |
| `./run ram` | one start from RAM. About 5 minutes at cat5, then unplug and just use the phone, up to 30 minutes, until a message asks for the wall charger. Asks for the APN once |
| `./run result` | after that, cat5 connected again. Asks whether screens, video and cameras were right |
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

## Memory on demand

The kernel starts with memory at full speed and holds it. `oneli-memory release` ends that, only if both monitors, L3, all 57 processor clocks and graphics ask for their speed. `oneli-memory.timer` does it 90 s after every start.

- **In the test it comes last,** after the result for everything else is saved on the phone. Copies may be at most 5 % slower, mobile data has to work, no error in the kernel log.
- **It decides only about itself.** If it fails, or the owner sees flicker, `margay5` is installed with the timer off. `./run install` says and sets it.
- `sudo oneli-memory status` · off: `sudo systemctl disable oneli-memory.timer`, then restart · on: `enable`.
- The new clock tables work from the start on, before any release. A missing clock stops the test at cat5.
- **Not in the script:** `kernel`'s trial with USB asleep (`power/control` of `a600000.usb` on `auto`, only without a cable). By hand, if at all. It touches [#101](https://github.com/Drzet/razr2022_nuc/issues/101) and [#44](https://github.com/Drzet/razr2022_nuc/issues/44).

## Tests without a phone

`test-phone`, `test-run`, `test-build`, `test-memory`, `test-gauge` (with `flip`'s `check-0016`), `test-trees` (needs two device trees). The first ones take a few minutes.
