# Permanent kernel with mobile data: plan, 30 December 2026

**Goal:** one installed kernel with modem, flip pack and battery gauges. Mobile data is switched on and off in KDE's network menu. Way back: `margay4-paired`, which stays as it is. **Nothing here is released.** Proven so far, in a start from RAM: [data over 4G and 5G](cellular-data-plan-2026-12-30.md#result).

## The kernel

Proposed name **`margay5`**: `margay4-paired`, the two [gauge patches](../../tools/native-shell/optional/margay4-gauges/README.md) of PR 124, one small patch for the gauge (remaining charge a few percent above full becomes full, `coordinator` in PR 124), and the six patches of [`cellular/`](../../tools/native-shell/optional/cellular).

| Checked offline | |
|---|---|
| 127 patches, without the small one, on a clean tree | apply. The gauge drivers, `oneli_flip`, IPA and device tree compile without a warning (clang) |
| Device tree | byte for byte the one of the data test |
| Pins | none shared: flip pack 8, 9, 51 and three of the PMIC, NFC chip 32 to 35, 45, 46 |

**Never tried: modem and `oneli_flip` at the same time.** In the data test the flip pack was off. On a wall charger `oneli_flip` takes processor core 1 away for its watchdog, with the modem running that is new too.

## What starts by itself

| Service | What it does | From |
|---|---|---|
| `oneli-nfc` | power for the NFC chip, before the modem | `nfc-power`, as in the test |
| `rmtfs`, `tqftpserv` | work on copies. **The phone's own partitions stay closed** | as in the test |
| `oneli-modem` | IPA, modem, activates the SIM. Radio stays off. Stops the modem before every shutdown | the tested parts of `phone`, `diting` does the same with a service |
| `ModemManager`, `NetworkManager` | Debian's own, after `oneli-modem`. The connection with the APN is saved | Debian |
| KDE's network menu | switch for mobile data, remembered over restarts. Wi-Fi and Ethernet go first | Debian |

- **Mobile data is off after the installation**, the owner switches it on. A small data plan is not used up by updates that way.
- **Heat:** at 43 °C in either battery, or without a reading for a minute, radio off, then modem off until the next start.
- **Known risk:** ModemManager 1.25.95 can crash when it sets up the data link again. `diting` carries the upstream repair `9317cbc4`. Whether Debian's version has the fault is open. The start from RAM tests it with KDE's switch. If it crashes, the repair is ready.
- **A crashed modem stays off**, the rest goes on. Restarting it by itself is a later step.
- **A failed modem never holds up the start** of Debian or of the flip pack.
- **Profiles:** one command, `oneli-esim list`, `add` or `use`. `add` asks for the code without showing it. It replaces the wrapper around `lpac` on the phone.
- **Flip pack:** its two services ask for the exact name `margay4-paired`. They get a condition that fits both kernels: the flip node in the device tree. The modem's services ask for the IPA node, so nothing of them runs in `margay4-paired`. The next kernel then needs no new copies.

## One start from RAM, then the installation

Everything in one start, about 20 minutes, most of it without the owner. The report is saved on the phone, as with `margay4-paired`.

1. **On cat5:** all services are up without help. Mobile data on in KDE, 10 MB, off and on again.
2. **Gauges:** full charge of both packs, remaining charge of the flip pack, what KDE shows.
3. **On battery:** the flip pack connects by itself while data runs.
4. **On the wall charger:** the flip pack charges, core 1 is taken, 10 MB again.
5. **End:** modem off cleanly, partitions unchanged, no error in the kernel log.

If all five pass, `install` writes `boot_a` after a release, and the same services are checked once more after the restart. Drain over hours, radio on and off, is measured in daily use, not in a session.

## Steps

1. **Offline, one PR (`cellular`):** recipe, services, `oneli-esim`, `run` with `build`, `ram`, `result`, `install`, `back`, tests with stand-ins. Also the false stop at `ramoops:`.
2. Build on cat5. 3. The one start. 4. Installation.

**Not in it:** calls, text messages (not tried, the plan has data only), GPS, suspend, the patch for [#101](https://github.com/Drzet/razr2022_nuc/issues/101).

## All in one, 31 December

The owner wants one build, one start, one installation. **Recipe `f92f7466374d`** replaces `ee8da55441f7`, which was never built. New: `flip`'s `0016` with his reader, `kernel`'s five patches and service (`margay6` is gone, its parts are `0017` to `0021`).

**The one start now:** at cat5 as before, plus all processor clocks. Unplug, data off, up to 30 minutes until the flip pack connects, then 10 MB. Wall charger, 10 MB while it charges. **A record is saved, it is not a pass yet.** Then the memory: copy speed, release, copy speed, 10 MB, status. Then the modem's clean end, the partitions and the kernel log once more. Only that makes it a pass. Screens, video and cameras are the owner's.

| If | then |
|---|---|
| the memory part is slow or incomplete | pass, installation with the memory's timer off |
| kernel error, stopped modem or flip pack fault in the memory part, or the phone restarts there | `HOLD`: `margay4-paired` checks the partitions after a restart, the coordinator reads the log and decides |
| the modem does not stop, a new kernel error while it does, the phone stops there, or a partition changed | no result, whatever passed before |
| the flip pack disconnects during a download | up to three tries within the 30 minutes |

**Tested offline:** 134 patches on a clean tree, 50 pinned sources, the changed drivers compile without a warning (clang), the kernel's own code accepts the joined tree. The device tree check takes the memory part out, compares the rest with the data test, then checks the memory part: eleven wrong trees noticed. 214 cases with stand-ins, `flip`'s battery model, `kernel`'s service test. **Not tested:** a whole kernel, and all of it together on the phone.

## Step 1, written on 30 December

**Recipe `ee8da55441f7`** in [`margay5/`](../../tools/native-shell/optional/margay5/README.md). `coordinator` agreed to the name, and that `cellular` changes the flip pack's two services and writes the small gauge patch.

| Differs from the plan above | Why |
|---|---|
| The flip pack's services look for the driver, not for the node | the driver is what they need, and `margay4` has none |
| `oneli-esim delete` and `tell` | the owner moves plans between phones |
| Unplugging and the charger: messages on the phone's screen | cat5 is not connected then |
| No window for the eSIM yet | see below, it comes after the installation |
| The start also checks that the start request for full memory speed is still there | IPA is a new user of the memory path ([plan](memory-speed-plan-2026-12-30.md)) |

**The window, [`lpa-gtk`](https://codeberg.org/lucaweiss/lpa-gtk):** source read, `35e272af3840`, version 0.4, GPL-3.0-only, from an archive that the owner attached. Not built or started. **It can be used, with a small part of ours between it and `lpac`.** It comes after the installation of `margay5`.

| Question | Answer from the source |
|---|---|
| Debian 13? | not as a package, only in testing. From source: libadwaita 1.7 or newer, GTK4, Python 3.12 or newer. To build: meson and blueprint-compiler. Whether Debian 13's versions are enough, `apt` on the phone has to say |
| Root? | the window itself asks for none. It runs whatever `lpac` is first in its path. ModemManager's rest and the card switching do need root, so **only our part runs as root** |
| Does the modem take the new card? | **no.** It only calls `lpac profile enable`. Our part has to do the rest, as `oneli-esim` does |
| Does "delete" tell the operator? | yes, by itself: it sends all waiting notifications each time the list is shown, with internet. It asks before deleting |
| Codes or card numbers in a log? | **yes.** The code is an argument of `lpac`, so the process list shows it. Card numbers are arguments too, and are printed, on a desktop that means the user's journal |

- **Our part:** a stand-in called `lpac`, only in the window's path, that hands a short list of allowed commands to a root helper. Slot 2 only, the 255, code over a pipe. For the code a small patch in `src/esim.py` is needed. The window's printed output goes nowhere.
- **Do not preset `LPAC_APDU_QMI_UIM_SLOT` for the window:** it does not overwrite it, and then shows the same chip as slot 1 and slot 2.
- **What stays missing:** no confirmation codes, no APN. If switching or deleting fails, the window does not say so. It stands still while a plan is switched, with our part perhaps for a minute. `oneli-esim` can do all of that.

**Tested offline:** 128 patches on a clean tree, all changed drivers and the device tree compile without a warning (clang), the tree is the one of the data test byte for byte, the flip driver's own battery model with the gauge patch, the units as systemd reads them, 148 cases with stand-ins. **Not tested:** a whole kernel, modem and `oneli_flip` together, KDE's switch, `profile delete` on this chip.
