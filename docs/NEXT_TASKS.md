# Round 50 · Resolve runtime memory and USB reset risks

Coordinator owns main. Ordinary project chats own subsystem work. GitHub is the handoff record. No new Work sessions, handset operations, firmware downloads, kernel builds, deployable images or writes to A or B. Read AGENTS.md, STATUS.md, WORKFLOW.md and RECOVERY.md. Preserve [the frozen test contract](https://github.com/Drzet/razr2022_nuc/blob/f9650c4427bb7eed8fc4bce0d8e284d7543edecf/docs/NEXT_TASKS.md). Comparison kernel 87a3382fb72119e68536469e615ea9bc8d94f3e0.

## Independent evidence assignments

- **Boot** on razr/boot at e9a7ffd3b1218411c50aba01c00b3a393a56c25c. Reconcile the direct native tree against the [PVT3 report](boot/evidence/oneli-stock-composed-pvt3-2026-12-13.json), Round 41 and 46 memory findings and Round 49 projection. Account for all 14 dynamic pools and five placeholders, DDR, RMTFS and firmware fixups. Identify which data must come from the loader, which exclusions can be declared statically and which remain unknown. Give a fail-closed acceptance rule and the smallest new offline test that could change the decision. No invented live values or repeated static coverage tests.
- **USB** on razr/usb at f8eb4567601a09e091950667ee292e748121037b. Resolve the specific pre-probe GPIO7 question from your Round 49 review. Trace cached high and low through initial pinctrl selection, PMIC pin programming, active-low GPIO acquisition, rail votes and reset release. Compare stock semantics with driver expectations. State whether the projected default is justified, needs a source-backed change, or requires external evidence. Identify a focused validation and exact recommendation to Boot. No guessed output levels.
- **Userspace** paused at 41c9fc094e1be3828f0940ff75fde550f348ecc4. Preserve accepted mock contract. All other streams paused.

Review only. Each active chat updates only its canonical handoff with source pins, evidence limits and a decision. No implementation, new builds or repeat fixture runs. Stop for coordinator reconciliation. Hardware hold remains pending loader, runtime memory, recovery and owner approval.
