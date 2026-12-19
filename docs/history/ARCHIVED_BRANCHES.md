# Archived branches

**Status: NOT YET ARCHIVED.** Pushing `archive/*` tags was refused (HTTP 403) from the housekeeping session, so no branch was deleted. This is the planned archive list; the owner or a session with tag-push rights should create the tags, then delete the branches. Branch tips remain available at the SHAs below.

Archive: `git tag archive/B <sha> && git push origin archive/B`. Restore after archiving: `git push origin archive/B:refs/heads/B`.

| Branch | Tip | Last commit | Subject |
| --- | --- | --- | --- |
| `claude/abl-sink` | `017fd76` | 2026-12-14 | ABL sink: record static Motorola loader findings (addresses and strings only) |
| `claude/fdt-grammar` | `73f1879` | 2026-12-15 | scripts: sanitized grammar check for saved stock /chosen FDT (PASS/FAIL only) |
| `claude/readback` | `90033cd` | 2026-12-14 | Add no-root bugreport pstore readback tool and proposal (not an assignment) |
| `claude/splash-probe` | `b453e28` | 2026-12-14 | Splash probe doc: observe both screens with the phone open |
| `razr/boot` | `83afd80` | 2026-12-14 | docs: deliver status-profile synthetic binding and exact timing transfer review |
| `razr/boot-chosen-evidence` | `f4ebdaf` | 2026-12-15 | Boot 7: close descriptor-only witness review as no-go |
| `razr/boot-combined-packaging` | `048366c` | 2026-12-15 | Boot: record successful encrypted hosted qualification and owner download/pack instructions |
| `razr/boot-descriptor-packaging` | `ed80968` | 2026-12-15 | Boot: canonical descriptor packaging synthetic verification handoff |
| `razr/boot-descriptor-selector` | `c9e5e51` | 2026-12-15 | Boot: canonical private descriptor selector runner handoff |
| `razr/boot-led-chosen-site` | `976fb0c` | 2026-12-15 | Boot: canonical site-only packaging handoff and passive one-run timing plan |
| `razr/boot-led-indicator` | `484cb0a` | 2026-12-15 | Boot: record exact inline-symbol verifier failure and corrected producer retry |
| `razr/boot-led-status-timing` | `997968b` | 2026-12-15 | Boot: canonical LED status timing preparation, exact consumer delta and passive observation limits |
| `razr/boot-ramoops` | `e4b6e48` | 2026-12-15 | Boot: document obsolete verifier failure, corrected gates and early candidate retention |
| `razr/boot-rng-discard` | `fef39a0` | 2026-12-15 | Boot: finalize accepted RNG512 producer and canonical placement replay / grouped packaging handoff |
| `razr/boot-rng512-combined` | `66b4ffb` | 2026-12-15 | Boot: canonical RNG512 combined packaging handoff and exact owner decryption/assembly commands |
| `razr/boot-tlmm-reservations` | `481fb73` | 2026-12-16 | docs: prepare general-purpose RAM shell packaging scope and growth review |
| `razr/boot-uart-diagnostic` | `7b6e729` | 2026-12-16 | Boot: final qualified UART consumer and controlled clock-power packaging handoff |
| `razr/display-earlycon` | `4909839` | 2026-12-12 | docs(display): review oneli framebuffer handoff and command-mode gates |
| `razr/displayport` | `2f992d1` | 2026-10-17 | docs(dp): close accepted ARM64 validation with exact CI hashes and retire stale Actions hold |
| `razr/gpu` | `dd0eabe` | 2026-10-12 | docs(gpu): record verified combined candidate GPU replay and full module PASS |
| `razr/power` | `a963ed4` | 2026-12-12 | power: resolve USB2 LDO voltage policy and shared BOB floor |
| `razr/usb` | `a3a998a` | 2026-12-13 | docs: publish verified USB PTN3222 reset and GPIO7 milestone |
| `razr/userspace` | `b5b979b` | 2026-12-14 | Userspace: record verified separate N1 fixed-delay control sources, tests and calibration gates |
| `razr/userspace-chosen-discard` | `1740e7c` | 2026-12-15 | Userspace: review branch-aware calibration identifiability and minimum missing witness |
| `razr/userspace-chosen-site` | `daf96a0` | 2026-12-14 | Userspace: record verified reporting-release CHOSEN profile and 41s control |
| `razr/userspace-descriptor-feasibility` | `acb5edd` | 2026-12-15 | Userspace: trace static fork libc dependency and unresolved VBUS declaration |
| `razr/userspace-descriptor-observer` | `97d13bd` | 2026-12-15 | Userspace: record observer offline evidence and separate supervised host preflight |
| `razr/userspace-indicator-milestones` | `5c593df` | 2026-12-15 | Userspace: record exact bound indicator producer and static qualification evidence |
| `razr/userspace-indicator-private-spec` | `221d490` | 2026-12-15 | Userspace: record strict teardown correction and independent host sequence-gap qualification |
| `razr/userspace-led-chosen-site` | `611273f` | 2026-12-15 | Userspace: record exact CHOSEN site profile binding candidate for Sol review |
| `razr/userspace-led-status-timing` | `6c27b01` | 2026-12-15 | Userspace: record exact LED status profile binding candidate for Sol review |
| `razr/userspace-loader-fixup-release` | `f5803dc` | 2026-12-14 | Userspace: record verified loader-fixup release-bound diagnostic and control identities |
| `razr/userspace-native-acm` | `44f6fcd` | 2026-12-16 | Userspace: canonical first native ACM offline PASS, contract and operator session handoff |
| `razr/userspace-native-shell` | `03dcddf` | 2026-12-16 | Owner direction: native shell starts as root; no sudo or privilege drop |
| `razr/userspace-ramoops-capture` | `f040e42` | 2026-12-15 | Userspace: canonical single-trial harness offline PASS and producer standby |
| `razr/userspace-rng512-indicator` | `8a63ce6` | 2026-12-15 | Userspace: record qualified RNG512 combined indicator and owner binding |
| `razr/userspace-rng512-status-timing` | `69be614` | 2026-12-15 | Userspace: record exact RNG512 grouped profile binding candidate for Advisor review |
| `razr/userspace-status-profile` | `d540ac5` | 2026-12-14 | Userspace: record verified status-profile timing table and offline evidence |
| `razr/userspace-tlmm-indicator` | `51e1183` | 2026-12-16 | Userspace: final TLMM release binding, focused PASS and exact ELF equivalence handoff |
| `razr/userspace-uart-readiness` | `e4b3185` | 2026-12-16 | Userspace: final UART combined qualification and retained artifact handoff |
| `razr/userspace-usb-witness-fixture` | `192111b` | 2026-12-15 | Userspace: record mock USB witness lifecycle evidence and real shutdown proof gap |
| `razr/vpu` | `c0a2ae9` | 2026-10-17 | docs: deliver firmware-specific RESUME tests and ARM64 evidence |
| `razr/wireless` | `9b18bef` | 2026-10-17 | docs(wireless): close accepted ARM64 module evidence and pause owner |
| `research/eqs-oneli-audit` | `5d22911` | 2026-10-22 | docs(research): audit Edge 30 Ultra reuse for oneli native Linux |
| `research/oneli-mbm-readonly-20261015` | `0acccb3` | 2026-10-16 | ci(mbm): run local-only PE literal regressions without firmware download |
| `research/recovery-2026-12-12` | `40ccc05` | 2026-12-12 | docs(recovery): index recovered oneli research and reconcile current USB blocker |
