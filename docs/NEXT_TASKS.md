# Next tasks · Offline preparation for UART diagnostics

16 December 2026. Advisor temporarily coordinates; owner relays assignments. [Previous ramoops queue](https://github.com/Drzet/razr2022_nuc/blob/326e8d82c8943c0bd71cb70b17caf977e7506e4f/docs/NEXT_TASKS.md). [Owner trial report via Claude, pinned note](https://github.com/Drzet/razr2022_nuc/blob/claude/notes/docs/notes/claude-2026-12-16.md). No further speculative DT pruning or ramoops-only handset trials.

## Evidence and baseline

Ramoops producer CI [49674378664](https://github.com/Drzet/razr2022_nuc/actions/runs/49674378664) succeeded; kernel 839fbb81db1098250bc4d43c22cd103a0c754487; candidate artifact 16945375185, QEMU evidence 16944162889. Retain both. Owner separately built and packaged local variants. Claude reports native and minimal-native stock USB return at 28.3 and 28.4 seconds, fallback hang requiring manual reset, no persistent log for any trial or stock-to-stock control. Local variants had mismatched kernel/PID1 releases. Treat reset source, stage reached, log retention and native selection as unresolved. CoreSight hypothesis weakened, not conclusively excluded. Do not treat CI emulation as physical evidence.

## Boot 7 · UART diagnostic preparation

Use an isolated branch and the existing reviewed kernel baseline; retain previous artifacts. Review standard Linux GENI serial console support, existing board DT, resolved configuration and documented console naming. Identify the smallest ordinary kernel logging configuration needed for a supported serial console; verify against source and standard emulation/host build checks, without changing security policy, firmware, bootloader or unrelated hardware drivers. Preserve the existing recovery constraints and provide reproducible build records, exact release/config and retained outputs. Coordinate the release identity with Userspace 5 before any final packaging. Reuse existing evidence and avoid duplicate builds. Physical UART availability and electrical characteristics remain unverified; report limitations. No handset operations.

## Userspace 5 · Release consistency and Debian readiness

Review the reported kernel/PID1 mismatch and document its effect on diagnostic interpretation. Coordinate with Boot 7 on the exact new release and retain a matching ordinary diagnostic userspace build, with offline checks for identity consistency; do not reuse a mismatched executable or invent producer hashes. Preserve the existing capture harness and prior artifacts. Independently continue Debian ARM64 rootfs readiness using standard QEMU tests and existing accepted tooling; report concrete remaining dependencies. No handset operations.

## Claude · Reset evidence review

Review the existing owner trial records and source at the exact tested revisions, insofar as recorded. Distinguish intended Linux reboot, panic behavior, watchdog and unknown reset causes; examine the release mismatch and stock/native fallback behavior as possible confounders. Rank hypotheses by available evidence and identify observations that would discriminate them. Reconcile conclusions with the negative stock log control and minimal-profile result; do not assert an exact reset cause from timing or bootreason alone. Report in claude/notes. No new physical tests, security-policy changes or speculative subsystem disabling.

Other agents standby. Owner performs any later hardware work. UART electrical verification and actual console output remain outstanding. No flashing, slot changes or automatic retries. Retain ordinary development artifacts and exact evidence under WORKFLOW.
