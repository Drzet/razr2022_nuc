# Round 12 · Can the measured oneli use a standalone Linux tree? · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main revision. Verify razr/boot at [b127ed69](https://github.com/Drzet/razr2022_nuc/blob/b127ed69925a6259c4d32f64e4704f17e2ce3559/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Other agents paused.

1. Correct scripts/oneli-stock-id.sh and canonical handoff for the observed interactive r alias collision. Test the actual pasted line with that alias enabled. No further owner capture requested.
2. Use the Round 11 live measurements, original Round 10 fixtures and existing pinned stock metadata. Add a separate observed-input test. Keep index correspondence distinct from binary identity. Verify which fields can actually be compared, including PMIC model encoding and the distinction between platform subtype and chip subtype. An absent OEM field is unknown.
3. Resolve the specific remaining compatibility question from retained evidence and published board sources. How many PMIC model positions does the full-match predicate evaluate for this format, what happens to unpopulated positions, and is there evidence for every required value in the correct order? Test partial and missing data without inventing entries. Distinguish an impossible match from an unverified one. No guessed IDs, blanket zero padding or stock overlay application.
4. Give a go/no-go for an offline standalone DT prototype. If blocked, identify one documented alternative used by a comparable mainline Linux port that preserves its own board tree and state the oneli-specific dependency. Reuse earlier audits. No repeat broad survey or repeat request for inaccessible properties.

Commit focused tests, collector correction and canonical handoff. Report SHA, results and decision. No new firmware extraction, disassembly, CI, device commands, DT changes, image build or handset trial.
