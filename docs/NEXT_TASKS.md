# Next tasks · Owner-local clock/power diagnostic comparison

16 December 2026. Advisor temporarily coordinates; owner relays assignments and performs local assembly and handset work. [Prior queue](https://github.com/Drzet/razr2022_nuc/blob/71137374efadbb00995dedddbf5c341ca5cb1b36/docs/NEXT_TASKS.md). Apply the streamlined diagnostic process in WORKFLOW, including standing category 2 RAM-only approval. No extra per-trial approval cycle.

## Accepted offline deliveries

- Kernel 839fbb81db1098250bc4d43c22cd103a0c754487, release 7.3.0-rc6-uartdiag-g839fbb81db10, producer 16952163525, CI 49692178480 SUCCESS.
- [Userspace final handoff e4b3185c](https://github.com/Drzet/razr2022_nuc/blob/e4b3185cc62f7d9a2b0fa952572818236bd148a0/docs/handoffs/2026-10-11-userspace-debian.md): CI 49823511930 SUCCESS; artifact 17012731971, ZIP SHA256 0b945fe72988a7c83bde8d03f5c03da101d88cffb8f08806990ff773f6dcfd10. Accept the exact binding digest 102ecfc5784f450f144bdb5b2881b8b6a7900acef2b5a63f28e0d7f04cc5e509 for offline assembly. Reject superseded 17012736653. Matching release and module identities, unchanged diagnostic behavior.
- [Boot final handoff 7b6e7295](https://github.com/Drzet/razr2022_nuc/blob/7b6e7295aff6ec91c5ced65dc491f4b3f53c7e73/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md): tested packaging source cc05fd00ce774f699ba69ba1dfc329991ed5d2d5, CI 49833767983 SUCCESS. Actual producer/consumer archive checks and synthetic assembly/readback passed. No actual handset image assembled in CI. Acceptance is offline only, not evidence of native boot.
- [Claude corrected note ea5ee1f](https://github.com/Drzet/razr2022_nuc/blob/ea5ee1f9e82d578d26c7c9d75e102aa983073b13/docs/notes/claude-2026-12-16-c.md) and Boot audit 49820535638: CMA_AREAS=20 versus 14 modelled reusable pools; no CMA change. RPMh and ICC full synchronization unlikely under default strict dependency links, not measured at runtime. Unused-clock and power-domain sweeps remain plausible, timing uncertain.
- Debian generic ARM64 recovery CI 49692145136 SUCCESS, artifact 16951202815. Retain; not native handset boot evidence.

## Immediate owner-local milestone

Use Boot's final handoff for ordinary local assembly and saved-image verification of the release-matched base and the separate clock/power comparison. Preserve the base and keep serial diagnostic changes separate. No new build needed. Retain exact image identity and local verification evidence. One ordinary reboot timing control per session. Observe the next RAM-only diagnostic under existing stock A/recovery readiness and physical safety conditions. Record LED observations, host USB/journal timing, actual return mode and stock boot completion. Do not infer an exact reset cause from silence or timing alone; actual boot argument delivery remains unverified. No automatic retries, partition writes or slot changes. Standing owner approval applies without a further approval message.

## Agent dispositions

Boot 7: packaging complete, standby for owner-local assembly troubleshooting or new trial evidence; do not rebuild or repeat completed checks.

Userspace 5: qualification complete, standby. The old strict single-trial harness remains closed; it is not a prerequisite for ordinary owner-run passive observation. No repeat qualification or new executable unless actual inputs change. Retain Debian rootfs.

Claude: standby for interpretation of the next recorded result. No further speculative subsystem pruning or ramoops-only trials.

All other agents standby. Supported UART diagnostics remain a separate option; electrical verification and actual console availability unresolved.
