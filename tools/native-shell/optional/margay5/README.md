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

The coordinator releases with the full number of `./check-recipe source`: it alone in `released-build`, `ram NUMBER` in `released-starts`, `recipe NUMBER` in `released-boot_a`, or `recipe NUMBER without-memory`. The number covers the files for the phone too. After a change of those the kernel is not built again.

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

- **In the test it comes last,** after a record of everything else is saved on the phone. Copies may be at most 5 % slower and mobile data has to work.
- **That record is not a pass.** `./run result` takes nothing while the test runs. What it says after that:

| How the trial ended | Result | Installation |
|---|---|---|
| all right, and the owner saw nothing wrong | `PASS` | memory on demand on |
| too slow, a part missing, no data, or the owner saw flicker | `PASS`, memory not | memory on demand off |
| kernel error, modem or flip pack stopped, or the phone restarted | `HOLD` | only when the coordinator has read the log and writes `recipe NUMBER without-memory`. Memory on demand off |
| the modem did not go off cleanly after it, a new kernel error there, or a partition changed | `FAIL` | none |

- `./run install` reads the timer back before it writes `boot_a`. `./run finish` waits until memory does what was chosen, up to 4 minutes.
- `sudo oneli-memory status` · off: `sudo systemctl disable oneli-memory.timer`, then restart · on: `enable`.
- The new clock tables work from the start on, before any release. The test compares every clock with the list that `margay4-paired` had on this phone. A difference, or no answer, stops it at cat5.
- **Not in the script:** `kernel`'s trial with USB asleep (`power/control` of `a600000.usb` on `auto`, only without a cable). By hand, if at all. It touches [#101](https://github.com/Drzet/razr2022_nuc/issues/101) and [#44](https://github.com/Drzet/razr2022_nuc/issues/44).

## Tests without a phone

`test-phone`, `test-run`, `test-build`, `test-memory`, `test-gauge` (with `flip`'s `check-0016`), `test-trees` (needs two device trees). The first ones take a few minutes.
