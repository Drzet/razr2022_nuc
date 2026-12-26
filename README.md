# Linux on the Motorola Razr 2022

Debian 13 with KDE Plasma on a folding phone (`oneli`, Snapdragon 8+ Gen 1), with a kernel close to mainline. Android is gone. Later the board shall become a small desktop PC, a "NUC".

**This is one person's phone and a work in progress.** There is no release and no installer for others. Copying it can make a phone unusable.

## What works

Both screens with touch, folding and rotation · monitor, USB and network over a dock · graphics and video decoding · Wi-Fi, Bluetooth keyboard · loudspeaker, microphones · both rear cameras · fingerprint login.

**Not:** suspend, inner camera, modem and SIM, a limit by case temperature. All parts in one table: [STATUS](docs/STATUS.md).

**Installed now: kernel `margay3`.** The last full state of everything is main at `0ddc7be`.

## The three commands that matter

On cat5, the build PC, with the phone on its USB cable. First `cd ~/oneli/razr2022_nuc/tools/native-shell/optional/margay3`.

| Command | Does |
|---|---|
| `./install-margay3 status` | shows what runs and what is installed. Changes nothing |
| `./install-margay3 back` | the way back to the kernel before, also when nothing starts |
| `./run-margay3 build` | builds the kernel, about 25 minutes, without the phone |

## Where is what

| Place | Content |
|---|---|
| [docs/STATUS.md](docs/STATUS.md) | what works, since when |
| [docs/NEXT_TASKS.md](docs/NEXT_TASKS.md) | open work |
| [docs/RECOVERY.md](docs/RECOVERY.md) | the phone does not start |
| [docs/BUILD.md](docs/BUILD.md) | build, try, install |
| [docs/HARDWARE.md](docs/HARDWARE.md) | chips, pins, voltages, with sources |
| [docs/LESSONS.md](docs/LESSONS.md) | traps, two lines each |
| [docs/NUC.md](docs/NUC.md) | cooling and power without batteries |
| [docs/evidence/](docs/evidence/) | records of open faults |
| [AGENTS.md](AGENTS.md), [CREDITS.md](CREDITS.md) | rules for agents, authors and origins |
| [tools/native-shell/](tools/native-shell/) | kernel patches, recipes, installers. `optional/margay3` is the installed one, older folders are still part of its build |
| [tools/oneli-camera/](tools/oneli-camera/), [oneli-video](tools/oneli-video/), [fingerprint](tools/fingerprint/), [sensors](tools/sensors/), [fold](tools/fold/) | what runs beside the kernel |

The kernel source is in [Drzet/linux](https://github.com/Drzet/linux). Its branch `razr/oneli-dp-boot` is the frozen base of every build: never delete it.
