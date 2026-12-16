# Next tasks · General-purpose native Linux shell

16 December 2026. Advisor coordinating. Read AGENTS and WORKFLOW at pinned main. [Previous queue](https://github.com/Drzet/razr2022_nuc/blob/9e6e31b7ec4ff5466658630ea7ebaf86168efbd7/docs/NEXT_TASKS.md). [Accepted physical result](https://github.com/Drzet/razr2022_nuc/blob/d39968c33984998e046c7c49cb71fff951ca57f7/docs/STATUS.md). The next capability is the existing roadmap's RAM-only interactive USB ACM session on the owner's handset, not a persistent Debian installation.

## Fixed reference

Kernel c16cf8c8efab18142f931a9f703bf5281098691a; release 7.3.0-rc6-uartdiag-gc16cf8c8efab; producer 17033697085. [Producer handoff](https://github.com/Drzet/razr2022_nuc/blob/3839a13bf77420234419401c4bd4dfc09090555d/docs/handoffs/2026-12-16-boot-tlmm-reservations.md). Successful diagnostic consumer 17037911594, source handoff 51e1183b; [packaging handoff](https://github.com/Drzet/razr2022_nuc/blob/34673faaf748a1b738031bbac9a7db9b309e4384/docs/handoffs/2026-12-16-boot-tlmm-packaging.md). Preserve all successful binaries, reports and image. No kernel rebuild or further TLMM experiment needed. Keep stock A and B untouched.

## Superseded intermediate milestone

The owner directs proceeding directly to a general-purpose native Linux shell rather than spending a handset trial on the fixed-command console. Preserve [qualified console 44f6fcd2](https://github.com/Drzet/razr2022_nuc/blob/44f6fcd2cd9adf95522d359eda057f31a5c40a51/docs/handoffs/2026-10-11-userspace-debian.md), artifact 17042305850 and CI 49889359074 as reusable offline evidence. Do not delete or rebuild it. Its separate final packaging is superseded; preserve any work already done.

## Userspace 5 · Full RAM-only interactive Linux environment

Continue from razr/userspace-native-acm at 44f6fcd2cd9adf95522d359eda057f31a5c40a51 on a separate shell-profile branch. Retain the exact proven kernel, modules, native admission, ACM transport and LED milestones. Deliver a general-purpose interactive shell using a pinned, licensed ARM64 BusyBox or equivalent standard Linux userspace, with a useful collection of ordinary diagnostic, filesystem, text-processing and process-management tools. Prefer substantial usable functionality over a fixed command vocabulary. Provide a RAM-backed writable working directory and ordinary proc/sys/dev views, terminal interaction, command execution and reliable operator exit. Retain the independent finite recovery timer, with a practical diagnostic session duration (target ten minutes; document actual bounds and test timeout/exit). Keep normal USB-local operation on the owner's own device, no network service, no persistent installation or access to stock Android/user-data partitions, and no changes to security controls. Preserve the previously successful diagnostic profile separately. Reuse proven code and qualification evidence where unchanged. Test actual shell interaction, terminal behavior, tools, timeout, exit and cleanup in host/ARM64 emulation as applicable. Document the archive members, exact executable hashes, source/licence/toolchain, recovery behavior and new consumer contract. Retain the qualified artifacts and deliver one canonical handoff. No handset operations.

## Boot 8 · Shell packaging readiness

Supersede the fixed-command console binding assignment. Preserve completed work if any. [Readiness handoff d0f67c58](https://github.com/Drzet/razr2022_nuc/blob/d0f67c58fa1f43298811c4f12ba737346cc12742/docs/handoffs/2026-12-16-boot-native-acm-readiness.md) remains applicable to unchanged inputs. Prepare for the new declared shell/archive members while preserving the exact tested kernel, DTB, modules and stock partners. Assess archive growth and applicable selector placement envelope; reuse unchanged evidence. Wait for reviewed new consumer contract before final binding, then verify changed inputs and independent synthetic pack/readback and deliver local assembly handoff. No new kernel compilation or hardware operations.

## Tester · Assignment 20 accepted

Host ACM support and capture tools ready. Preserve assignment 19 evidence; standby until shell packaging is accepted and a trial assigned. No intermediate fixed-console handset trial or additional preparation.

Claude and all other agents: standby.
