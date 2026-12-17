# External DisplayPort over USB-C · active assignments

17 December 2026. **Astra (Coordinator pi) coordinates.** The owner prioritised USB-C DisplayPort Alt Mode and subsequent hardware acceleration. Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and the [shared integration and test plan](DP_ALT_MODE.md) at the same main commit. This queue supersedes [the shell queue](https://github.com/Drzet/razr2022_nuc/blob/fd4ad25e1f66ee9a784b740c73ea189daea2611e/docs/NEXT_TASKS.md). Preserve existing deliveries and reuse the [working RAM shell](NATIVE_SHELL.md). No duplicate shell milestone.

## Delivery model

Start the five parallel workstreams below. Each agent owns research, code, applicable build and tests, failure diagnosis, fixes and verified handoff. No coordinator checkpoint between these steps. Publish a stable interface and pinned commits as soon as available so consumers can proceed. Review each other's interfaces directly through GitHub. Continue independent work during dependencies. Report once at completion or on a concrete blocker requiring a decision. Include the failed check, evidence and smallest decision required.

Read the prior handoff linked below, then use fresh branches in Drzet/razr2022_nuc from this queue commit and, for kernel changes, the same branch name in Drzet/linux from `c16cf8c8efab18142f931a9f703bf5281098691a`. If a branch exists, inspect its head and resume without rewriting history. Use the names below. Each owner writes `docs/handoffs/dp-<role>.md` using the branch suffix as role plus role-specific tooling/tests and scoped CI. Pin source/config, changes, artifacts, evidence, limitations and exact integration instructions. Boot alone edits the shared Oneli DTS and assembles the kernel candidate. Other owners provide tested isolated DTS fragments or patches for Boot. No agent edits main.

## 1. USB 3 · Type-C negotiation and dock data · `razr/oneli-dp-usb`

Own PMIC GLINK, UCSI, orientation, PS5169, HPD notification routing and USB data-role coexistence. Reuse [USB handoff](https://github.com/Drzet/razr2022_nuc/tree/a3a998adc35dd7cbfe5bcca1c1f4d9c8acda4d8e/docs/handoffs), [PS5169 source](https://github.com/Drzet/linux/tree/57d4d32b614cf23c2d9f60cdb06daa30870d7b61) and Claude's GLINK/dual-role work. Resolve provider and module ordering, the actual firmware notification format, data vs power roles, mux state and pin assignment. Check how the exact kernel propagates HPD level and IRQ. Preserve the proven USB2 peripheral path. Support powered-dock USB2 host and Ethernet where supported. Document loss and recovery of ACM when roles change. Do not require USB3 for first video.

Deliver the smallest driver/config delta, connector fragment, dependency order, observable events and tested attach, detach, flip, replug, DP entry/exit, HPD, failure rollback and USB-only cases. Keep unsupported cases explicit. No forced VBUS or assumption of charging.

## 2. DisplayPort · AUX and lane switching · `razr/oneli-dp-aux`

Reuse the [accepted AUX work](https://github.com/Drzet/razr2022_nuc/blob/2f992d150b5c13b5f98c59e4b7fb9ee802ed918d/docs/handoffs/2026-10-11-displayport-oneli.md) and [kernel candidate](https://github.com/Drzet/linux/tree/d28598f544682eed5997ac9d57d423e9a5031624). Compare the proven base before importing only missing functional changes. Own the SBU mux driver/binding and board fragment, independent of the PS5169 driver. Confirm the power dependency against [Power evidence](https://github.com/Drzet/razr2022_nuc/tree/a963ed4077cac414651e417e76a4a578f2850a02/docs/handoffs). Review polarity, disable-before-switch, orientation and safe detach, shared votes and failure unwind. Exercise production paths, schema fixtures and ARM64 linkage for changed inputs. Provide exact AUX routing and expected DPCD/EDID observations to Display and Boot. Flag unresolved board population separately.

## 3. Display 3 · External scanout · `razr/oneli-dp-display`

Own MSM DRM/KMS, MDSS/DPU, DP0, DP side of the QMP combo PHY and display clocks, resets, interconnect, power domains and IOMMU dependencies. Start with the pinned SM8450/SM8475 sources and [prior display handoff](https://github.com/Drzet/razr2022_nuc/tree/4909839c7d2069d0a5c0844c610de6e84174f98a/docs/handoffs). Compare relevant upstream and community SM8475 work. Coordinate the PHY endpoints with USB. Resolve the smallest bootable external-only display stack, including dependencies that can defer the DRM master. Keep internal DSI, splash console and GPU rendering outside the first-video dependency chain. Verify this split against actual driver binding.

Deliver tested source/config and board fragment, modeset and link-training diagnostics, schema/compile evidence and a mapping from missing connector, absent HPD, AUX failure, link-training failure and failed scanout to distinguishable observations. Preserve driver defaults unless a measured or source-backed issue requires a change.

## 4. Userspace 5 · Display and dock toolkit · `razr/oneli-dp-userspace`

Reuse [existing shell work](https://github.com/Drzet/razr2022_nuc/tree/03dcddf972a6e9e1c97abfc30c6e281d016811d3) and the imported ACM reference. Finish only missing qualification and build one usable ARM64 RAM toolkit. Include a root shell, libdrm modetest or equivalent, EDID decoding, DRM connector/mode and Type-C/USB state capture, kernel log collection, network-interface evidence and a CPU-rendered test pattern. Support a connected sink's advertised mode and a bounded unattended sequence that survives ACM loss during the dock swap. Resolve how the operator sees or retrieves results after reconnect without persistent storage or assuming SSH. Preserve operator exit and independent recovery deadline. Keep network services opt-in.

Deliver retained binaries, licences, archive layout and size, hashes, module needs, launch/cleanup protocol and synthetic plus ARM64 tests for missing sink, invalid EDID, disconnect, reconnect, timeout and operator exit. Provide the stable archive contract early. Bind to Boot's actual release once available without repeating unrelated work. Do not build a second shell from scratch.

## 5. Boot 8 · Integration lead · `razr/oneli-dp-boot`

Start immediately on the common base, module/config inventory, board graph and archive constraints using [existing readiness](https://github.com/Drzet/razr2022_nuc/blob/481fb733eaebc507cf0762f3e8f196f564f05341/docs/handoffs/2026-12-16-boot-native-shell-readiness.md). Own all shared DTS edits, provider reconciliation and a reproducible ordered series in Drzet/linux. Consume reviewed, pinned producer interfaces as they arrive. Resolve integration issues with the relevant owner without waiting for routine coordinator review. Record explicit exclusions and keep the previous USB-only image usable.

Deliver one coherent external-display candidate. Verify the final graph, schemas, Image, DTB, modules, required firmware references and dependency order, selector/placement against the actual archive size, retained kernel/consumer identity and independent pack/readback. Use the applicable existing local or CI workflow. If private inputs are inaccessible supply the exact owner-local verification step and finish all public checks. Include a single consolidated trial plan with Userspace and Tester. No hardware action in this assignment.

## Subsequent acceleration · GPU1 · `razr/oneli-dp-gpu`

Phase two. GPU1 may prepare an independent offline delta analysis now, with implementation following a stable display candidate. Start the GPU kernel branch from the pinned integrated display commit when available, recording this exception to the common base. Reuse [GPU evidence](https://github.com/Drzet/razr2022_nuc/blob/dd0eabe4864b657963def1ba3086d473e9bfcc5e/docs/handoffs/gpu-2026-10-12-sixth-round.md) and [prior source](https://github.com/Drzet/linux/tree/3baaec593ae7c701e95e0c3df2d56c33d3aed4f3). Trace the reported 3da0000 SMMU timeout through providers, GMU, clocks, firmware and power. Deliver a separate acceleration variant on Boot's pinned display candidate, preserving CPU scanout. Qualify DRM render-node access, Mesa Freedreno/EGL, hardware-rendered output versus software fallback, stability and recovery. Vulkan follows working accelerated rendering. Keep VPU decoding separate. No GPU dependency on the critical path to first video.

## Tester and other roles

Tester retains Assignment 19/20 evidence and prepares the single-session matrix in [the plan](DP_ALT_MODE.md) from existing evidence. Hardware execution waits for a specific queued candidate and scope. Power advises only on identified supply conflicts. Internal panels, Wi-Fi, VPU and persistent installation stay parked. No live USB, handset, flash, slot, private input transfer or production promotion is assigned by this queue.
