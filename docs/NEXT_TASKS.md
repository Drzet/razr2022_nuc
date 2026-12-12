# Oneli round 4 · diskless USB serial RAM diagnostic · 12 December 2026

**Userspace first, then Boot.** Boot may prepare the packer and test it with fixtures in parallel. The actual pack must consume the verified Userspace delivery below. Each owner has separate files and a fixed interface. No new kernel compilation, edits to Drzet/linux, producer reruns, rootfs, firmware, release publication or handset operations.

Read [rules](../AGENTS.md), [accepted inputs](STATUS.md) and [workflow](WORKFLOW.md) on the same coordinator main revision. Use the exact project bases below. Check newer commits before pushing. Update your canonical handoff, retaining past evidence. Report main and delivery SHAs, tests, run, artifact IDs, sizes, digests and limits.

| Owner | Project branch | Input and handoff |
| --- | --- | --- |
| USB | `razr/usb` | [196f368f](https://github.com/Drzet/razr2022_nuc/blob/196f368fc0b1d261a0a964ef7dfb4d382275ee21/docs/handoffs/2026-10-13-usb-tenth-round.md) |
| Display | `razr/display-earlycon` | [4909839c](https://github.com/Drzet/razr2022_nuc/blob/4909839c7d2069d0a5c0844c610de6e84174f98a/docs/handoffs/2026-10-17-display-earlycon.md) |
| Userspace | `razr/userspace` | [1f08e6ba](https://github.com/Drzet/razr2022_nuc/blob/1f08e6ba0e458aaec9a818d550f55ffe763c1e48/docs/handoffs/2026-10-11-userspace-debian.md) |
| Boot | `razr/boot` | [97f8fe2e](https://github.com/Drzet/razr2022_nuc/blob/97f8fe2e9bfd88c09b4ed165d99505c96a814abb/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) |
| Power | `razr/power` | [a963ed40](https://github.com/Drzet/razr2022_nuc/blob/a963ed4077cac414651e417e76a4a578f2850a02/docs/handoffs/2026-10-12-power-fifth-review.md) |

## Fixed interface and private bench scope

Both agents consume the release/ tree of [producer 16613391660](https://github.com/Drzet/razr2022_nuc/actions/runs/48963434302/artifacts/16613391660) unchanged. Check the original ZIP digest in STATUS before extraction, release manifest and source identity. The fallback partial/ tree is not an input. Never mix older modules, hard-coded 1179 counts or old release strings with this build.

For this owner's isolated, non-distributed private bench test only, accept the [pid.codes shared test pair](https://pid.codes/1209/0001/) 1209:0001. **Non-unique, private testing only. Never use outside testing or for redistribution, sale or manufacture.** Carry that warning anywhere the pair is referenced. This is registry permission only, no USB-IF approval or exclusive allocation claimed. Pass IDs explicitly only at private test packaging time. No production defaults or public image with those values. If CI artifacts are publicly accessible, deliver the generic validated payload and an offline local finalizer for coordinator use instead of uploading an ID-bearing image.

Native command line retains the accepted UART and init arguments. Append razr.usb_diag=1 and explicit razr.usb_vid and razr.usb_pid in 0xNNNN form for the private test. No hard-coded UDC, interactive shell, QEMU poweroff argument or extra functions. No charging or power-policy edits. Keep the existing configfs power defaults for offline validation, record them as declarations only and flag for review before handset use.

## Userspace — active · deliver matching early archive

On razr/userspace from 1f08e6ba, adapt the opt-in scripts, tests and scoped automatic validation. Keep historical validators intact. Consume the new identity and checksums from STATUS. Verify all 1175 module hashes, inventory, release, ELF/ABI and required dependency orders. Reuse the pinned static BusyBox verified in Boot preflight, checking the actual ARM64 applets. Regenerate resident init with the matching PCI module, then stage the ACM archive using the existing helpers. Preserve PID 1, QEMU shutdown guard and resident hold.

Implement the reviewed IAD parent EF/02/01 and max_speed high-speed before binding. Verify readback with kernel formatting, one ACM function and dynamic ttyGS number. Test failed attribute writes/readback, missing/delayed UDC, disconnect and reconnect, no host, disabled mode, Linux marker, release and log replay. Keep the diagnostic output-only. Check /dev/kmsg and timeout behaviour with the actual BusyBox where possible.

Deliver a single artifact with root-level radio-usb-acm.cpio, radio-usb-acm.cpio.gz, usb-acm-inputs.json and SHA256SUMS. Include producer run, artifact and digest, kernel commit and release, Image/config/DTB, BusyBox, init, module hashes and order, raw and compressed digests and tested Userspace SHA in metadata. Verify gzip, newc and matching module bytes. Run diskless QEMU with the exact producer Image and staged gzip for shutdown and resident hold, including a bounded no-controller case with synthetic fixture inputs. Retain logs, separate host mocks from QEMU and make no USB enumeration claim. Pin successful run, artifact and ZIP digest in the handoff.

## Boot — active · packaging only

On razr/boot from 97f8fe2e, record the completed producer result in your handoff. Reuse existing v2 layout and independent parser plus AOSP 7209a7164f1772db43f92928012c86a00f6202ff. Create a separate USB2 packaging path. Validate changed Image size, cmdline, release and metadata against exact new inputs. Keep the old v2 path intact. No changes to producer or recovery workflows.

Read the Userspace handoff for a completed Round 4 delivery. Verify its exact tested SHA, successful CI, QEMU markers and artifact hash before binding inputs. If pending, finish fixture checks and report the remaining dependency. Never substitute branch HEAD, an old ramdisk or mock input for the delivery.

Verify all three embedded payloads, ARM64 header, DTB, newc members and ABI, v2 fields, alignment, padding and legacy ID. Independently unpack and repack byte-identically. Record bootloader addresses as structural templates only. Provide an offline reproducible unsigned RAM-only package or finalizer per private bench restriction above, hashes, host verification and stock-return requirements. No flash instructions. No automatic release. Coordinator will verify final bytes before any device decision.

## Paused

USB, Power, Display, DP, GPU, wireless, VPU and charging stay paused. Bring unresolved dependencies to the coordinator. A fastboot response or COM port alone does not demonstrate Linux userspace execution.
