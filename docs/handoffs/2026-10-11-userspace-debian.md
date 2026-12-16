# Userspace 5 · UART combined PID1 qualification · PASS

Pinned main 71137374efadbb00995dedddbf5c341ca5cb1b36, unchanged at delivery. Owner directed exact UART producer16952163525, preserve behavior, experiment identity and capture harness; kernel unchanged for clock/power comparison. [Boot canonical handoff cf0290a6](https://github.com/Drzet/razr2022_nuc/blob/cf0290a6d28038ed639d0a8ffd5548367826347c/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md), [issue #13](https://github.com/Drzet/razr2022_nuc/issues/13#issuecomment-7769971218), previous [readiness checkpoint ddef2c05](https://github.com/Drzet/razr2022_nuc/commit/ddef2c053d51a94cf78854a3ec836161b0ad39ae), [capture handoff f040e42f](https://github.com/Drzet/razr2022_nuc/commit/f040e42fcf78a8b63534008473639614c05d51a1).

## Only approved-for-review new output

[Qualification CI49823511930](https://github.com/Drzet/razr2022_nuc/actions/runs/49823511930), job153512121473 SUCCESS. Exact tested source **6c351eda285299272dfdf735d37901a2f3e176a4**, qualifier5056cbd5492054e2e8dd06a7a086366ad816ddac, workflow9485e4d34c5a0620c24e10b57a18d00080e8b8ab.
[Ordinary unencrypted artifact17012731971](https://github.com/Drzet/razr2022_nuc/actions/runs/49823511930/artifacts/17012731971), 396544-byte ZIP SHA256 **0b945fe72988a7c83bde8d03f5c03da101d88cffb8f08806990ff773f6dcfd10**, retention90 days.

| Member | Size where recorded | SHA256 |
|---|---:|---|
| init |707224|d1317a3c3ae896f5ca18f2689e387f0cb8969e2b4699390f2d236ae496ef96d7|
| contract.h | |3ad95b01e957dd76100b9a656c9a9b7f1cd273aa4cbda3c481c2c0f4ce0cc1c1|
| qualification-report.json | |ddf6f06cd925acad8de83831ee90d8468de140bd36e6e25bb10f9b12db83f248|
| owner-binding.json | |102ecfc5784f450f144bdb5b2881b8b6a7900acef2b5a63f28e0d7f04cc5e509|
| modules/libcomposite.ko |90752|b2a85c1a7319988b049a515942ed6f2435dd0f934634b1bdcb2b507576d1d47b|
| modules/u_serial.ko |25496|c1d2347d748eeebd2cca31ecba760540b639cc73505703b8eb86aa8422e300da|
| modules/usb_f_acm.ko |16520|b007a7f25a345a238cb0e631c6a5e95a6813b5ca1183c2c8dd5e7f00244bff16|
| producer-audit.json | |5f0c36ef0e67941e385b4553e693e8a84e173ffc9a0f44a38230a502d78344a3|

SHA256SUMS checked on saved publication bytes by CI before upload; decoded logs, job status and outer ZIP digest matched API metadata. No independent ZIP download/rehash in this chat. Copy to durable storage and independently verify ZIP and members before packing. Only one static executable retained; two independent build outputs were byte-identical. No standalone PID1 execution.

## Producer and behavior

Kernel839fbb81db1098250bc4d43c22cd103a0c754487, release7.3.0-rc6-uartdiag-g839fbb81db10, producer16952163525 ZIP SHA256 c83b92582df06388e6c417d2da4a2b3aa06799d0eeefbca951ce38502cf6005a; verification16953506059 SHA25600cecec8530889570315854fc1cdb821d510619ded9525f1ac74a65cde8ee40e. Exact producer manifest and verification archive independently checked within [audit CI49814387065](https://github.com/Drzet/razr2022_nuc/actions/runs/49814387065), retained audit17007509894 ZIP SHA25677e1dae4ca84fd475e3eb45ab650fa8dceae3cccd87c69942f19c1bc5b8fed61. Actual module bytes, exact vermagic, dependency order composite -> serial -> ACM, strong import closure69/51/35. DT caps verified unchanged. Prior selector evidence and Boot UART verification reused, no kernel rebuild or duplicate QEMU kernel tests.

Production changes from previous combined: release, kernel commit pin, exact three module sizes/digests, storage capacity90744 ->90752 (one dimension only). LED marker preserved N1_NATIVE_INDICATOR_25D4C756_V1; USB product ONELI_NATIVE_PRIVATE_026dc943_V1, descriptor marker N1_INDICATOR_DESCRIPTOR_PRIVATE_1209_0001_026DC943_V1, VID/PID0x1209/0x0001 preserved. Parent init, worker gates/timing, pulse limits, reset behavior and capture harness unchanged. Observer RELEASE and matcher SHA only rebound. No earlycon handling, no clock/power comparison kernel changes. Same selected-only behavior: wrong release -> resident HOLD before workers and scheduled reboot. One native pulse, two after successful bind/readback, 50mA/50ms programmed; same41s restart/15s returned-call retry, no physical measurements. Do not mistake marker's historical suffix for release.

Initial run49823020474 failed in disposable hash fixture: old90745-byte test buffer could not read actual90752 bytes plus EOF. Fixture-only rerun49823226440 passed but had old production capacity; **REJECT artifact17012736653**, superseded, not suitable for packing. Explicit warning posted [issue #13](https://github.com/Drzet/razr2022_nuc/issues/13#issuecomment-7774667412). Intermediate run49823502674 canceled. Final source corrects production storage and temporary test buffer90753, adjusts derivation/spec pins. This required rerun, not redundant qualification.

## Qualification details and binding

732 unique named cases per mode, host/ASan-UBSan/static qemu-user ARM64, 2196 total; byte-identical logs SHA2561057ba8841c6ab191255021f96dcab88da3cc1563e254d39ef18e8ccd99727a6. Enabled fixture mock forks/workers; actual backend compiled but never executed. Exact49 application imports, required/allowed sets, stack guard relocations, static ELF inspection, exclusive markers and prior-release exclusion passed. Accepted toolchain specs and compile/link flags reused. Private-spec, observer and JS matcher pass; retained logs. Exact source pins in qualification-report.json. New transport pin29f442f5132408f5f753f26e4826830eecda321408b8141c5eed7eb150271757; disabled contract161d576c3afa7246f56fcd5bdab1bfceebb711779d96d5876f3307a731714090; five-definition enable patch40b34609fc06fe8f401dc4c2f066d57a9cfb2f9dfc9c5b61b186130d55801bd5; generated release header8b11686da2b753bda959c2b9fdf5bb8fbabe6aff30971890a8011315585b9a58.

Binding schema oneli-uart-indicator-owner-binding-v1, report schema oneli-indicator-local-qualification-v1. Binding qualified_source_commit and observer_commit6c351eda285299272dfdf735d37901a2f3e176a4, qualification_handoff_commit ddef2c053d51a94cf78854a3ec836161b0ad39ae (prior readiness checkpoint, not final acceptance), bound_handoff5c593dfaf177064a3f1cf0504336795e213e759b. Candidate report/binding/contract/init consistency checked. Old packager's byte/ELF/module inspection reused with new constants; final UART pack/verify schema acceptance remains Boot's responsibility. Exact module sizes differ from RNG512, so reverse normalization must include sizes as well as release/digests. No claim that old RNG512 packager can pack new artifact. No image assembled. Owner/Advisor review required before packaging and handset operations. Original single-trial harness remains unchanged with live release gate closed (RUN_RELEASE=None); any live activation requires separately reviewed exact release/approval and owner readiness, not part of this offline delivery.

## Debian independent readiness

[Recovery CI49692145136](https://github.com/Drzet/razr2022_nuc/actions/runs/49692145136) job153068266537 SUCCESS. Retained [generic Debian ARM64 rootfs16951202815](https://github.com/Drzet/razr2022_nuc/actions/runs/49692145136/artifacts/16951202815), 262302979-byte ZIP SHA25650f3ebaf5f5f74e9f1a9a938fc16806d36029a9fdcb82f21ea4c47da3275401a. Signed pinned snapshot, archive ownership/hash, systemd/SSH and clean QEMU shutdown passed, actual logs/API checked. Not native kernel or radio rootfs recreation. No redundant build. Native storage path, matching full project-kernel modules and actual hardware boot remain separate.

**STOP.** Deliver exact ordinary UART qualification to Advisor and Boot 7. Preserve other artifacts. No kernel, handset, USB, image assembly or earlycon operations.
