# Oneli agent rules

Pin Drzet/razr2022_nuc main once, even for Drzet/linux work. Read this file and [NEXT_TASKS](docs/NEXT_TASKS.md) at that SHA. Only that queue assigns work. If idle, stop. Otherwise read your assigned branch’s current handoff. Fetch only relevant sections of [policy](docs/WORKFLOW.md), [status](docs/STATUS.md) or evidence as needed. Skip archives by default.

- Native Linux and Debian. Prefer direct boot on A, keep adapter fallback and leave B alone. Offline tasks grant no device access. Check recovery policy before any hardware task.
- Codex relay (Sol) is sole coordinator and owns main, assignments and acceptance. Coordinator pi advises on blockers, stalls and strategic decisions. See [handover](docs/COORDINATOR_HANDOVER.md).
- Boot owns shared DTS. Kernel code belongs in Drzet/linux. Use assigned paths and base only. Wait for reviewed producer contracts. Recheck main and branch before delivery. Reconcile changes without rewriting history.
- Before implementation check upstream, pending patches, mobile and vendor sources. Pin reuse, licenses, gaps and minimal changes. Check hardware records and newer evidence. Mark assumptions [INFERRED].
- Use GitHub connector and scoped Actions. Reuse identical results. Follow workflow policy for builds and CI changes. Test changed behavior. Skip builds for docs.
- Commit portable inputs, hashes, commands and sanitized evidence. Keep private images, identifiers and proprietary firmware out. Replace the short [handoff](docs/templates/subsystem-handoff.md), link prior evidence and stop.
