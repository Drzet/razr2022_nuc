# Round 18 · Measure the reference loader and assess entry evidence · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main SHA. Verify razr/boot at [8bcc7960](https://github.com/Drzet/razr2022_nuc/blob/8bcc7960e6216ce8c8deb76babfdbd103752d8b4/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Other agents paused.

## Obtain the build-side input for placement review

1. Build the unmodified upstream U-Boot e50b1e8715011def8aff1588081a2649a2c6cd47 qcom_defconfig reference ELF and linker map for offline measurement only. Record toolchain, revision, effective configuration and hashes. Explicitly identify the default board/control tree and distinguish this upstream baseline from an oneli port. No changes to upstream or embedding a payload.
2. Commit a reproducible extraction/check under tests/boot-fit and a compact text measurement record. Use generated config, ELF symbols and map to verify image, relocation records, BSS, early stack/GD/malloc and copy extents relative to entry. State runtime-dependent quantities separately. Check symbol ordering, consistency and missing-input rejection. No assumed physical base. Record any correction to Round 17 and identify what would change in a future port.
3. Separately assess whether existing retained evidence or an existing read-only interface can establish the actual temporary v4 FDT and full initrd bounds before writes without UART. If unavailable, identify the minimum observable evidence and a feasible alternative design or explicit decision point. Do not substitute stock Android indices, a larger synthetic lookup or a generic link map for a matching handoff. No new device requests.
4. Prefer local build. If unavailable, one focused automatic CI job on razr/boot is authorized after cheap checks, with pinned inputs. Retain generated configuration, map, symbol and size reports, logs and hashes. Keep binaries out of git and do not distribute bootable artifacts. Monitor and verify any run. Commit the canonical handoff, report SHA, measurements and decision.

No new firmware extraction or disassembly, kernel build, phone image, loader deployment, device operations, partition changes or boot trial. Stop at offline evidence.
