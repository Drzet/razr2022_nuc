# Oneli agent rules

**Until further notice (from 19 Dec 2026) Claude is the sole coder and coordinator; the OpenAI team agents (Astra and others) are paused (allowance). Branch rules: Claude works on claude/* branches; main changes only by owner-merged PR.**

Pin Drzet/razr2022_nuc main once, even for Drzet/linux work. Read this file and [NEXT_TASKS](docs/NEXT_TASKS.md) at that SHA. Only that queue assigns work. If idle, stop. Otherwise read your assigned branch’s current handoff. Fetch only relevant sections of [policy](docs/WORKFLOW.md), [status](docs/STATUS.md) or evidence as needed. Skip archives by default.

- Native Linux and Debian. Prefer direct boot on A, keep adapter fallback and leave B alone. Offline tasks grant no device access. Verify recovery readiness before handset trials. Partition writes require explicit owner authorization.
- Astra (Coordinator pi) is the sole coordinator and owns main, assignments and acceptance. Sol and Advisor have handed over. See [handover](docs/COORDINATOR_HANDOVER.md).
- Boot owns shared DTS. Kernel code belongs in Drzet/linux. Use assigned paths and base only. Owners review pinned producer contracts directly and continue through integration. Recheck main and branch before delivery. Reconcile changes without rewriting history.
- Before implementation check upstream, pending patches, mobile and vendor sources. Pin reuse, licenses, gaps and minimal changes. Check hardware records and newer evidence. Mark assumptions [INFERRED].
- Use GitHub connector and scoped Actions. Routine compilation and offline packaging are part of assigned work. Reuse recorded validation for unchanged inputs. Test changed behavior. Skip builds for docs.
- Preserve tested binaries and their SHA-256 hashes. Record artifact locations, commands and evidence in the short [handoff](docs/templates/subsystem-handoff.md), link prior evidence and stop.
