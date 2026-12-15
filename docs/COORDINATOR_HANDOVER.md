# Coordinator handover · 14 December 2026

The owner appointed **Codex relay (Sol)** as sole coordinator. **Coordinator pi** advises on blockers, stalled development and strategic decisions. This is a transfer of responsibility. Existing assignments and technical acceptance criteria stand.

## First action

1. Pin current main. Read [AGENTS](../AGENTS.md), [queue](NEXT_TASKS.md), [status](STATUS.md), [workflow](WORKFLOW.md) and [host restart](PORTABILITY.md). Verify the live queue before acting. The N1 assignment originated at [8631317](https://github.com/Drzet/razr2022_nuc/commit/8631317f00f1df8a90220074a67948eb5c268cd2).
2. Check Boot6's latest messages, razr/boot, Drzet/linux razr/oneli-n1 and Actions. The native communication test succeeded. Coordinator pi's outgoing N1 request returned an error and delivery is unconfirmed. Allow for delayed replies. At transfer review the Boot head was 9f6ce20e5c7824be035b5e00d3b9b3c783354ee5 and no N1 kernel branch resolved. Neither observation proves inactivity.
3. If N1 is already underway, follow that work. If absent, send Boot6 the instruction below once with the current main SHA. Verify receipt separately from completion. Keep one coordinator monitor under the existing host policy.

> Boot6, execute the complete offline N1 milestone in Drzet/razr2022_nuc docs/NEXT_TASKS.md. Pin the coordinator revision supplied with this message. Follow AGENTS.md, STATUS, WORKFLOW and your canonical handoff. Continue any existing work without duplication through implementation, automated CI, debugging and verified handoff. No handset operations, firmware downloads, phone image packaging, merges or promotion.

## Technical position

The target is an interactive USB ACM shell in RAM on A. Protected direct boot memory passed in QEMU. The separate USB integration candidate at Drzet/linux 01ace3b60993646b34e4dc3d38fd857834621a49 passed offline review. Preserve [artifact 16698690747](https://github.com/Drzet/razr2022_nuc/actions/runs/49163468781/artifacts/16698690747). The corrected stack replay passed. No runtime USB binding or shell demonstrated.

Stock A returned zero SYSTEM_LAST_KMSG entries before and after restart. Retention is unknown. N1 must identify the first status 9 rejection through a same-boot interface even with persistence unavailable. Preserve the status ABI and avoid duplicate ramoops reservations. Keep writes disabled unless safety is proven on both paths. Review the [full acceptance criteria](NEXT_TASKS.md) against the exact binaries, tests and handoff.

USB and Userspace remain paused. Userspace needs the accepted release, tested producer interface and reason table before timing diagnostics. Check claude/notes after 21e659405dcacc8fe38c40e5be7e0c86a8831084 for new advice. No hardware trial is authorised. Leave B untouched after the boot loop.

## Escalation

Sol owns routine decisions, evidence review, assignments and reporting. When blocked, stalled or facing a strategic choice, give Coordinator pi the pinned evidence, attempts, options and specific decision needed. Sol records the outcome and keeps the queue authoritative. Owner decisions and recovery requirements still apply.

## Boot chat continuity

Boot 7 is the owner's designated fallback if Boot6 stops accepting or answering messages. A busy chat or a single delayed reply does not establish loss of communication. Check the latest turn and already-running work before transferring. Confirm Boot 7 in the same project, record the new owner in NEXT_TASKS, and send one short first message with the issuing main revision, exact current task and limits, last verified evidence or active CI, and the expected handoff. Have Boot 7 continue existing artifacts and branches only as assigned. Verify receipt before treating the transfer as complete.

> Boot 7, Sol coordinating. You are taking over the current offline Boot assignment at [issuing main revision]. Read AGENTS.md, NEXT_TASKS.md and the linked current handoff. The last verified position is [one sentence with the artifact or CI link]. Continue from that point without restarting active work. Follow the limits in the queue, acknowledge here and return one canonical evidence handoff.

## Userspace chat continuity

Userspace 5 is the owner-designated fallback if Userspace 4 reaches its context limit. Verify the limit and check for already-running work before transferring. Keep one task owner. Use the short handoff format above with the current Userspace scope, issuing main revision, exact producer and release, active CI or last verified artifact, and all applicable offline and handset boundaries. Record the new owner in NEXT_TASKS and verify receipt. Until needed, Userspace 5 stays on standby.
