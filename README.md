# Razr 2022 NUC

**Native mainline Linux port for the Motorola Razr 2022 (`oneli`, Snapdragon 8+ Gen 1 / SM8475).**

**Lab status · 22 December 2026.** Debian 13 runs KDE Plasma with GPU acceleration at 2560×1440 over a USB-C dock. Internal 5 GHz Wi-Fi, dock Ethernet and a Bluetooth keyboard worked together on the development handset. [Hardware results and limitations](docs/STATUS.md).

**Lab build.** Cold starts can loop even without the dock. The [owner evidence check](docs/handoffs/oneli-cold-start-prep-2026-12-22.md#1-evidence) comes first. End active USB network sessions before disconnecting the lab PC and docking. [Dock reliability investigation](docs/NEXT_TASKS.md).

## Start here

- [Hardware register](docs/HARDWARE_STATUS.md) · [Branch and PR disposition](docs/RECONCILIATION.md) · [Coordinator handover](docs/COORDINATOR_HANDOVER.md)

- [Current status](docs/STATUS.md) · [Next tasks](docs/NEXT_TASKS.md) · [Agent rules](AGENTS.md)
- Build: `bash tools/native-shell/build-combined.sh` (see [tools/native-shell/](tools/native-shell/))
- [Engineering notes](docs/notes/)
- [Old rounds, reviews and previous status](docs/history/)
- [Recovery](docs/RECOVERY.md) · [Resume on a different machine](docs/PORTABILITY.md) · [Workflow](docs/WORKFLOW.md) · [Hardware evidence index](docs/README.md)

## Repository layout

| Location | Purpose |
| --- | --- |
| `docs/` | Hardware evidence, investigations, decisions and project status |
| `configs/` | Kernel configuration fragments and selected baseline record |
| `scripts/` | Reproducible build and image preparation tooling, once inputs are verified |
| `firmware/` | Firmware inventories, hashes, provenance and extraction notes |
| `tests/` | Validation procedures and recorded build/device results |

Kernel source, drivers, bindings and device trees belong in the [Drzet/linux](https://github.com/Drzet/linux) fork. This repository coordinates that work and records exact inputs and results. Motorola sources remain pinned references.

## Evidence baseline

The [hardware audit overview](docs/razr2022_linux_audit_readme_2026-10-11.md) summarises the findings. The [machine-readable hardware database](docs/razr2022_native_linux_hardware_database_2026-10-11.json) contains components, upstream driver mappings, device-tree records, board revisions and source links. [Focused investigations](docs/README.md#focused-investigations) may contain newer findings awaiting reconciliation into that database.

The October inventory is historical. Use [current status](docs/STATUS.md) for handset results and [next tasks](docs/NEXT_TASKS.md) for release priorities.
