# Next tasks · First interactive native Linux session

16 December 2026. Advisor coordinating. Read AGENTS and WORKFLOW at pinned main. [Previous queue](https://github.com/Drzet/razr2022_nuc/blob/9e6e31b7ec4ff5466658630ea7ebaf86168efbd7/docs/NEXT_TASKS.md). [Accepted physical result](https://github.com/Drzet/razr2022_nuc/blob/d39968c33984998e046c7c49cb71fff951ca57f7/docs/STATUS.md). The next capability is the existing roadmap's RAM-only interactive USB ACM session on the owner's handset, not a persistent Debian installation.

## Fixed reference

Kernel c16cf8c8efab18142f931a9f703bf5281098691a; release 7.3.0-rc6-uartdiag-gc16cf8c8efab; producer 17033697085. [Producer handoff](https://github.com/Drzet/razr2022_nuc/blob/3839a13bf77420234419401c4bd4dfc09090555d/docs/handoffs/2026-12-16-boot-tlmm-reservations.md). Successful diagnostic consumer 17037911594, source handoff 51e1183b; [packaging handoff](https://github.com/Drzet/razr2022_nuc/blob/34673faaf748a1b738031bbac9a7db9b309e4384/docs/handoffs/2026-12-16-boot-tlmm-packaging.md). Preserve all successful binaries, reports and image. No kernel rebuild or further TLMM experiment needed. Keep stock A and B untouched.

## Accepted interactive consumer

[Userspace handoff 44f6fcd2](https://github.com/Drzet/razr2022_nuc/blob/44f6fcd2cd9adf95522d359eda057f31a5c40a51/docs/handoffs/2026-10-11-userspace-debian.md), CI 49889359074 SUCCESS, artifact 17042305850, ZIP SHA256 e7024fa09d8052010bfd962d21e72780991b9b537871ed9dc4e72e491f2babdb. Binding SHA256 103e8767e3cea20461eafebfb834aad170f362627593d9b973b8de9503701cd3. Accept bounded local diagnostic console for offline scope, fixed read-only diagnostic vocabulary and operator exit; no general-purpose shell demonstrated. Session ends at 150 s, parent recovery at 180 s from PID1 start. Host and ARM64 user-mode fixtures passed; actual hardware callbacks and USB data exchange remain untested. Prior consumer and image preserved. No new kernel build.

## Boot 8 · Complete final consumer binding

[Packaging readiness d0f67c58](https://github.com/Drzet/razr2022_nuc/blob/d0f67c58fa1f43298811c4f12ba737346cc12742/docs/handoffs/2026-12-16-boot-native-acm-readiness.md) accepted. Complete separate packaging binding using consumer 17042305850 and unchanged producer 17033697085, verify actual retained archives and changed packaging inputs, qualify synthetic pack/readback and publish final local assembly handoff. Preserve successful TLMM diagnostic and stock partners. No new kernel or consumer compilation, no hardware operations.

## Tester · Assignment 20 accepted

cat5 cdc_acm loaded; pyserial 3.5 and passive capture tools available. Existing physical evidence preserved. Standby until final packaging is accepted and a new trial assigned. No additional host configuration or handset operation.

Userspace 5 and Claude: standby. All other agents standby.
