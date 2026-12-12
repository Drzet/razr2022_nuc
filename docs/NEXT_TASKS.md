# Oneli · first observable RAM trial · 12 December 2026

[Round 4 results and exact private image](STATUS.md) · [Rules](../AGENTS.md) · [Workflow](WORKFLOW.md)

**Offline delivery complete. All implementation agents paused.** No rebuild, release or device command is assigned. Coordinator owns review of the next owner-operated experiment. Do not follow old image filenames or checksums in the historical runbook.

## Before the trial

- Use the verified private image from STATUS only. The public generic image omits USB activation. Keep the private test output off public services.
- Confirm the owner can independently recover to bootloader and stock Android on A, including a hardware restart if USB disappears. B is marked unbootable. No slot change, flash, erase, unlock, AVB change or partition writes.
- Review physical power and USB host arrangements before use. The descriptor declaration is not measured current. Establish a baseline of attached devices and prepare serial capture before a separately authorized one-shot temporary boot. Keep UART and display limitations in mind.

## Evidence for coordinator review

Record the complete fastboot response, timing, USB disconnect and re-enumeration, device class, serial driver and first log lines. Redact personal and device identifiers before sharing. Look for RAZR_USB_ACM_READY_V1, RAZR_USB_ACM_RELEASE=7.3.0-rc6-oneli-usb2diag1-g8358090d0078 and RAZR_USB_ACM_KMSG_BEGIN followed by kernel records. A static screen, fastboot OKAY or COM port alone does not establish successful Linux userspace execution.

Record return to Android on A. Without a transcript, distinguish explicit loader rejection, USB enumeration without serial data, and no new USB device. Silence alone is inconclusive. Assign the next change only from observed evidence.
