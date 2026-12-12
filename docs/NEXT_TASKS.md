# Round 23 · Identify the running kernel on the proven v4 test path · 12 December 2026

**Round 22 suspended.** Only Boot, Userspace and USB are active within the scopes below. Everyone reads [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [hardware baseline](STATUS.md) at the same main SHA and their canonical handoff at the stated branch tip. Recheck both before delivery. No new bootloader, tree adapter, kernel or DT changes. Never repeat the unconditional 10 s trial. Preserve originals. All device testing remains owner-operated and separately coordinated, temporary RAM boot only, no flashing, slot changes or persistent writes.

## Fixed interfaces and order

Two independent offline deliverables can proceed concurrently. Boot owns a host packer accepting a standalone regular static AArch64 /init file. Userspace owns that executable and its tests. This boundary lets each test with fixtures without waiting for or editing the other. USB owns a separate evidence review only. Use separate files and canonical handoffs. No integration until coordinator review of exact commits and hashes.

The first candidate will keep the Test 5 Image bytes, stock v4 partners, generic archive layout, compression and boot arguments unchanged. Change only /init and required package metadata. No USB gadget setup in the identification candidate. No owner image uploads or proprietary files in git or CI. Existing [producer](https://github.com/Drzet/razr2022_nuc/actions/runs/48963434302/artifacts/16613391660) and hash table in STATUS are authoritative for comparison. No assumption of access to the owner's Mint filesystem.

## Boot · deterministic v4 host tooling

Project razr/boot at [7f3fd585](https://github.com/Drzet/razr2022_nuc/blob/7f3fd5854422744943eeca322ca42789b51f0457/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Own host packaging and verification scripts, focused tests and that handoff.

1. Reuse scripts/oneli_boot_v4_layout.py and existing AOSP tooling. Provide a read-only local check of the reported stock inputs and mainline-diag10.img including component hashes, header fields, archive format and init identity. Read the actual ramdisk length. Do not equate padded size with content. Report absent comparison files. Never overwrite the owner's baseline.
2. Implement the owner's stock-derived v4 recipe as a deterministic offline tool. Pin the existing mainline Image digest and release. Keep stock header fields except required lengths and signature size, preserve generic paths and metadata except the replacement /init, and match the reported newc and legacy LZ4 format. Check alignment, absence of stale trailer/signature and no appended diagnostic tree. Leave vendor_boot unchanged. Reject wrong inputs and unsafe or ambiguous archive entries. Emit a manifest with hashes and exact tool versions.
3. Exercise repeatability and independent unpack verification with legal local fixtures, plus negative cases. Distinguish deterministic output from reproduction of the owner's exact hash, which requires their exact inputs and recipe. Deliver local instructions for the Acer and stop before integration or handset work.

## Userspace · kernel-specific PID 1

Project razr/userspace at [648b1587](https://github.com/Drzet/razr2022_nuc/blob/648b15872b34bde68811618f737bfe530284b661/docs/handoffs/2026-10-11-userspace-debian.md). Own standalone diagnostic C source, build recipe, tests and that handoff.

1. Keep the hardware-tested static ARM64 PID 1 design. Call uname() and compare the entire release to the two exact STATUS values. Distinguish expected mainline, stock, other and syscall failure. Use a predeclared, clearly separated delay for each followed by normal reboot, with a bounded fallback, PID 1 guard and no storage, shell or module dependency. Reserve a new interval for an exact mainline match only. Document timing windows, indeterminate outcomes and how host monitoring distinguishes disconnect from Android return. A timing code is conditional evidence. Later transmit the literal release for direct identification.
2. Test all branches with injected release values including near matches, interrupted sleep, non-PID-1 and reboot failure. Use a mock reboot for host/QEMU tests. Confirm static ARM64 linkage, record reproducible build instructions and hashes. QEMU user mode does not establish a phone kernel release. Do not package a phone image.
3. Separately prepare the minimal serial follow-up using existing ACM tooling. Specify a bounded two-way challenge/response carrying the exact release and a timed reboot fallback independent of USB success. Keep it out of the first executable. Defer hardware-dependent integration until the USB review.

## USB · observation plan, no implementation

Project razr/usb at [b339e24e](https://github.com/Drzet/razr2022_nuc/blob/b339e24e0a15c9a0ddb01d1312f0b717ac4d67ba/docs/handoffs/2026-10-13-usb-tenth-round.md). Update only this handoff. Reconcile Round 20 with Test 5. Android reconnect is not evidence that a Linux device controller registered. Specify the smallest observable read-only check for UDC presence from PID 1 after kernel identification, distinguishing unavailable sysfs from no controller. Define the next decision for each result and the minimum source-backed change if missing. Do not repeat the same metadata audit or implement speculative aliases.

## Stop and report

Report each branch SHA, tests actually run, artifact or source digests, limitations and the next decision. Prefer local tests. No kernel builds or new firmware fetch. Coordinator will verify deliveries before selecting a single owner-local experiment. No agent device commands or external publication of images.
