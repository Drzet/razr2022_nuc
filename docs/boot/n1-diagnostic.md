# N1 offline diagnostic kernel: implementation and consumer contract

Assignment [0a01ee9bbc250f46617d51e28bfe0ad90bdcfe87](https://github.com/Drzet/razr2022_nuc/blob/0a01ee9bbc250f46617d51e28bfe0ad90bdcfe87/docs/NEXT_TASKS.md). Starting Boot 9f6ce20e5c7824be035b5e00d3b9b3c783354ee5. This is an N1 working record, not coordinator acceptance or hardware permission.

## Source and reuse

- Kernel branch razr/oneli-n1 starts at accepted USB integration 01ace3b60993646b34e4dc3d38fd857834621a49; source commits 16941dfb2e2ec3e1f0e0daa27b6f0eac80adadbb and [991ea663ec98b8660f43aa2fa790b635dd4b6d2d](https://github.com/Drzet/linux/commit/991ea663ec98b8660f43aa2fa790b635dd4b6d2d). Only five adapter/transport/linker files changed. No DTS, USB driver, direct-QEMU branch or generic OF changes. Approved native DTB SHA256 4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065; DTS SHA256 b1fa8f956052cd8f80f039ee59df4f0332c9201095d193baf57a6554c3aa0402; PTN3222 source SHA256 776df3e6b1314e405486f06c29b2c25bbf212cf3c8ad6170c6c6dc4655e2d731.
- Reuse [Round 46 review](https://github.com/Drzet/razr2022_nuc/commit/f41dea7d71c1b78aed882f063584025e94bc3b7b), recovered PVT3 property report 6826cea0ba7b824df454936af2fa1aa8c51481ea (blob daf106300b923a55f9d7c03cde0af7c2508e44c1), vendor Cape source pin 90fa7be1db5bd47202673d4431408659149a7359 from R46, retained metadata c0a2ae91156f14d9000c9a159cd3178fd31fbb0b, approved USB integration evidence and corrected ELF stack checker. No source-proven correction to the status-9 policy and no broad repeated firmware audit. Existing native adapter GPL-2.0-or-later, existing Linux sysfs/read-only status transport; no new generic subsystem. Pinned fs/pstore/ram.c and drivers/of/platform.c inspected for driver probing and automatic reserved-memory device creation.
- Existing v1 status report remains two u64 words at the last 16 bytes of the 262144-byte output section. Separate initialized writable eight-byte reason section after output, outside init and BSS, retains reason after fallback. No change to transaction output capacity, seed retirement, chosen/memory/reservation policies, fallback pointer or validity calculation. Extra linked storage/code can shift Image footprint; existing placement gate continues to use actual _end. The root shape check is split without changing original short-circuit order; seven reservation return sites remain terminal. First reason written once, normalized before fallback, copied out of wiped scratch via result and permanent word. The actual failing handset site is not established.

## Frozen proposed producer interface (subject to verified delivery)

Old /sys/firmware/oneli_fdt_status remains exactly ASCII `v1 S V\n`. Additional read-only /sys/firmware/oneli_fdt_reason exactly `v1 S V R\n`, canonical decimal, no extra fields or raw values, immutable after early selection. Emit same detail in separate late_initcall printk after logging available. Same status S=0..12 and valid V=0/1. R=0 for non-9; R=1..12 only for a known first executed status-9 site; R=13 means unknown/unrecognized site and is not a timing reason. For genuine status9 V=1. Unknown normalization explicitly tested; consumers reject 9/0, 9/1/0, 9/1/13 and inconsistent or malformed records. Retain exact-release uname gate and bounded nofollow read checks in later Userspace work; no phone PID1 changed here. For future reason timing, reuse R46 slots 2..13 for R1..R12; unknown is observation failure slot0, not a new timing slot. Existing timing overhead remains provisional.

| R | First terminal predicate |
|---:|---|
| 0 | S != 9; no unsupported reason |
| 1 | root chosen/reserved-memory shape, aliases, missing/multiple nodes |
| 2 | DDR region children |
| 3 | DDR region extra keys |
| 4 | active mem-offline |
| 5 | firmware/efi path |
| 6 | no-reg/no-size placeholder metadata |
| 7 | formerly unallocated placeholder with size |
| 8 | unsupported dynamic pool grammar |
| 9 | formerly unallocated placeholder with reg |
| 10 | ramoops span or property whitelist |
| 11 | static reservation extra keys / splash metadata |
| 12 | unsupported compatible on disjoint fixed reservation |
| 13 | unknown/unrecognized status-9 site; reject for timing |

No loader tree, node/property contents, physical values, offsets, identifiers or secrets in new interface.

## Persistence safety decision

PVT3 offline report has ramoops_mem reg 0xae000000 + 0x60000, no-map flag, record/console property lengths 4. R46 pinned vendor source supplies source values 0x20000 record and 0x40000 console, not verified live values. Original adapter deliberately treats ramoops as an exclusion only: it checks span and key whitelist, not actual record/console layout, and native selection does not activate a driver. A duplicate template reservation would hit existing overlap policy. On fallback, of_platform_default_populate_init can create a platform device directly from stock reserved-memory. Pinned ramoops_probe parses platform resource and sizes and initializes persistent RAM zones before pstore registration. No independently proven live exclusive mapped extent/layout on both paths, including rejected/partially invalid loader inputs. Do not assume fallback is protected by adapter validation or write a probe marker.

Use explicitly permitted no-write fallback: leave native template and exclusion policy unchanged; compile out PSTORE_RAM and EFI_VARS_PSTORE for N1, keep PSTORE_CONSOLE/PMSG/FTRACE/BLK off. ACPI_APEI selects PSTORE, so retain generic core and APEI, not an unrelated ACPI policy change. Scope is no ramoops/EFI-variable pstore writes, not a claim about every non-pstore driver or arbitrary ACPI systems. Synthetic DT-only QEMU requires no registered backend and an empty read-only pstore mount. Check no ramoops built-in/module/probe, verify config delta and unchanged USB. Ramoops tests include absent, invalid reg, duplicate, Image overlap, wrong address/extent, malformed layout and missing/malformed no-map; some intentionally still pass exclusion-only policy, which is why binding remains disabled. No change to stock layout or memory reservation rules, no new persistence test on handset.

## Tests and CI

Harness [b7b1ef443d251143ab0f9da7613c0c050d1a13fb](https://github.com/Drzet/razr2022_nuc/commit/b7b1ef443d251143ab0f9da7613c0c050d1a13fb) plus config and QEMU correction 7bb7ed606eac289788c6ff3d7ade6e57c772f8c2; combined workflow [0a766d154c7b5decedb015c36d6bcb2770397031](https://github.com/Drzet/razr2022_nuc/blob/0a766d154c7b5decedb015c36d6bcb2770397031/.github/workflows/boot-oneli-pi-native-r39.yml). This replaces the prior USB-integration build workflow on razr/boot without rewriting accepted artifacts.
- [49282744499](https://github.com/Drzet/razr2022_nuc/actions/runs/49282744499) cheap configuration rejection: APEI selects PSTORE and cross-libc enabled CC_CAN_LINK. No full compile. Corrected to backend-only disable, defer cross-libc/QEMU until after native build.
- [49283024500](https://github.com/Drzet/razr2022_nuc/actions/runs/49283024500) superseded/cancelled before configuration or full compile.
- [49283148024](https://github.com/Drzet/razr2022_nuc/actions/runs/49283148024), job 151631048333: syntax and source identity, olddefconfig/delta gate, DTB/binding compilation, GPIO7/USB graph, schema/negative controls, native transaction host and sanitizer gate, and focused native PI compilation all passed. Single combined native Image/modules compilation is in progress; final link, archive and QEMU results pending. No final pass claimed. Original 59 normal/sanitizer controls replay baseline and candidate, compare exact status/valid and selected output digests. New targeted controls exercise all 12 codes, success, early failures, first precedence, unknown normalization, source/output preservation and region controls. QEMU PID1 is synthetic fixture only; use exact compiled native Image, virt DT-only identity and injected root rejection paths, verify old/new sysfs records and no registered pstore backend. Native selected success is host-model evidence only. Use corrected native_link and native_stack gates and additional N1 live backing check; preserve vmlinux, all stack records, Image, DTB, config, full modules and release manifest before postchecks.

## Portable reproduction

Use exact workflow, Ubuntu 24.04 host, authenticated GitHub access. Kernel checkout 991ea663ec98b8660f43aa2fa790b635dd4b6d2d and project checkout 0a766d154c7b5decedb015c36d6bcb2770397031. Historical R41 artifact 16652458123 ZIP SHA256 a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279, config SHA256 419b2603ab45a0d318482925a39a4ad6071b10e30bb8c33d7991a57612271aa3 (identical to accepted USB config). Accepted USB artifact 16698690747 remains untouched. Workflow contains exact checkout pins, dependencies, SHA verification, configuration, schema, host controls and ARM64 build commands. Do not install cross-libc before configuration. Do not fetch firmware. Only after cheap gates, compile combined Image/modules with KCFLAGS=-fstack-usage and run modpost/modules_install. Keep archive on checker failure; repair and replay against exact retained binary before any new build. Verify release and archive digest/CRC/manifest against actual output; then report both SHAs and evidence to coordinator.

Hardware HOLD. No handset, firmware downloads, phone image packaging, merges, promotion or dependent Userspace implementation. No actual status9 site or boot success on handset known.
