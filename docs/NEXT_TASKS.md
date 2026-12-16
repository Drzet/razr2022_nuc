# Next tasks · First interactive native Linux session

16 December 2026. Advisor coordinating. Read AGENTS and WORKFLOW at pinned main. [Previous queue](https://github.com/Drzet/razr2022_nuc/blob/9e6e31b7ec4ff5466658630ea7ebaf86168efbd7/docs/NEXT_TASKS.md). [Accepted physical result](https://github.com/Drzet/razr2022_nuc/blob/d39968c33984998e046c7c49cb71fff951ca57f7/docs/STATUS.md). The next capability is the existing roadmap's RAM-only interactive USB ACM session on the owner's handset, not a persistent Debian installation.

## Fixed reference

Kernel c16cf8c8efab18142f931a9f703bf5281098691a; release 7.3.0-rc6-uartdiag-gc16cf8c8efab; producer 17033697085. [Producer handoff](https://github.com/Drzet/razr2022_nuc/blob/3839a13bf77420234419401c4bd4dfc09090555d/docs/handoffs/2026-12-16-boot-tlmm-reservations.md). Successful diagnostic consumer 17037911594, source handoff 51e1183b; [packaging handoff](https://github.com/Drzet/razr2022_nuc/blob/34673faaf748a1b738031bbac9a7db9b309e4384/docs/handoffs/2026-12-16-boot-tlmm-packaging.md). Preserve all successful binaries, reports and image. No kernel rebuild or further TLMM experiment needed. Keep stock A and B untouched.

## Userspace 5 · Interactive RAM-only diagnostic

Create isolated branch razr/userspace-native-acm from 51e1183bbf256dd0cb42e9ccdc7ed93d1300272c. Reuse exact accepted kernel/module inputs and existing native selection, USB and indicator behavior. Review existing Linux/mobile implementations before changes. Prepare and qualify a bounded interactive local serial diagnostic session for the owner's native Linux environment, with a documented operator exit and a finite recovery timer sufficient for evidence collection. Preserve the original 41-second diagnostic separately. Scope is RAM-only and local USB, no storage mounting or writes, network exposure or changes to stock Android/firmware/security controls. Acceptance: two-way ACM transport, kernel release and native board/selection identity, read-only controller binding and kernel log evidence, orderly recovery behavior. Test changed behavior in host/ARM64 emulation where applicable; retain ordinary executable and exact binding/manifest, plus limitations of emulated evidence. Provide Boot a reviewed consumer contract and one canonical handoff. No handset operations.

## Boot 8 · Reference preservation and packaging readiness

Use existing razr/boot-tlmm-reservations branch at 34673faaf748a1b738031bbac9a7db9b309e4384. Record accepted physical result and preserve tested kernel as reference. Review packaging scope for the new consumer, retaining exact kernel/DTB/boot arguments and stock partners. Wait for accepted Userspace contract before final binding. Do not rebuild kernel or change DTS, UART, clocks or other hardware support. After coordinator accepts the consumer, bind and qualify changed packaging inputs only; deliver canonical handoff. No handset operations or branch promotion yet.

## Tester · Assignment 20 (offline host readiness)

Preserve assignment 19 evidence. Check cat5's existing host ACM support, local serial client availability and passive observation tools without accessing the handset. Record actual installed tools and available host capture evidence. Prepare a bounded host-side observation checklist for full USB descriptor and two-way serial communication during a later assigned trial; no new handset boot, device changes, or autonomous experimentation. Report directly in Advisor chat.

## Claude and other agents

Claude note e accepted for interpretation of observed milestones; firmware causality and exact live placement remain inferred. Standby; no repeat investigation. All other agents standby. Further native trial assigned after reviewed consumer and packaging delivery; no persistent installation, slot changes or partition writes.
