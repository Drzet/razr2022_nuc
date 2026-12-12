# Round 14 · Host test of U-Boot device-tree handoff · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main revision. Verify razr/boot at [b6f1f972](https://github.com/Drzet/razr2022_nuc/blob/b6f1f972d823feba3b4bf184e8423e81f4cd265f/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Other agents paused.

## Can upstream code preserve firmware data while selecting a distinct Linux tree?

1. Pin [U-Boot v2025.10](https://github.com/u-boot/u-boot/tree/e50b1e8715011def8aff1588081a2649a2c6cd47). Reuse upstream sandbox/unit tests and host tools first. Identify the actual Snapdragon memory reader, FIT selector, ARM fixups and handoff. Separate paths exercised from source-only or stubbed paths. Do not treat a Python model or manual property copy as upstream success.
2. Commit a reproducible host-only fixture under tests/ with synthetic inputs. Label firmware and Linux trees differently. Include two discontiguous RAM banks, a firmware-only reservation, a no-map region, chosen markers/references, a vendor prefix and FIT with distinct inner initrd. Use actual upstream routines where feasible. Record how the FIT is located versus any supplied offset. Inspect the final tree that would be passed to Linux.
3. Check Linux identity and devices, both banks without filling holes, exclusions before allocation and at handoff, valid chosen references, and exact inner initrd bounds. Include negative controls for missing FIT, lost reservation, zero banks and stale outer bounds. Distinguish failures caught by the test from those rejected by upstream. If blocked, identify the first missing operation and smallest reusable adaptation. Do not implement a loader port.
4. Run locally if possible. If source or host build dependencies are inaccessible locally, one focused automatic host-only CI job on razr/boot is authorized after cheap checks, with pinned inputs and concise retained test results. No target build. Record revisions, commands, results, limitations and decision in the canonical handoff. Report commit SHA and any run link.

No stock firmware extraction, new disassembly, kernel/phone image build, device operations, partition changes or boot attempt. Host success cannot establish Motorola entry or hardware support.
