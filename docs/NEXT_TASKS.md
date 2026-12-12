# Oneli assignments · 12 December 2026

**Goal** — obtain a Linux-specific boot signal without UART. Prioritise USB2 CDC ACM. Independently establish whether the internal display can show earlier kernel messages. No handset action or release is assigned.

Read [rules](../AGENTS.md), [status](STATUS.md) and [workflow](WORKFLOW.md) at the same main revision. Use the project branches below. Each link opens the exact pre-cleanup handoff. Continue from the current branch tip after verifying the listed ancestor and reviewing intervening changes. The coordinator's routing commits change documentation only. Edit the current handoff in place, preserving prior evidence.

| Owner | Project branch | Input and handoff |
| --- | --- | --- |
| USB | `razr/usb` | [3c949fed](https://github.com/Drzet/razr2022_nuc/blob/3c949fed4e79c8aea081a193b6fa6b9d89dbaed5/docs/handoffs/2026-10-13-usb-tenth-round.md) |
| Display | `razr/display-earlycon` | [cd98f2a8](https://github.com/Drzet/razr2022_nuc/blob/cd98f2a8f61a3d2b465548f4c552f9ac159326db/docs/handoffs/2026-10-17-display-earlycon.md) |
| Userspace | `razr/userspace` | [b82a4f1b](https://github.com/Drzet/razr2022_nuc/blob/b82a4f1b32a0be81bf8f47a82a32d7dcdea435f1/docs/handoffs/2026-10-11-userspace-debian.md) |
| Boot | `razr/boot` | [5c83754b](https://github.com/Drzet/razr2022_nuc/blob/5c83754b334fc0e91abace06ac475e89c91dc3b5/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) |
| Power | `razr/power` | [b8e85bbe](https://github.com/Drzet/razr2022_nuc/blob/b8e85bbe4936814d29ac1db770e2b286c69e9dca/docs/handoffs/2026-10-12-power-fifth-review.md) |

## Shared inputs and boundaries

- Use [kernel 7f3865ee](https://github.com/Drzet/linux/tree/7f3865ee17c37146e183a45cd8ff2b6c59d0e9ce) and its [oneli board source](https://github.com/Drzet/linux/blob/7f3865ee17c37146e183a45cd8ff2b6c59d0e9ce/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts) as the common reference. The December diskless build is the comparison point. Do not depend on expired CI downloads.
- This round allows one implementation stream in Userspace and three independent reviews of fixed inputs. Their only common interface is the Linux configfs ACM function and a device-mode USB controller. Userspace can test against fixtures. USB and Display report separate hardware requirements. Boot checks build reproducibility without consuming unfinished work.
- No Drzet/linux changes, shared DTS edits, workflow changes, full builds, publication, CI reruns or device operations this round. Normal focused automatic tests remain enabled. No dependency on USB3, DP or a Debian rootfs unless demonstrated.
- Deliver one commit or a coherent series on your own project branch. Record inputs, exact changes, checks, limitations, remaining decisions and your main revision. Report the delivery SHA to the coordinator. Stop at the named deliverable or a specific blocker. Historical tasks are closed.

## USB — active · USB2 peripheral requirements

Use the [PTN3222 review](USB_REVIEW_2026-10-14.md), [accepted driver](https://github.com/Drzet/linux/tree/1e5268277f6d4c25cde2f3e2b3f00439107e087a) and [connector review](COORDINATOR_EQS_AUDIT_REVIEW_2026-10-22.md). Trace the minimum path through DWC3, HS PHY, repeater, I²C, supplies, clocks, reset and VBUS sensing. Check whether fixed peripheral mode works without GLINK role switching. Preserve GPIO91 ownership. Do not assume PS5169 or SBU is required for USB2.

Deliver a source-backed table for Boot with exact nodes, properties, driver commits, built-in or module dependencies, probe order and unresolved physical assumptions. Define what Userspace should observe under /sys/class/udc and how to distinguish no controller from failed enumeration. Send only specific unresolved rail questions to the coordinator. Handoff only.

## Display — active · internal framebuffer evidence

Start from [tested earlycon](https://github.com/Drzet/linux/tree/0739fea79154fd43658c86533e2f254ebb8a52f2) and [stock capture](oneli_stock_android14_adb_hardware_capture_2026-10-11.md). Compare bootloader handoff evidence with the existing parser. Separate inner and cover panels. Account for physical base, reserved extent, ownership, stride, dimensions, format and uninterrupted scanout. A splash reservation alone is insufficient.

Deliver a supported, unknown or incompatible verdict for each field, with sources. For gaps, give the smallest read-only stock Android observation procedure, privileges required and what each result could establish. Identify what still requires observation at Linux entry. Handoff only. No guessed framebuffer writes, panel enablement or repeat renderer tests.

## Userspace — active · diagnostic serial prototype

Reuse [the reduced consumer](https://github.com/Drzet/razr2022_nuc/blob/c1b8f0aafde4133553308316dcc38f9620308873/scripts/consume-reduced-radio.py) and resident init. Add an opt-in prototype and focused fixtures under scripts/ and tests/ on your project branch. Preserve the default payload, existing markers, module check and QEMU shutdown path. Use configurable test inputs for USB identity and controller selection. Do not invent a VID/PID or hard-code a board controller name.

Resolve matching gadget module dependencies, set up one configfs ACM function and bound controller discovery. Keep PID 1 alive without a host. Send a distinct Linux readiness marker, release, buffered kernel log and continuing output on connection. Specify how to request a separate opt-in interactive console for bench use. Keep shell access off by default.

Deliver tests for successful setup, absent or ambiguous controller, missing modules, bind failure and host disconnect/reconnect. Record which results are mocked. Supply Boot with the initramfs file list, required kernel options and expected serial transcript. No hardware or real enumeration claim from fixtures.

## Boot — active · reproducibility review only

Compare [recovery workflow](https://github.com/Drzet/razr2022_nuc/blob/5c83754b334fc0e91abace06ac475e89c91dc3b5/.github/workflows/boot-oneli-recovery.yml) with the [December findings](STATUS.md). Verify a reproducible package source for the exact cross-compiler and Rust toolchain or document the missing dependency. Check remaining pinned downloads, config probes, module ABI checks and artifact retention before proposing compilation.

Deliver a minimal fix plan and cheap preflight checks in the Boot handoff. Preserve historical hashes, distinguish an intentional new diagnostic configuration from an exact rebuild, and identify a way to retain failed configs before assertions. Never edit compiler strings to pass validation. No workflow push or build. Boot retains exclusive ownership of future shared DTS and packaging integration.

## Power — waiting

No work until the coordinator records a specific USB supply question here. Then restrict review to the named rail, existing consumers, voltage and sequence. Do not reopen unrelated power or charging work.

## Coordinator — integration decision

Review delivered SHAs and reconcile USB dependencies with Userspace. Resolve any Power questions, then assign exact kernel and project bases for Boot integration and a single gated diagnostic build. Decide display activation independently from evidence. A later handset test needs a verified return to stock and separate authorization. Fastboot acceptance alone cannot establish Linux execution.

DP, GPU acceleration, wireless, VPU, battery and charging remain paused.
