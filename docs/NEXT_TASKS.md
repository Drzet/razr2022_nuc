# Round 11 · Read-only stock Android identification · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main revision. Verify razr/boot at [e94b64de](https://github.com/Drzet/razr2022_nuc/blob/e94b64dee93f3a6ae4502d1de03ed03b388496f1/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). All other agents paused.

## Deliver one short, tested collection command for the owner

1. Review the [October stock capture](oneli_stock_android14_adb_hardware_capture_2026-10-11.md), existing tools, pinned Qualcomm socinfo sources and Android boot property sources. Identify standard unprivileged shell interfaces for numeric SoC ID and revision, platform type/subtype, PMIC model data and selected DTB/DTBO indices where documented. Prioritize new information beyond known PVT 0xc000 and SM8475. Distinguish documented interfaces from verified accessibility. Do not retry the denied raw DT export.
2. Provide one copyable line for an already authorized stock Android adb shell, clearly label where to run it. Allowlist only relevant fields. No full getprop dump, unique identifiers, raw logs, root, writes or changes to permissions. Distinguish unavailable, denied, empty and numeric zero. Keep returned text short. Reuse an existing helper if suitable. Test the actual command locally with shell fixtures covering these cases, including no leakage of unrelated identifiers. Record syntax, fixture results and limits. Do not claim handset execution.
3. Map each potential result to what it can resolve for the Round 10 tests. Stock selection cannot prove the temporary path. If no useful new field has source support, document that finding and the closest viable alternative from existing evidence instead of issuing speculative commands.

Commit the canonical handoff and any focused helper/tests on razr/boot. Report SHA and the tested line if supported. No agent device access, CI, firmware extraction, further disassembly, kernel/DT changes, repack or boot attempt.
