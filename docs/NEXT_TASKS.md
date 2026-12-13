# Round 48 · Offline producer and consumer tests

[Round 47 decisions](STATUS.md) · [Recovery](RECOVERY.md) · [Portable inputs](PORTABILITY.md)

Coordinator owns main, scope, acceptance and hardware decisions. Delegate the work below to existing ordinary project chats using GitHub and scoped CI. No desktop Work jobs, new kernel builds, firmware downloads, handset operations, slot changes, flashing or runtime deployment. B remains parked. All other streams paused. Read AGENTS.md and WORKFLOW.md. Stop at one tested deliverable or precise blocker per branch.

## Fixed interfaces for this round

Compare Drzet/linux 87a3382fb72119e68536469e615ea9bc8d94f3e0. Use the Round 47 handoffs below and the existing 108326-byte diagnostic DTB pinned in RECOVERY. Test data only. At live OF root use exactly one NUL-terminated string per property. Boot fixture supplies `oneli,native-base` = `round47-native-base-v1` and only the paired overlay supplies `oneli,native-overlay` = `round47-pvt-c000-v1`. Freeze these tokens for offline tests only. Require exact release independently. No substitutions from bootargs. Reject absent, stale, swapped, duplicate or malformed markers. Disable adapter substitution in any future direct candidate.

Order evidence by release and native markers, integrated DWC3 binding and matching stable UDC, ACM configuration, then a fresh host shell challenge. Prefer built-in transport and configfs ACM for the eventual first trial, subject to resolved config. No storage or NCM. Use ONELI_DIAG_V1 and absolute monotonic limits 30/60/90/180 seconds from PID 1 entry for mock tests. A reboot request alone never counts as return. Require fresh host detach/attach and matching oneli, slot A and bootloader mode, with a separate physical recovery path. No ordinary reboot into mixed boot partners.

## Parallel work with disjoint files

- **Boot** · razr/boot at d7d2888c6917eebb48f3d8ba332fb77d932ddf62. Implement one host-only differential test of a serialized synthetic vendor_boot v4 and paired Android DT table. Reuse existing layout, parser and dtc tools. Read back the serialized pair, check root selection metadata versus table fields, marker provenance, path composition and the three static exclusions. Include malformed bounds and selection, missing exclusion and crossed-marker negatives. Keep unresolved firmware allocations and PMIC selection explicit. No deployable images, shared DTS or kernel changes. Own tests/boot-single/round48* and canonical Boot handoff.
- **USB** · razr/usb at 5ab0e79d3988b4ca60c22762af523ce7cf91d91a. Implement an independent host fixture check for PM8350C GPIO7 reset pad ownership and PTN3222 link. Reuse prior graph checks. Distinguish the existing gap from a corrected synthetic case, reject wrong provider, polarity, disabled pinctrl and conflicting ownership. Report exact proposed DTS delta to Boot without editing DTS. Own tests/usb/round48* and canonical USB handoff.
- **Userspace** · razr/userspace at 208f5d0c09ea6a8acc26a31e258b6c6c6efe4d9b. Implement a host-only mock regression for the fixed interface above, reusing existing ACM and observer fixtures. Cover success, malformed markers, wrong release, missing/mismatched UDC, configured but no challenge, timeout, and reboot requested without observed Fastboot. Never touch live sysfs, devices or reboot APIs. Own tests/userspace/round48* and canonical Userspace handoff.

Each may add a narrowly path-filtered automatic host test workflow in its own branch if existing CI cannot execute the assigned checks. Use synthetic fixtures, no real firmware. Record exact code SHA, commands, actual results and failures in the canonical handoff. No new Work session. Coordinator verifies the three branch heads before any integration decision.
