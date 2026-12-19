# Razr 2022 NUC

Native mainline Linux port for the Motorola Razr 2022 (`oneli`, Snapdragon 8+ Gen 1 / SM8475).

[Current hardware status](docs/HARDWARE_STATUS.md) · [Accepted milestones](docs/STATUS.md) · [USB-only reference](tools/native-shell/README.md)

A docked Debian desktop has been demonstrated on the development handset. The hardware matrix separates handset results from reproducible release evidence. Astra coordinates.

## Start here

Agents start with [rules](AGENTS.md) and [assignments](docs/NEXT_TASKS.md). Read only your assigned handoff and relevant references.

## Reference

- [Resume on a different machine](docs/PORTABILITY.md) · [Stock recovery and native boot assessment](docs/RECOVERY.md)

- [Project status](docs/STATUS.md)
- [Cleanup and retained/retired work](docs/CLEANUP_2026-10-13.md)
- [Repository architecture and integration workflow](docs/WORKFLOW.md)
- [Hardware evidence and subsystem investigations](docs/README.md)
- [Subsystem handoff template](docs/templates/subsystem-handoff.md)

## Repository layout

| Location | Purpose |
| --- | --- |
| `docs/` | Hardware evidence, investigations, decisions and project status |
| `configs/` | Kernel configuration fragments and selected baseline record |
| `scripts/` | Reproducible build and image preparation tooling, once inputs are verified |
| `firmware/` | Firmware inventories, hashes, provenance and extraction notes |
| `tests/` | Validation procedures and recorded build/device results |

Kernel source, drivers, bindings and device trees belong in the [Drzet/linux](https://github.com/Drzet/linux) fork. This repository coordinates that work and records exact inputs and results. Motorola sources remain pinned references.

## Historical hardware evidence

The [hardware audit overview](docs/razr2022_linux_audit_readme_2026-10-11.md) summarises the findings. The [machine-readable hardware database](docs/razr2022_native_linux_hardware_database_2026-10-11.json) contains components, upstream driver mappings, device-tree records, board revisions and source links. The [hardware evidence index](docs/README.md) links dated snapshots and schematic corrections.

The October audit records the original research baseline, not current support or build instructions.
