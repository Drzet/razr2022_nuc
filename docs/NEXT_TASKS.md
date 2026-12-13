# Round 49 · One shared offline integration test

Coordinator owns main. Ordinary project chats own subsystem work. GitHub is the handoff record. No new Work sessions, handset operations, firmware downloads, kernel builds, deployable images or writes to A or B. Read AGENTS.md, STATUS.md, WORKFLOW.md and RECOVERY.md. Preserve [the frozen test contract](https://github.com/Drzet/razr2022_nuc/blob/f9650c4427bb7eed8fc4bce0d8e284d7543edecf/docs/NEXT_TASKS.md). Comparison kernel 87a3382fb72119e68536469e615ea9bc8d94f3e0.

## Producer first

**Boot** on razr/boot at 59acd9465ae8f726a63b11fdea4770ddb6410173. Own tests/boot-single/round49*, narrowly filtered host CI and canonical Boot handoff. Reuse Round 48 readback and the [USB proposal](https://github.com/Drzet/razr2022_nuc/commit/6e0bf288420a49d8fc9f96488dae34538520f342). Integrate the proposed GPIO7 default state in the disposable native projection only. Exercise a single serialized pair through composition and run the USB predicates on the actual resulting tree. Preserve active-low driver ownership, all static coverage, marker provenance and unchanged unrelated graph. Pin inputs and use a thin host adapter if needed. Do not edit the USB branch. Reject missing pin link, wrong owner, disabled provider, lost exclusion and crossed overlay. Do not weaken existing input checks or assume PMIC/firmware decisions.

Publish a sanitized machine-readable fixture summary with the base, overlay and composed hashes, exact marker bytes, controller and reset paths, static coverage and test results. No runtime UDC state inferred from static nodes. Include a clean-host reproduction path for verified extracted DTB and fdtoverlay from PORTABILITY as well as archived CI inputs. No dependence solely on expiring ZIPs. Stop for coordinator review before consumer work.

## Pending producer acceptance

- USB at 6e0bf288420a49d8fc9f96488dae34538520f342 reviews the resulting composed graph only after producer acceptance.
- Userspace at 2566889319cdc2aae021d5fc805ba75c2529321c then tests the exact producer marker bytes and controller identity with its mocked live state. Do not start either consumer against invented outputs.
- Coordinator retains the separate recovery hold. Require a reviewed plan for runtime DDR and secure allocations, loader selection, bootloader return from a hung kernel, rollback and explicit owner approval before any hardware experiment. All other streams paused.
