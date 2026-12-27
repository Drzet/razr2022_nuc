# Linux on the Motorola Razr 2022

Debian 13 with KDE Plasma running natively on a folding phone: Motorola Razr 2022 (`oneli`, XT2251-1), Snapdragon 8+ Gen 1 (SM8475), with a kernel close to mainline. No Android underneath.

**A work in progress on one phone.** There is no release and no installer. The scripts here are made for that one phone and its build PC, and following them on another phone can make it unusable. What may help you are the kernel patches and the hardware notes.

## What works

| Works | Does not |
|---|---|
| Both screens with touch, folding, rotation | Suspend |
| Monitor, USB 3 and Ethernet over a USB-C dock | Modem, SIM, GPS, NFC |
| Graphics (Adreno 730), video decoding (H.264, HEVC, VP9) | Inner camera |
| Wi-Fi, Bluetooth keyboard | Slowing down by case temperature |
| Loudspeaker, microphones | |
| Both rear cameras, colours and focus unfinished | |
| Fingerprint login, battery and charging | |

Every part with its limits: [STATUS](docs/STATUS.md).

## If you have a similar phone

- [HARDWARE](docs/HARDWARE.md): chips, pins, buses and voltages of this phone, each with its source, and a list of other Linux projects for the same chip.
- [LESSONS](docs/LESSONS.md): what went wrong, what caused it and what helped.
- [Kernel patches](tools/native-shell/patches/), with newer ones in [optional](tools/native-shell/optional/). They apply to one fixed commit, `6ae44419` of [Drzet/linux](https://github.com/Drzet/linux). The same as a branch, one commit for each patch: [`oneli/margay3`](https://github.com/Drzet/linux/tree/oneli/margay3).
- [CREDITS](CREDITS.md): much of this comes from other projects. Who and what is listed there.

There is no licence for the repository as a whole yet. Files with an `SPDX-License-Identifier` line carry that licence.

## More

| | |
|---|---|
| [NEXT_TASKS](docs/NEXT_TASKS.md) | what is being worked on |
| [BUILD](docs/BUILD.md) | how the kernel is built and installed, and the owner's daily commands |
| [RECOVERY](docs/RECOVERY.md) | when the phone does not start |
| [NUC](docs/NUC.md) | the plan behind the name of this repository: the board out of its case, as a small desktop PC |
| [AGENTS](AGENTS.md) | rules for the AI agents that write much of the code. The owner builds, tests and decides |

Installed on the phone now: kernel `margay3`. The last full state of everything before the tidy-up is commit [`0ddc7be`](https://github.com/Drzet/razr2022_nuc/tree/0ddc7bea11debfcbc19d8a4697075128ef4b45fd).
