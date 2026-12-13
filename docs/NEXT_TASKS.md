# Round 51 · Test early memory reservation order

Coordinator owns main. Ordinary project chats own subsystem work. GitHub is the handoff record. No new Work sessions, handset operations, firmware downloads, kernel builds, deployable images or writes to A or B. Read AGENTS.md, STATUS.md, WORKFLOW.md and RECOVERY.md. Preserve [the frozen test contract](https://github.com/Drzet/razr2022_nuc/blob/f9650c4427bb7eed8fc4bce0d8e284d7543edecf/docs/NEXT_TASKS.md). Comparison kernel 87a3382fb72119e68536469e615ea9bc8d94f3e0.

## Boot only · offline differential

Boot on razr/boot at 75f90670b22009c93941127dfbfcb87f3760a13a. Follow the [Round 50 proposal](https://github.com/Drzet/razr2022_nuc/commit/75f90670b22009c93941127dfbfcb87f3760a13a). Reuse the pinned kernel memblock host simulator, prior bounded fixtures and PVT3 metadata. Compare actual ordering against reserving an otherwise uncovered header-only span before allocation. Include an intentionally competing range, no-fit rejection and an alternate-fit positive control covering all 14 pool constraints and order. Record allocator traces and check every span. Separate modeled setup from actual OF/CMA execution. Report the precise limitation if faithful reproduction is infeasible. Do not infer live ownership or silently assume success on allocation failure.

Own tests/boot-single/round51*, a narrowly filtered host CI workflow if necessary and the canonical Boot handoff. No kernel changes, new kernel builds, firmware downloads, old suite reruns or device work. Record exact tested SHA, source pins, portable commands, outcomes and remaining limits. Stop after the verified handoff or a precise blocker.

USB paused at 9186798746d5cc8c895fca7280a26dd2ee4af20e pending external reset evidence. Userspace paused at 41c9fc094e1be3828f0940ff75fde550f348ecc4. Coordinator retains the hardware hold including actual loader fixups, DDR and secure ownership, rollback and recovery. No review or test authorizes a handset operation.
