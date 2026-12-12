# Oneli round 2 · 12 December 2026

**Active now: USB, Power and Boot.** Resolve the USB2 clock and rail decisions while testing the build inputs independently. Userspace and Display are paused. No handset commands, full kernel build, image packaging, release or change to Drzet/linux in this round.

Read [rules](../AGENTS.md), [status and round 1 results](STATUS.md) and [workflow](WORKFLOW.md) on the same coordinator main revision. Use the exact project inputs below. Check branch tips before editing and reconcile any intervening changes without resetting. Links open the canonical handoffs. Update yours in place on your project branch, retaining historical evidence. Prior assignments are closed.

| Owner | Project branch | Input and handoff |
| --- | --- | --- |
| USB | `razr/usb` | [5cab6dde](https://github.com/Drzet/razr2022_nuc/blob/5cab6ddea58debfcb1449141afc491c87ac68505/docs/handoffs/2026-10-13-usb-tenth-round.md) |
| Display | `razr/display-earlycon` | [4909839c](https://github.com/Drzet/razr2022_nuc/blob/4909839c7d2069d0a5c0844c610de6e84174f98a/docs/handoffs/2026-10-17-display-earlycon.md) |
| Userspace | `razr/userspace` | [30ca68eb](https://github.com/Drzet/razr2022_nuc/blob/30ca68eb49d4347395672aaca555d87c1a713af4/docs/handoffs/2026-10-11-userspace-debian.md) |
| Boot | `razr/boot` | [edc79fc7](https://github.com/Drzet/razr2022_nuc/blob/edc79fc7a16108933618b9a96c30589f81d05ba1/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) |
| Power | `razr/power` | [f75a3e9f](https://github.com/Drzet/razr2022_nuc/blob/f75a3e9fb6199c19b484a3b4d7205c158bc284df/docs/handoffs/2026-10-12-power-fifth-review.md) |

## Fixed references

Use [Drzet/linux 7f3865ee](https://github.com/Drzet/linux/tree/7f3865ee17c37146e183a45cd8ff2b6c59d0e9ce), [PTN/SNPS candidate 1e526827](https://github.com/Drzet/linux/tree/1e5268277f6d4c25cde2f3e2b3f00439107e087a) and the December USB handoff linked above. Target fixed peripheral USB2 CDC ACM. Keep transport providers built in for the proposed diagnostic unless evidence requires otherwise. Keep the existing matching gadget module approach. Preserve GPIO91 ownership, radio constraints and PCI pre-power loading. No USB3, DP or GLINK expansion.

## USB — active · resolve the reference clock

On `razr/usb`, own the clock decision for Boot. Deliver a source-backed design in the handoff only. Check current upstream and pending fixes, related Qualcomm users, SM8475 clock topology, vendor sequencing and the exact PTN/SNPS delta. Determine whether GCC_EUSB3_0_CLKREF_EN is already managed elsewhere and whether Linux needs an explicit vote. Distinguish the DWC3 gate GCC_USB3_0_CLKREF_EN.

Compare a parented gate with a compatible-specific extra gate in the PHY driver and binding. Select the least invasive supported approach, or name the exact missing evidence. Give Boot the affected paths, clock specifiers, rate source, ownership, enable order, rollback, suspend/resume and old-DT compatibility. Include a focused validation plan for a zero or unexpected reference rate and failed gate enable. Do not rely on firmware retention, add an unconsumed DT clock or touch EUD registers.

## Power — active · resolve the two USB supply questions

On `razr/power`, update the Power handoff only. Trace the pinned regulator core, RPMh constraints, vendor active requests, selector rounding and all enabled consumers. Include the difference between a permitted range and the voltage actually requested.

1. For L5B (880000 µV) and L10C (1200000 µV), decide whether fixed board constraints are safe or the PHY must vote explicitly. Check S11B and S12B headroom, shared users, probe order, failure rollback and release.
2. For L2B at the previously accepted 3.080 V selector, determine whether oneli_bobc requires a constraint or active vote. Show evidence for required headroom and the impact on existing consumers. Keep variable B_PLUS unmodeled. Do not reopen selector acceptance.

Give Boot one decision per rail with exact source references, arithmetic, affected properties or consumer changes and any real blocker. Label physical assumptions. No unrelated charging review.

## Boot — active · implement and run a cheap preflight

On `razr/boot`, implement the preflight from edc79fc7 as the only tooling change this round. Reuse existing checks. Leave `boot-oneli-recovery.yml` untouched because pushing it launches the full recovery job. Use a separate narrowly path-filtered automatic preflight and helper if necessary, with read-only permissions, pinned actions, finite timeout, scoped concurrency and always-uploaded diagnostics. Check syntax and local fixtures before pushing. Run once for the tested change, inspect the result and report the run and evidence. Avoid duplicate builds or trigger experiments.

- Resolve and verify signed Ubuntu package inputs, Rust 1.99.0 and tool probes, BusyBox digest and ARM64 static ELF, exact kernel, packaging and Userspace inputs identified in the handoff. Confirm the new Userspace files at 30ca68eb are available separately. No dependency on an expired artifact.
- Test historical broad and reduced Kconfig hashes and the existing contract checker when exact inputs resolve. Save actual configs, hashes and logs before assertions. No Image, modules, rootfs or QEMU. Never rewrite version strings or relax historical hashes.
- If historical packages cannot be retrieved, retain precise evidence. Separately identify a reproducible available toolchain for the new diagnostic with its own identity and configuration delta. Historical byte reproduction is not a prerequisite for a separately reviewed new build. No silent fallback.

## Delivery and next decision

Record main SHA, inputs, paths, results, uncertainties and delivery SHA in the return message. Stop at delivery or a specific blocker. Coordinator reviews all three results before assigning kernel changes, shared DTS integration to Boot, diagnostic identity, USB VID/PID provenance and a single gated build. No invented identifiers. No shell by default.

Userspace 30ca68eb is retained for integration. Display 4909839c awaits evidence of a usable live framebuffer. DP, GPU acceleration, wireless, VPU, battery and charging stay paused.
