# Development and integration policy

Pin `Drzet/razr2022_nuc` main. Read [AGENTS](../AGENTS.md) and [NEXT_TASKS](NEXT_TASKS.md). Consult only the relevant sections of this policy and [STATUS](STATUS.md). The queue assigns work, STATUS records acceptance, and branch handoffs record evidence.

## Ownership and delivery

Sol owns main, assignments, dependency decisions and acceptance. Coordinator pi advises on blockers, stalls and strategic decisions. See the [handover](COORDINATOR_HANDOVER.md). Project messages convey recorded assignments. GitHub comments require a separate chat dispatch to start work.

Assign one bounded capability, owner and branch with pinned inputs and acceptance evidence. Run independent assignments in parallel. Wait for a reviewed producer contract before dependent work. Boot owns shared DTS. An assignment includes routine compilation, diagnostic executable production, and offline packaging by the assigned owner. The owner handles research, implementation, testing, packaging and fixes under that assignment. Escalate external blockers, shared interface or architecture decisions, and out-of-scope actions. Deliver one verified handoff and stop.

Check current mainline, pending patches, mobile/community projects and vendor code before implementing. Record the closest implementation, revision, licence and remaining gap. Reuse or backport first. Have Sol review any remaining gap that requires new code. Keep upstream patches separate from project adaptations. Recheck heads before delivery. Inspect a failed ref lease and preserve history.

## Project boundaries and handset work

**Owner lifted the handset and USB hold on 15 December.** The coordinator may run queued verified RAM-only tests without per-test approval after confirming the exact image, plain stock A and recovery readiness. Stop on a specific new risk, failed preflight, ambiguous outcome or physical intervention. Flashing, slot changes and destructive recovery are outside this permission. The general approval rule below still governs other handset operations.

`Drzet/linux` owns kernel source. This repository holds tooling, inventories and evidence. Target Debian and reuse AOSP image tools and existing Linux/mobile tooling. Preserve upstream baseline `a5ebb76233b79db01e82e061173cb73c6d2b5c6b`, the [accepted integration](../configs/accepted-integration-2026-10-12.json) at `2b5acf108ae37040ac1e652e029bb37f5609e886` (source/build/QEMU scope), and the [diagnostic v2 record](../configs/accepted-native-console-v2-2026-10-13.json). In the kernel repo, `razr/vpu` and `razr/vpu-upstream` are frozen. `razr/vpu-provenance-v5` is the disabled, unintegrated candidate. The coordination repo's `razr/vpu` is the evidence branch.

First demonstrate a repeatable RAM-only USB ACM shell on A with kernel identity, board marker, controller binding and logs. NCM/SSH, read-only UFS and persistent Debian follow. UART is inaccessible. Leave B alone and preserve the temporary diagnostic fallback.

Verify [Fastboot recovery readiness](RECOVERY.md) before handset trials. Confirm the recovery path, host access, exact change and restore plan, verified stock inputs, memory and board review, and user data safeguards. Partition writes require explicit owner authorization for the target partitions and restore plan. Assess Motorola-compatible vendor_boot and overlays for A. A normal reboot with mixed Android/Linux images is hazardous. Establish ADB/Fastboot access only for assigned device work. Never rely on slot fallback or apply Xiaomi erase/wipe steps. Exclude bootloader, identity, calibration, security firmware, super and userdata from diagnostic writes. Verification policy changes require explicit approval.

## Validation and CI

Use the GitHub connector for repository and Actions operations. Use existing scoped Actions for ARM64 builds and QEMU when local tools are unavailable. DNS, compiler and emulator gaps in agent sandboxes have this established workaround. Use local tools for cheap checks or artifact inspection when available. Report a failed connector/CI operation only when it affects required work, with the exact error, impact and smallest remedy.

- Gate expensive jobs on successful syntax, config, host and applicable schema checks. Test workflow syntax and available cheap checks before pushing. Test behavior and assert expected-invalid diagnostics. Distinguish host, emulation and handset results.
- Run full Image/modules/modpost for link or dependency changes that require it and for new combined candidates. Skip kernel builds for docs and fixture-only changes. Batch fixes and exercise workflow-only edits without rebuilding unrelated subsystems.
- Keep automatic branch/path filters. Pin the toolchain, dependencies, schema and tested inputs. Reuse recorded validation for unchanged inputs and the same test scope. Validate changed inputs, missing evidence and new test coverage.
- Use workflow/branch concurrency and finite timeouts. Cancel only superseded runs you own after confirming equivalent coverage. Preserve distinct configurations and retained acceptance runs. Retire obsolete prototype workflows only after verifying replacements. Preserve historical logs and artifacts.
- Diagnose scheduling failures read-only before changing triggers. Keep builds automatic for assigned work. CI may compile, test and retain ordinary diagnostic executables as artifacts. Workflow maintenance grants no new candidate, paused subsystem work or repository settings changes.

## Evidence and acceptance

Publish one canonical handoff per subsystem. Record tested SHAs, config, tools, commands, run and artifact IDs, hashes, limitations and unresolved issues. Identify CI-produced and independently verified evidence. Provide a clean-host reproduction with immutable inputs. Preserve the exact tested executables, kernel binaries and packaged test images together with their SHA-256 hashes and test evidence. Record where to retrieve them in the handoff. Copy tested outputs to durable development storage before a CI artifact expires. **Owner decision, 15 December: retain future development artifacts unencrypted by default, including enabled LED/USB diagnostic executables, matching modules and qualification reports.** Do not require encryption or owner-local decryption merely because an executable is hardware-enabled or carries the project-defined experimental USB descriptor. Exclude credentials, private keys, personal identifiers and raw sensitive device captures from public artifacts; sanitize reports instead of encrypting entire development bundles. If genuine sensitive inputs cannot be separated, flag that specific issue to the owner. Preserve already retained encrypted artifacts; do not rebuild solely to change their storage format. Centralize stock extraction and reuse existing reports and artifacts. Preserve the build-record schema.

Sol reviews exact evidence before acceptance or promotion and commissions downstream tests when producer inputs change. Preserve previous summaries by linking their revisions. See [cleanup disposition](CLEANUP_2026-10-13.md) for retained history and [host continuity](PORTABILITY.md) for resuming work.
