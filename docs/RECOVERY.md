# Round 47 • Oneli recovery and native boot assessment

> Historical RAM-trial recovery record. For the installed Debian system start with the [coordinator handover](COORDINATOR_HANDOVER.md) and the [current evidence gate](NEXT_TASKS.md).

13 December 2026 · [Assignment](https://github.com/Drzet/razr2022_nuc/commit/24f898aebb7a40f7cbba9924e1cd22db7d8a3a8c) · [Clean-host setup](PORTABILITY.md)

**Decision — continue offline with a matched native tree and path-based overlay. Hold handset writes.** A recovered after manual Fastboot intervention. That exercise changed slot metadata only. It did not demonstrate partition restoration, recovery from a hung mainline kernel or automatic fallback. Leave B untouched.

## What the recovery package establishes

The [pinned inventory](https://github.com/Drzet/razr2022_nuc/blob/c0a2ae91156f14d9000c9a159cd3178fd31fbb0b/docs/vpu/2026-10-11-public-stock-reference-manifest.md) identifies an XT2251-1 RETEU Android 14 package under RETGB. Both XML recipes identify oneli_g, CID 0x0032, U2SLS34.1-42-14-11 and e37c37-31202. The recorded handset build and bootloader suffix agree. The package info fingerprint uses oneli_g. A separately authorized read-only live check confirmed XT2251-1, carrier retgb, completed Android on A and product oneli_ge with the same build and incremental version. The system fingerprint matches the package system fingerprint (oneli_g/msi). Android did not expose a numeric CID through the queried properties. Neither a directory name nor a hash authenticates the vendor signing key.

**Full archive verified on 13 December.** All 35 members passed ZIP CRC. Both XML recipes matched MD5 for all 28 flash entries each, including 16 super chunks. A clean extraction reproduced all three previously pinned image hashes. [Member SHA-256 inventory](boot/evidence/round47-inventory.json) · [Verification procedure](PORTABILITY.md).

The package is 4,353,164,507 bytes with SHA-256 `620117217b2474411ce8f86c9a0e08d9b9fd82f42098c3ab65b1fcd6d976903c`. Both XML SHA-256 values match the [prior range record](https://github.com/Drzet/razr2022_nuc/blob/c0a2ae91156f14d9000c9a159cd3178fd31fbb0b/docs/vpu/2026-10-11-public-stock-boot-dtbo.md). The package vbmeta rollback index is 30. The handset's stored indexes have not been compared. The offline checks verify file integrity and three salted [AVB](https://android.googlesource.com/platform/external/avb/+/master/README.md) descriptors. They do not predict unlocked bootloader policy.

| Image | Both slots, bytes per GPT and Fastboot | Stock file bytes | AVB hash coverage, bytes |
|---|---:|---:|---:|
| boot | 100,663,296 | 100,663,296 | 48,246,784 |
| vendor_boot | 100,663,296 | 100,663,296 | 14,311,424 |
| dtbo | 25,165,824 | 24,117,248 | 913,898 |

The DTBO size difference is present within one stock package. Its GPT contains 6,144 sectors of 4,096 bytes per DTBO partition. Both XML recipes reference the same 23 MiB image (MD5 `fff11d61fada54bcbb5cfc47dc1823c8`). The AVB footer at file end gives the same original length as vbmeta. Preserve the exact bytes. No basis to resize or relocate the footer. The treatment of the final 1 MiB by the device flasher remains untested.

**Neither XML is a minimal recovery procedure.** Both replace GPT, bootloader, radio, verification metadata, recovery and shared super among other partitions, and erase carrier and other state. flashfile also erases userdata and metadata. servicefile omits those two erases but cannot guarantee data preservation. The XML contains unsuffixed names. Never execute it as a slot-specific script.

## Live A versus the archive

The pinned vbmeta image has one chain descriptor for vbmeta_system, which has no further chains. Per [AOSP AVB digest calculation](https://android.googlesource.com/platform/external/avb/+/master/avbtool.py#2690), SHA-256 covers 5,056 + 2,368 bytes of AVB structures in order, excluding partition padding. The [offline computation](../scripts/oneli_vbmeta.py) and the approved 13 December ADB read of ro.boot.vbmeta.hash_alg, size and digest agreed exactly.

- Combined length 7,424 bytes
- SHA-256 `9fd6870b79ac2e5a9280e8f9186ec76423496d1192c742e4d6f7fc30e1278e7a`

This ties the stock boot, vendor_boot and dtbo descriptors to the verification metadata reported by A. The different product labels do not imply different AVB metadata here. Orange boot state means this is not an authenticated measurement of all installed partition bytes. No readback of B, rollback storage, active firmware contents or bootloader partitions was obtained. No restoration trial was run. Use the exact same-build files as the leading recovery candidates. Keep the broader factory XML workflows out of a limited trial.

## Native delivery experiment

[Kernel source](https://github.com/Drzet/linux/blob/87a3382fb72119e68536469e615ea9bc8d94f3e0/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts) · [Boot evidence](https://github.com/Drzet/razr2022_nuc/blob/f41dea7d71c1b78aed882f063584025e94bc3b7b/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) · [AOSP vendor boot](https://source.android.com/docs/core/architecture/partitions/vendor-boot-partitions)

Reassembled the two pinned v4 payloads from their sections and 4 KiB alignment. The result matched the original bytes through the AVB original length, excluding the external AVB areas. Boot lengths in order are 1,584 header, 46,854,172 kernel, 1,380,093 generic ramdisk and 4,096 signature. Vendor lengths are 2,128 header, 13,335,589 ramdisk, 958,962 concatenated DTBs, 108 table and 85 bootconfig. A single 108,326-byte diagnostic DTB is smaller than the existing DTB area. Its size alone cannot prove selection. Recompute the table and bootconfig offsets whenever DTB or ramdisk sizes change.

Host experiment with pinned fdtoverlay and the exact native DTB from Test 9 (SHA-256 `a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2`).

| Base | Overlay | Observed |
|---|---|---|
| Motorola base 0 | Motorola PVT index 3 | Success, [known composed output](boot/evidence/oneli-stock-composed-pvt3-2026-12-13.json) matched |
| Native diagnostic | Same PVT | FDT_ERR_BADOFFSET, no /__symbols__ |
| Same native diagnostic | Synthetic root target-path and marker only | Success, marker appeared in output |

This rules out using that unchanged stock overlay in the tested host composition. Compiling symbols alone would not create missing Motorola target nodes. The positive control tests libfdt only. No Android table, bootloader selection or hardware initialization was exercised.

**Preferred offline design.** Evaluate a native base with Motorola-compatible selection metadata and a minimal paired PVT overlay that targets paths. Preserve the distinction between root IDs and table fields. Stock base 0 reports MSM 530/65536, board 0/0. Index 3 carries the PVT board pair 0x45/0xc000 inside the overlay while table IDs are zero. Test competing variants, malformed inputs and ambiguous matches. A full PMIC match to suppress overlays is unproven. Do not copy Diting IDs, erase DTBO or assume the raw fallback. [Diting](https://github.com/royka1/diting-ubuntu/blob/e6dca265ed0dc253b1ff2880064ba22cd1194d77/docs/BRINGUP_STATUS.md) establishes the value of an early ACM shell on that board.

The [composed report](boot/evidence/oneli-stock-composed-pvt3-2026-12-13.json) has zero initial memory range and 54 reservation children, including dynamic and secure regions. Native delivery still requires proof of usable RAM, firmware carveouts, chosen/initrd bounds and no overlap after fixups. Review the early adapter hook and disable substitution for a future direct-tree build. A PID 1 that only reports adapter status cannot establish native handoff. Require a live marker, kernel release, controller state and logs.

## Static memory comparison

Using the pinned project DT parser against the exact diagnostic DTB and [sanitized composed PVT3](boot/evidence/oneli-stock-composed-pvt3-2026-12-13.json), 39 active native fixed spans have zero internal overlap pairs. The union covers 32 of 35 nonzero fixed stock ranges. It covers 32 of 34 stock no-map ranges with native no-map reservations. [Full range comparison](boot/evidence/round47-spans.json).

| Missing stock span | Start | Length | Stock no-map |
|---|---|---|---|
| splash_region | 0xb8000000 | 43 MiB | no |
| mmi_annotate_mem_region | 0xadfff000 | 4 KiB | yes |
| ramoops_mem | 0xae000000 | 384 KiB | yes |

Preserve these exclusions in the direct-tree design unless firmware ownership is shown to end. Range coverage does not prove equivalent semantics or exhaust live allocations. The test excludes 14 size-only pools and five placeholders. Account for bootloader allocations and the correct memory node before trusting early memory setup. Reuse the [adapter analysis](https://github.com/Drzet/linux/blob/87a3382fb72119e68536469e615ea9bc8d94f3e0/arch/arm64/kernel/pi/oneli-fdt-test.h), including existing splash and ramoops exclusions, without relying on substitution. Its stock input check expects moto,oneli while the native root uses motorola,oneli.

## Recovery decision before any trial

1. Confirm handset compatibility, known stock inputs and an independent recovery copy accessible from the test host. Preserve identity, calibration and wanted data. Review rollback and verification constraints. Stop if unresolved.
2. Require a matched plan and a rollback matrix. Temporary kernel iteration with persistent vendor_boot_a and dtbo_a would require restoration of both before normal Android reboot. A fully matched persistent set would additionally require boot_a restoration. These are candidate change sets only. Never assume a stock kernel can boot the experimental vendor pair.
3. Review a direct return to bootloader Fastboot and hardware-key fallback with host detection. Observe mode, product and active slot before any restoration. Restore only approved changed partitions with checked same-build inputs. Stop on any error or unexpected mode. Verify Android slot, build and boot completion after recovery. No reliance on B, no blanket XML, no bootloader, radio, vbmeta, super or userdata changes.
4. Obtain specific owner approval for the reviewed trial and recovery sequence. Require a time bound, a host capture plan and explicit failure handling. A timeout does not identify a boot stage.

Only the owner-approved ADB metadata comparison accessed the phone during this assessment. No reboot, flash, signing, unlock, slot switch, reset or kernel build. The previous manual B trial is historical evidence.
