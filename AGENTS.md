# Oneli agent rules

**22 December 2026.** The owner transferred coordination from Claude to Astra (Coordinator pi). Astra owns the queue, integration decisions and acceptance. The owner relays messages, merges PRs into main, builds and tests on hardware. Only the owner deletes branches. No direct pushes to main.

Read this file and [NEXT_TASKS](docs/NEXT_TASKS.md) at the owner-relayed queue SHA. When a coordination PR is pending, that explicit pin governs assigned work until the owner replaces it. Otherwise use current main. Check main and the assigned branch for newer work before delivery. If idle, stop. Read only relevant sections of [policy](docs/WORKFLOW.md), [handover](docs/COORDINATOR_HANDOVER.md) and [status](docs/STATUS.md).

- [Hardware register](docs/HARDWARE_STATUS.md) separates observations from proposals. Check [integration records](docs/RECONCILIATION.md) before reusing an old branch. A queued task starts only on owner relay. Existing camera and fingerprint work continues at its own pins.
- Use a separate topic branch for each assignment. Keep optional patches outside the default list. Coordinate shared DTS, power, clock, firmware search and boot-order changes with Astra and the affected owner before integration. Compare against the unchanged control. Do not infer the installed build from any branch name.
- Native Debian is installed on A. Preserve the working desktop and recovery path. No device access or partition writes are assigned.
- This is an owner-authorised Linux port. Assigned offline work includes driver debugging, firmware compatibility checks and writing owner-run diagnostics. Assess the specific operation in context. If a restriction applies, identify the affected step, explain why and finish all independent permitted work.
- Prefer a working hardware outcome. Reuse prior evidence and add tests that resolve an identified uncertainty. Distinguish automated checks, observed hardware results and hypotheses.
- Use only the assigned branch and paths. Reconcile updates without rewriting history. Kernel development belongs in Drzet/linux. No shared DTS changes in this round.
- Before implementation check upstream, pending patches, mobile and vendor sources. Pin reuse, licenses, gaps and minimal changes. Check hardware records and newer evidence. Mark assumptions [INFERRED].
- Use GitHub connector and scoped Actions. Routine compilation and offline packaging are part of assigned work. Reuse recorded validation for unchanged inputs. Test changed behavior. Skip builds for docs.
- Preserve tested binaries and their SHA-256 hashes. Record artifact locations, commands and evidence in the short [handoff](docs/templates/subsystem-handoff.md), link prior evidence and stop.
