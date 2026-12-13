# Round 49 · One shared offline integration test

Coordinator owns main. Ordinary project chats own subsystem work. GitHub is the handoff record. No new Work sessions, handset operations, firmware downloads, kernel builds, deployable images or writes to A or B. Read AGENTS.md, STATUS.md, WORKFLOW.md and RECOVERY.md. Preserve [the frozen test contract](https://github.com/Drzet/razr2022_nuc/blob/f9650c4427bb7eed8fc4bce0d8e284d7543edecf/docs/NEXT_TASKS.md). Comparison kernel 87a3382fb72119e68536469e615ea9bc8d94f3e0.

## Round 49 consumer phase

Boot producer accepted. Boot paused. Use [producer summary](https://github.com/Drzet/razr2022_nuc/blob/e9a7ffd3b1218411c50aba01c00b3a393a56c25c/tests/boot-single/round49-summary.json) at e9a7ffd3b1218411c50aba01c00b3a393a56c25c, exact SHA-256 2a0ba9558018ec4ca96f73e8780b095c271d95b109a433bba7030c11f2ba0767. Verify before consumption. Both reviews are independent against this fixed input. Preserve the existing suites. Do not repeat producer builds or infer any hardware state.

- **USB** on razr/usb at 6e0bf288420a49d8fc9f96488dae34538520f342. Review the composed graph evidence, producer test source at 5c5d07ef677c5c1327937346a9c6edac78f343c2 and reset predicate coverage against the proposed DTS change. Identify omissions or false positives and the smallest justified next gate. Review only, no fixture reruns. Update only the canonical USB handoff.
- **Userspace** on razr/userspace at 2566889319cdc2aae021d5fc805ba75c2529321c. Implement a focused host regression reading the exact pinned summary, decoding both marker properties and controller identity into the Round 48 mock. Keep live observations separate and explicitly simulated. Reject malformed or mismatched evidence and never promote static data alone to runtime readiness. Own tests/userspace/round49*, narrowly filtered host CI if needed and canonical handoff.

Record exact sources, checks and limitations. Stop at verified branch delivery for coordinator review. No runtime work. Coordinator retains the separate recovery hold. Require a reviewed plan for runtime DDR and secure allocations, loader selection, bootloader return from a hung kernel, rollback and explicit owner approval before any hardware experiment. All other streams paused.
