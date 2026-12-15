# Oneli project status · 14 December 2026

[Codex relay (Sol) takes over coordination](COORDINATOR_HANDOVER.md). Coordinator pi advises on blockers, stalls and strategic decisions.

First target remains an interactive USB ACM shell in RAM on A.

## Offline N1 · Accepted for host and ARM64 QEMU scope

Boot6 delivered [kernel `991ea663`](https://github.com/Drzet/linux/commit/991ea663ec98b8660f43aa2fa790b635dd4b6d2d) and the [canonical N1 handoff](https://github.com/Drzet/razr2022_nuc/blob/c227e40a09ef622e883e70f7d503ed2e1fc8fc02/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). The full ARM64 build, module installation, USB linkage, backing and stack checks passed. The original QEMU job stopped before guest entry because of a missing ROM. [The retained-image replay](https://github.com/Drzet/razr2022_nuc/actions/runs/49291810392) passed with the same kernel Image and synthetic initrd, with no rebuild. [Recorded controls](https://github.com/Drzet/razr2022_nuc/blob/c227e40a09ef622e883e70f7d503ed2e1fc8fc02/tests/boot-single/n1-results.json) returned status/valid/reason 4/1/0, 9/1/3 and 9/1/4. The host and sanitizer checks covered all 12 known rejection reasons and preserved the status ABI and fallback decisions.

Accepted release **7.3.0-rc6-g991ea663ec98**, [candidate 16752336016](https://github.com/Drzet/razr2022_nuc/actions/runs/49283148024/artifacts/16752336016), [replay evidence 16751873570](https://github.com/Drzet/razr2022_nuc/actions/runs/49291810392/artifacts/16751873570). Boot6's archive verification, GitHub's reported archive digests and the replay's candidate identity check agree. The [consumer contract](https://github.com/Drzet/razr2022_nuc/blob/c227e40a09ef622e883e70f7d503ed2e1fc8fc02/docs/boot/n1-diagnostic.md#frozen-proposed-producer-interface-subject-to-verified-delivery) adds the read-only `/sys/firmware/oneli_fdt_reason` record. Ramoops and EFI-variable pstore backends remain disabled because safe live reservation ownership and layout were not established. The actual handset rejection site remains unknown. The offline Userspace diagnostic consumer is accepted separately below.

## N1 Userspace consumer · Accepted for host-only scope

Userspace 4 delivered [implementation `36d8f6f8`](https://github.com/Drzet/razr2022_nuc/commit/36d8f6f8b0bc4c756915b47a4823cf6d313d7edf) and the [verified handoff](https://github.com/Drzet/razr2022_nuc/blob/a39c4726234c573df5ce8b40bb0572650d78f5fd/docs/handoffs/2026-10-11-userspace-debian.md). The [host CI run](https://github.com/Drzet/razr2022_nuc/actions/runs/49293759544) passed, and the [retained evidence](https://github.com/Drzet/razr2022_nuc/actions/runs/49293759544/artifacts/16754181619) matches the reported digest. The implementation is confined to host fixtures and CI. Its exact-release gate, bounded record reads, status/reason agreement and Round 46 timing mapping were verified against the assigned scope. The handoff records 454 normal and 454 sanitizer checks, including malformed inputs, worker timeouts and timing boundaries. The three accepted producer controls map to slots 14, 4 and 5.

The provisional historical timing overhead and tolerance remain uncalibrated for N1 on the handset. No phone PID 1 or deployable image was produced. The combined preflight has since been accepted below. Stock pstore readback is optional for this path with persistence disabled.

## N1 end-to-end preflight · Accepted for ARM64 QEMU scope

Verified [Userspace handoff](https://github.com/Drzet/razr2022_nuc/blob/bfecd5d4ac96fee00b556663baa7d0c7be3eb696/docs/handoffs/2026-10-11-userspace-debian.md), [CI run](https://github.com/Drzet/razr2022_nuc/actions/runs/49299139705), [evidence archive](https://github.com/Drzet/razr2022_nuc/actions/runs/49299139705/artifacts/16759780144) and four-file change scope. The retained N1 kernel and actual ARM64 diagnostic PID 1 passed all eight guest cases, covering the three producer controls, invalid or unavailable records, release mismatch, worker timeout and restart failure. The guest exercised the full 15-second missing-record delay and the retry interval. The longer cases verified absolute deadline selection without waiting their full delay. No deployed Motorola payload, physical Fastboot return, handset timing calibration or handset rejection reason was established.

The temporary RAM feasibility review has since been accepted below.

## N1 temporary RAM feasibility · Offline review accepted

Boot6's [feasibility review and recovery matrix](https://github.com/Drzet/razr2022_nuc/blob/a555411ffca1f416e408030932ee01082c2f9ce0/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) is verified at a docs-only commit. Prior temporary v4 boots on stock A support a conditional offline path that retains stock vendor_boot and dtbo. The QEMU diagnostic executable is emulator-only. A handset-specific consumer, private payload verification, automatic storage-write review on both DT paths, restart endpoint, local recovery access and timing calibration remain open.

The read-only storage and restart audit is accepted below. Hardware remains on hold. Historical Android return and manual slot recovery do not establish intentional N1 Fastboot return or forced recovery from a hang. The recovery bounds are proposals and require separate review and owner approval before any trial.

## N1 retained-kernel audit · Accepted for static scope

Boot6's [storage and restart audit](https://github.com/Drzet/razr2022_nuc/blob/36bcb5fe00f0399ccecce28d5396d6f2426cc043/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) reviewed the exact retained build, selected native DT and projected stock fallback. It found no established automatic partition write under the reviewed static conditions with modules withheld. Hibernation resume before PID 1, combined archive contents and effective boot arguments, live fallback MMC/EFI, and SCM state handling still require review. A userspace check cannot rule out a pre-init write.

Use ordinary restart and the historical stock Android A return for design. Actual N1 handset return remains unverified. Intentional direct Fastboot return is out of scope for this retained kernel. The [next offline assignment](NEXT_TASKS.md) develops and tests the handset-specific consumer without assembling a boot image. Packaging and hardware remain on hold.

## N1 handset diagnostic consumer · Accepted for offline host and static ARM64 scope

Verified [unchanged consumer source](https://github.com/Drzet/razr2022_nuc/commit/4d91f0b53259e737e63c89cc44a09580c79a3c3e), [canonical handoff](https://github.com/Drzet/razr2022_nuc/blob/af9c7a008a089aed0ad626a721d08e07349a1307/docs/handoffs/2026-10-11-userspace-debian.md), [successful corrected CI](https://github.com/Drzet/razr2022_nuc/actions/runs/49316801767) and [text evidence digest](https://github.com/Drzet/razr2022_nuc/actions/runs/49316801767/artifacts/16768236383). Reused 82 normal and 82 sanitizer passes. Static AArch64 compile/link, strict imports, stack protection, ELF exclusions and embedded release/record checks passed. The binary digest is CI-produced; no executable was published or independently rehashed. No runtime verification of the handset-specific executable is claimed.

On the current coordinator host, I independently hashed the retained stock archive, stock boot/vendor_boot/dtbo files and historical Test 5 template. All five matched the pinned [Boot feasibility record](https://github.com/Drzet/razr2022_nuc/blob/a555411ffca1f416e408030932ee01082c2f9ce0/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). The private-input preflight is recorded below. Exact live loader handoff, recovery behavior and owner approval remain open. No boot image assembly or handset operation is authorized.

## N1 private-input preflight · Layout verified, static policy review open

Boot6's [local checklist](https://github.com/Drzet/razr2022_nuc/blob/0a5806d1ccc0d9f8b7c0f1860561b82399864173/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) was completed offline. On the coordinator host, the expected v4 sections and digests matched. The single PLATFORM fragment and complete legacy LZ4/newc streams parsed in memory. The historical generic archive had 21 members and supplied the verified executable root init. The vendor archive supplied no root init. With the expected vendor-then-generic order, there were no conflicting paths, unresolved links or executable modprobe path. The three additional executable-mode vendor entries are ELF objects. Their archive aliases were resolved and none matched the reviewed kernel helper or alternate init paths or was named by the inspected init/service definitions. The approved consumer does not launch them. Vendor modules are present, but no executable module loader was found in the inspected composition.

The stock and Test 5 header argument fields matched. Local in-memory DT composition reproduced the pinned stock reference hash. The inspected static inputs contained no targeted resume, alternate init, module-helper, EFI/ACPI or SCM dump overrides in the first-pass classification. The source-based follow-up classified all 21 stock-reference DT arguments and all four vendor-header arguments. The static sources showed no conflicting assignments. The firmware search override points to a directory absent from the reviewed archives. It changes lookup, not whether a driver requests firmware. The review found no static resume target or executable init override. Fault-time logging and reset policy affect timing interpretation. Static inspection is accepted for the reviewed composition. Driver binding and the actual loader-supplied arguments remain runtime questions. The retained N1 kernel does not parse bootconfig. Actual loader order, effective live boot arguments and firmware-side storage behavior remain unverified. The local hardened consumer is qualified below. Handset operations remain on hold.

## N1 local consumer · Distinct Debian build accepted for offline packaging checks

The [toolchain review](https://github.com/Drzet/razr2022_nuc/blob/7698090e28551d1f69261a1a3e52a6a6acb764c6/docs/handoffs/2026-10-11-userspace-debian.md) pins the Ubuntu CI package set. The coordinator host is ARM64 and has no existing Ubuntu amd64 build environment. I qualified the distinct local Debian build instead of treating it as identical to the CI build. Two clean temporary builds of the unchanged source with explicit strong stack protection both produced **712616 bytes**, SHA-256 `246f64500d1a10dcdbf527b2bd9e956635d18cf1ddb66ff7e302535edd03d8dd`. GCC 14.2.0-19, binutils 2.44-3, libc 2.41-12+rpt1+deb13u4, libgcc 14.2.0-19 and headers 1:6.18.50-1+rpt1. Compiler specs SHA-256 `590b57fd3355d2e718617aeb11b1b9b7702fb507d23b8d2843ad214ab13c5220`. The original compile flags plus explicit strong stack protection and original link flags were used.

Both builds passed strict imports, static ELF and marker checks with stack guard and failure call relocations. The existing 82 wrapped cases also passed when compiled statically with the hardened driver and executed on the ARM64 host. Their log matched the prior host evidence hash. This validates the wrapped fixture and static standalone output, not runtime execution of the unwrapped consumer. Temporary executables were deleted. The [next assignment](NEXT_TASKS.md) validates the offline pack/unpack method with synthetic inputs. Handset packaging and operations remain on hold.

## N1 packaging method · Accepted for synthetic scope

Boot6 delivered the [synthetic method test and protocol](https://github.com/Drzet/razr2022_nuc/blob/78fdecf4df554c510943d7a57570c2d72b2d1fe3/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). I independently reran the pinned fixture and tools on the coordinator ARM64 host. The deterministic fixture digest and full test log matched Boot6's result. Independent AOSP and libarchive checks passed, all 20 negative controls were rejected, and temporary files were removed. This exercised synthetic inputs only.

The historical wrapper is bound to the earlier R43 producer and consumer. The [next offline assignment](NEXT_TASKS.md) adds and tests a narrow immutable N1 identity binding without modifying the shared builder or historical pins. No actual handset image assembly or device operation is authorized.

## N1 packaging identity binding · Accepted for synthetic scope

Verified [Boot6's immutable wrapper and handoff](https://github.com/Drzet/razr2022_nuc/blob/6bc50990b5804f735cb4bba60331dfd58d206b86/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). I independently replayed both pinned suites on the ARM64 coordinator host. All 26 identity and 20 method rejection checks passed, with log hashes matching the originals. Shared builder and historical R43 pins were unchanged.

Private offline assembly and independent unpack are now the next coordinator tasks, within the existing offline authorization. Actual positive input verification and packing have not run. The retained [GitHub producer artifact](https://github.com/Drzet/razr2022_nuc/actions/runs/49283148024/artifacts/16752336016) is accessible through GitHub but is not verified as a local file on the coordinator host. Device use, calibration payloads and deployment remain on hold.

## N1 private offline candidate · Assembled and independently verified

The coordinator retrieved retained [artifact 16752336016](https://github.com/Drzet/razr2022_nuc/actions/runs/49283148024/artifacts/16752336016) locally and verified the archive SHA-256. The recreated hardened consumer matched its accepted digest. The [immutable packaging wrapper](https://github.com/Drzet/razr2022_nuc/blob/6bc50990b5804f735cb4bba60331dfd58d206b86/scripts/package_oneli_n1.py) passed pack and a separate saved-file verify. Independent AOSP unpack, raw archive comparison and libarchive agreed. All 20 non-init archive records were unchanged. The private unsigned image is **37470208 bytes**, SHA-256 `c841031d86bcd4fa4e4ae4c719efdb3431e631785304627ae092b7e4d007ff08`. Kernel offset and length are 4096 and 37030400 bytes. Ramdisk offset and length are 37036032 and 433665 bytes. The image, manifest and verification report remain local.

This accepts the artifact for offline format and identity only. No hardware use, image publication, calibration payload or device operation. Actual loader handoff, handset timing, ordinary Android A return and key recovery remain unverified.

## Stock recovery readiness and proposed combined N2 review

The coordinator rehashed the private N1 candidate and confirmed the saved size and hash. The retained recovery copies were previously matched to their pinned hashes. Debian ARM64 Fastboot and its missing library were staged privately and `fastboot --version` passed on the coordinator host, without contacting the handset. Stock A compatibility, current slot and update state, matching USB recovery detection, and the physical-key fallback remain unverified for this run.

The [splash proposal](https://github.com/Drzet/razr2022_nuc/blob/b453e28bc66048574cd7be222afe502869aa4141/docs/display/splash-autorefresh-probe.md) reports seven emulator memory cases. Astra recommends evaluating a combined N2 that retains N1 reason/timing and adds an independent display-probe outcome. The [assigned review](NEXT_TASKS.md) is offline and read-only. Keep N1 unchanged. A dark display alone cannot determine whether the probe wrote, was skipped or failed to become visible. No kernel build or device work is authorized by this review.

## Combined N2 design review · Accepted for offline design scope

Boot6's [review](https://github.com/Drzet/razr2022_nuc/blob/b9da36898c070d16cbeffc024b43704d073f7d65/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) found that the proposed splash probe misses some overlapping reservations and can mistake an anonymous native exclusion for proof of framebuffer ownership. It also found that the secondary probe result is not externally observable on a dark handset without a separate transport. The unchanged patch is not eligible for handset use. Any later implementation must fail closed when ownership is unresolved and preserve the N1 reason and timing contract. The verified N1 image remains unchanged.

The owner requested that stock hardware qualification proceed. Read-only ADB confirmed the expected SKU, active slot A, completed stock Android boot, expected build and matching AVB digest and metadata. Android did not report snapshot/update status through the available queries. Verify bootloader mode, stock slot and snapshot state during the recovery rehearsal before returning to Android A. No experimental image is involved in this rehearsal.

## Stock A recovery rehearsal · Passed

The owner entered bootloader Fastboot using the hardware keys. The host detected one matching Oneli in the bootloader, with slot A active, successful and bootable, and snapshot status `none`. One ordinary Fastboot reboot returned the same handset to stock Android A. ADB confirmed completed boot, expected build and matching AVB metadata 31.1 seconds after the reboot command. No experimental boot, partition write or slot change was requested. This qualifies the stock recovery path on this host. It leaves hung-kernel key recovery and experimental timing unverified. The [next offline assignment](NEXT_TASKS.md) prepares matched fixed-delay controls for later separate approval.

## N1 fixed-delay controls · Accepted for offline host and static scope

Verified the [Userspace handoff](https://github.com/Drzet/razr2022_nuc/blob/b5b979b28bbd25b0e2ff1a4f9ebae883bed477a5/docs/handoffs/2026-10-11-userspace-debian.md), [passing CI](https://github.com/Drzet/razr2022_nuc/actions/runs/49350932999), and [text evidence](https://github.com/Drzet/razr2022_nuc/actions/runs/49350932999/artifacts/16789476588). Using the matched Debian ARM64 toolchain and strong stack protection, I ran the 79 wrapped tests per control natively, with log hashes identical to CI. Two independent static builds per control were repeatable. The two closed literal controls keep exact release/identity and coherent observation gates, ordinary restart, and the single bounded retry. Standalone binaries were deleted.

- 41 s, 712632 bytes, SHA-256 `c61c6be2d6f735d061c9732bf107f9472f06e128ba08896d7b2a5c6c312849f2`.
- 379 s, 712640 bytes, SHA-256 `f01646feb1d0301982fb0d9c6006f5f22f1b4a35d4b543574b416f71a5844c12`.

The [next offline assignment](NEXT_TASKS.md) binds these exact controls to the verified private packer. No calibration image or handset run has taken place. The diagnostic image remains unchanged.

## N1 private calibration images · Assembled and independently verified

I reproduced all 45 binding rejection controls on the coordinator ARM64 host, matching the [Boot suite log](https://github.com/Drzet/razr2022_nuc/blob/d7eb27ac51adfda74eac7a166304c1fd1a31070f/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). The two accepted Debian control executables were recreated by exact digest and assembled separately with the same retained kernel and stock inputs. Separately invoked saved-file verification, AOSP unpacking and independent archive comparison passed for both. All 20 non-init records were unchanged. Distinct payloads and manifests remain private.

- 41 s image, 37470208 bytes, SHA-256 `e71ef6825e9249734b16aac1a22b7e306f39690e2ae47e332230490227c3480e`.
- 379 s image, 37470208 bytes, SHA-256 `e31512a9f4398681de8e388ec6baf6e3afb5e87a100ac919874ff00d544963ed`.

The N1 diagnostic hash remained unchanged. No handset execution has occurred. Stock A rehearsed USB modes were identified on the coordinator host. First calibration execution is ready for a separate owner decision.

## N1 first 41-second control · Clean observation

The owner authorized one temporary RAM boot of the verified short control. On the rehearsed handset and host USB path, Fastboot confirmed real bootloader mode, stock A successful and bootable, and snapshot state none. The exact 41-second image `e71ef6825e9249734b16aac1a22b7e306f39690e2ae47e332230490227c3480e` was accepted once. The only observed USB events were Fastboot departure and matching stock Android return. Host monotonic departure-to-USB arrival was **63.816 seconds**, or **22.816 seconds above the nominal control delay**, with maximum USB poll gap **0.056 seconds**. ADB subsequently verified the same handset, stock build, slot A, boot completion and matching AVB metadata. No flashing, slot change, extra event or manual recovery occurred.

This is one control observation. It does not establish timing spread, long-control linearity, uniquely separated retry windows, or the N1 rejection reason. The diagnostic image remained unused. The completed calibration sequence is recorded below.

## N1 timing controls · Four clean stock Android returns

The approved controls ran twice at each delay on the same host USB path. All four returned to the same stock Android A build with boot completion and AVB metadata verified. Monotonic Fastboot-departure to first matching Android USB arrival: **63.816 s and 63.759 s** (41 s control); **401.647 s and 401.877 s** (379 s control). Observed overhead was **22.647–22.877 s**, midpoint **22.762 s**, maximum USB poll gap **0.066 s**. No intervening USB enumeration, slot/partition operation, or manual recovery was observed. The N1 diagnostic image was not used.

For one separately approved trial on this setup, use the measured midpoint and a conservative **±5 s** operational window. The normal and nominal retry windows remain disjoint (minimum center spacing 11 s). The midpoint plus tolerance is **27.762 s**, within the 30 s budget used for the 450 s observation and 480 s escalation limits. The observed controls do not certify every loader path, retry latency or watchdog signature. Treat out-of-window, ambiguous, extra-event or manually recovered returns as inconclusive. A unique normal window provides timing evidence for a candidate slot, not proof of successful native boot or physical rejection site.

## N1 handset diagnostic · Clean RAM boot, timing candidate R3

The owner authorized one temporary RAM boot of the verified N1 diagnostic image `c841031d86bcd4fa4e4ae4c719efdb3431e631785304627ae092b7e4d007ff08` on stock A. Fastboot confirmed real bootloader mode, successful/bootable A and snapshot state none before the boot. The only observed USB events were bootloader departure and matching stock Android return. The monotonic interval was **141.470 s**, with maximum poll gap **0.054 s**. ADB verified the same handset returned to the expected stock build on A, completed boot and retained matching AVB metadata. No flashing, slot change, retry, manual recovery or unexpected USB event was observed.

**[INFERRED]** The interval is 0.292 s below the unique calibrated normal center **141.762 s** for slot **4**. Under the accepted [N1 reason table](https://github.com/Drzet/razr2022_nuc/blob/c227e40a09ef622e883e70f7d503ed2e1fc8fc02/docs/boot/n1-diagnostic.md#frozen-proposed-producer-interface-subject-to-verified-delivery), that is consistent with status 9, first reason **R3**, extra keys in the DDR region. This is timing evidence. No live sysfs record or exact key/value was captured, no USB shell was demonstrated, and the result does not establish that loosening the predicate is safe. The next work is a focused offline source/evidence review.

## N1 R3 evidence review · Accepted for offline evidence scope

[Boot6's independent review](https://github.com/Drzet/razr2022_nuc/blob/8a26877d4f1249a468f89fcbd5b71a89ca19f51c/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) confirmed the unique slot 4 timing match. The exact R3 predicate rejects extra DDR-node properties before the adapter reaches usable RAM, chosen data or reservation validation. The pinned composed stock reference has an empty DDR node. The [pinned Motorola driver](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/soc/qcom/mem-offline.c#L1539-L1624) expects a bounded family of DDR topology records with 40-byte intended records for this cell width. [INFERRED] Loader-populated records are a source-backed candidate, but no live key or value was established.

A scoped search of local retained captures did not find a usable runtime DDR observation. Claude’s loader evidence and the next combined offline assignment are recorded below. The N1 image and DDR acceptance policy remain unchanged.

## Loader fixups · Host design accepted, offline implementation assigned

[Claude's corrected LinuxLoader note](https://github.com/Drzet/razr2022_nuc/blob/9d83786c183031d8768798ae16248f883e461f80/docs/notes/claude-2026-12-14.md) identifies up to four 40-byte DDR region records, `mmi,bootconfig` and one conditional DDR type property. Rank and bank-bit property names are formed but no corresponding writes were identified. The reviewed loader path looks up `/mem-offline`; stock Cape deletes the node. The pinned vendor driver consumes DDR region records through the optional mem-offline driver for refresh-segment geometry. These observations concern the reviewed paths. The live property values and physical backing remain unverified.

Accepted Boot6's [combined offline design and host handoff](https://github.com/Drzet/razr2022_nuc/blob/5c96ebe97c4a1dc159c743334f48e4a8fcee38be/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Boot6 reports 60 cases each in normal and sanitizer runs. The coordinator independently confirmed [CI job success and the retained artifact digest](https://github.com/Drzet/razr2022_nuc/actions/runs/49373806450). The harness exercises a synthetic projection against the unchanged N1 selector, including equivalent selected output for the combined allowed metadata and rejection of active mem-offline and protected reservations. [INFERRED] Chosen status 6 and memory status 5 remain predicted gates on the handset if the relevant keys are present.

Accepted the isolated loader-fixup kernel [`f7de4e49`](https://github.com/Drzet/linux/commit/f7de4e49f6918286f511c3d980f74737b8cc349c), release `7.3.0-rc6-gf7de4e49f691`, for offline producer scope. The [canonical handoff](https://github.com/Drzet/razr2022_nuc/blob/4270961e963f82f2c89f2d2526900b7181cc316d/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) records exact retained artifacts, observed records and limitations. Independently confirmed the [ARM64 build](https://github.com/Drzet/razr2022_nuc/actions/runs/49376733639) and [corrected replay](https://github.com/Drzet/razr2022_nuc/actions/runs/49383361882) succeeded, both artifact digests match the handoff, and replay verified the exact retained build archive. The linker path collision in the first replay was corrected without a kernel rebuild. Static stack subtotal was 1360 of 4096 bytes. Five QEMU fallback cases reached PID 1. Combined valid metadata selected the native FDT and the emulator stopped before native initialization. Actual handset metadata and native USB remain unverified.

Accepted [Userspace 4’s exact release binding](https://github.com/Drzet/razr2022_nuc/blob/f5803dcd1f757af45fa8ebcf7c232cd3c729e23a/docs/handoffs/2026-10-11-userspace-debian.md) for the diagnostic and both fixed-delay controls. Independently confirmed [CI](https://github.com/Drzet/razr2022_nuc/actions/runs/49387388953) passed host and sanitizer tests, wrapped ARM64 execution and repeat static builds, and the [text evidence digest](https://github.com/Drzet/razr2022_nuc/actions/runs/49387388953/artifacts/16806907017) matches. The binary digests are CI-produced. The coordinator independently qualified the three private entries with Debian ARM64 GCC 14.2.0-19, binutils 2.44-3, libc 2.41-12+rpt1+deb13u4 and the accepted compiler specs digest. Native ARM64 wrapped and sanitizer suites passed 91/88/88 cases, and each static ELF passed two identical builds and import/embedded identity checks. The local digests are distinct from Ubuntu CI and pinned in the packaging assignment. The local ELF verifier recorded a temporary Git snapshot of source files fetched from the immutable tested revision. Executables were discarded after checks. Boot6 owns the next [synthetic packaging identity binding](NEXT_TASKS.md). The verified N1 kernel and private image remain the fallback. The reviewed splash proposal has separate memory ownership and observability prerequisites. Handset work stays on hold.

## Loader-fixup packaging identity · Synthetic accepted

Boot6 delivered the [immutable packaging binding and audit](https://github.com/Drzet/razr2022_nuc/blob/6fbb9089758886f9e23a6859a20c15b8d3e3b007/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Independently confirmed the [CI job](https://github.com/Drzet/razr2022_nuc/actions/runs/49390406942) passed and the retained artifact digest matches. Reproduced all 91 new and 91 historical rejection controls on the coordinator host. All four log digests match CI. The static pre-init audit transfers to the exact reviewed inputs and source delta. Actual loader arguments, live storage and secure firmware behavior remain unresolved at runtime. Preserve N1. Handset operations remain on hold.

## Loader-fixup private images · Assembled and independently verified

The coordinator rehashed the retained producer and all five pinned stock inputs, recreated the three qualified Debian ARM64 init entries, and assembled three private unsigned images for release `7.3.0-rc6-gf7de4e49f691`. Every saved image passed a separate invocation of the immutable wrapper, AOSP unpack, independent libarchive and record comparison, and exact root init and kernel checks. All 20 non-init records, the intended static header arguments and the stock partner inputs were unchanged. Verified the original N1 diagnostic image against its existing SHA-256 once more.

| Image | Bytes | SHA-256 |
| --- | ---: | --- |
| Diagnostic | 37470208 | `d15080e5a12abe6ad1ee15dc0461b01c5b431b97db727ed3018d8ebd6783fe72` |
| 41-second control | 37470208 | `2f54fd1503fe5065cd116e2ae4fba16871e006fdbb26fe1dee71b8a1b205aa64` |
| 379-second control | 37470208 | `1b19aaf228e22e49dd856a3c38bbd2097d1d2ff8224efa385c11dda14a49a51b` |

The next [queue item](NEXT_TASKS.md) is the release-specific handset readiness review. Calibration, the diagnostic trial, live loader behavior and native USB remain unverified. No handset operations occurred.

## Loader-fixup calibration · First 41-second control passed

The owner authorized one temporary RAM boot of the verified 41-second control for `7.3.0-rc6-gf7de4e49f691`. On the connected Razr, ADB confirmed completed stock Android A with the expected SKU, build and AVB metadata. Before the RAM boot, Fastboot confirmed oneli, real bootloader mode, successful and bootable A, and snapshot state `none`. The exact image `2f54fd1503fe5065cd116e2ae4fba16871e006fdbb26fe1dee71b8a1b205aa64` was accepted once.

The only observed USB events were Fastboot departure and matching Android return. Monotonic departure-to-return was **63.662 s**, **22.662 s** above the nominal control delay, with a maximum USB poll gap of **0.030 s**. ADB verified completed boot on the same stock Android A build with matching AVB metadata. No flash, slot change, retry or manual recovery occurred. This is one short-control observation. Release-specific calibration and the diagnostic trial remain pending.

## Loader-fixup calibration · First 379-second control passed

The owner authorized one temporary RAM boot of the verified 379-second control for `7.3.0-rc6-gf7de4e49f691`. ADB confirmed the matching stock Android A, build and AVB metadata before the transition. Real bootloader Fastboot confirmed oneli, successful and bootable A, and snapshot state `none`. The exact image `1b19aaf228e22e49dd856a3c38bbd2097d1d2ff8224efa385c11dda14a49a51b` was accepted once.

Host monotonic Fastboot departure to matching Android USB return took **401.623 s**, **22.623 s** above the 379-second delay, with maximum USB poll gap **0.050 s**. ADB confirmed completed stock Android A on the same handset and build with matching AVB metadata. No intervening USB enumeration, flash, slot change, retry or manual recovery occurred. The first short and long control observations differ in overhead by **0.039 s**. Obtain one matched repeat of each before accepting timing for the diagnostic trial.

## Loader-fixup calibration · Four clean stock Android returns

Two approved runs at each delay returned to the same stock Android A build with boot completion and AVB metadata verified. The matched repeats took **63.752 s** at 41 s and **401.739 s** at 379 s. Including the first pair, overhead was **22.623–22.752 s**, with rounded midpoint **22.688 s** and maximum USB poll gap **0.057 s**. There were no intervening enumerations, flashes, slot changes, retries or manual recovery. This completes timing calibration for `7.3.0-rc6-gf7de4e49f691` on the reviewed host and USB path.

For a separately approved diagnostic trial use the release-specific midpoint and **±5 s**. Normal and nominal retry centers are at least 11 s apart, with latest retry upper bound **447.688 s**. Retain the 60 s transfer, 450 s observation and 480 s recovery escalation bounds. Reject unmatched or ambiguous windows and any extra enumeration, reset, retry or manual intervention. Timing classification does not independently identify the executed kernel branch, native peripheral initialization or USB functionality. The diagnostic image hash was rechecked, and the image was never sent to the handset during calibration.

## Loader-fixup handset diagnostic · Clean return, timing candidate slot 14

The owner approved one temporary RAM boot of the verified diagnostic `d15080e5a12abe6ad1ee15dc0461b01c5b431b97db727ed3018d8ebd6783fe72` for release `7.3.0-rc6-gf7de4e49f691`. Read-only checks confirmed the same handset, build, AVB metadata and completed stock A before transition. Real bootloader Fastboot confirmed successful and bootable slot A and snapshot state `none`. Boot was accepted once. There were no intervening USB enumerations, flashes, slot changes, retries or manual recoveries. ADB independently verified the same stock Android A build completed its return.

Fastboot departure to matching Android USB return took **401.938 s**, with maximum USB poll gap **0.029 s**. That is **0.250 s** above the sole matching calibrated normal center **401.688 s** (slot 14). No nominal retry window matched. **[INFERRED]** The exact release's PID 1 maps coherent non-9 rejection statuses to slot 14. The timing supports that group, including possible CHOSEN status 6 or MEMORY status 5, and differs from N1's slot 4 timing consistent with R3. No direct status or reason record was read, and the specific rejection, native selection and native USB remain unverified.

Next isolate status observability offline while preserving the verified kernel and all existing images. No further handset operation is authorized by this readout.

## Loader-fixup status discrimination · Offline source accepted

Accepted [Userspace 4’s status-profile handoff](https://github.com/Drzet/razr2022_nuc/blob/d540ac5bfc1b37588f41db82f2033cca0760a251/docs/handoffs/2026-10-11-userspace-debian.md). Independently confirmed [CI](https://github.com/Drzet/razr2022_nuc/actions/runs/49404858448) succeeded and verified the retained text artifact digest. The separate profile keeps the same kernel, release and delay grid. It maps MEMORY to slot 7 and CHOSEN to slot 8, and distinguishes other supported rejection statuses. The earlier slot 14 observation used the legacy reason profile and retains its aggregate interpretation. Independently qualified the private Debian ARM64 build with the accepted GCC 14.2.0-19 toolchain. The 141-case native static and sanitizer logs were byte-identical, and two static builds produced an exact 712632-byte executable, SHA-256 `bee78b7b342edd803b083d1be7880e60f6da18728a70e6beb900afe0f53740cd`, with 32 accepted imports. The executable was discarded. Exact packaging identity and calibration applicability review precede any handset run.

## Status-profile packaging · Synthetic accepted

Boot6 delivered the [separate immutable status-profile wrapper and timing review](https://github.com/Drzet/razr2022_nuc/blob/83afd80ce4c0969f9aa472f869efb6862ffcba28/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Verified [CI](https://github.com/Drzet/razr2022_nuc/actions/runs/49407640339) passed and the text artifact digest matches. The profile changes only final status mapping and worker selection. **[INFERRED]** Retain the existing calibration for the same kernel, absolute deadline, restart policy and host path. Astra independently recommended the same decision. Extra enumeration, retry, out-of-window timing or failed stock A return invalidate the interpretation. The coordinator assembled one separate private unsigned status-profile image, **37470208 bytes**, SHA-256 `a1ae93c66f9d61944fed9ed7136778407cde43e856b1109efb8b443486f21dcc`. Separate saved-file verification, pinned AOSP unpack and independent libarchive and record comparison passed. All 20 non-init records, static header arguments and stock partner identities were unchanged.

## Status-profile handset diagnostic · Timing points to CHOSEN

Under standing owner permission, the verified private status-profile image `a1ae93c66f9d61944fed9ed7136778407cde43e856b1109efb8b443486f21dcc` ran once in RAM. Preflight confirmed the same handset, stock Android A, real bootloader mode, successful and bootable A, and snapshot state `none`. The only observed USB events were bootloader departure and matching Android return. ADB independently confirmed completed stock Android A with the expected build and AVB metadata. No flash, slot change, retry or manual recovery occurred.

Fastboot departure to Android USB return was **245.528 s**, with maximum USB poll gap **0.028 s**. Only normal slot 8 matched, **0.160 s** below its calibrated centre **245.688 s**. No nominal retry window matched. **[INFERRED]** The new status profile maps slot 8 to `6/1` (CHOSEN). The timing distinguishes this from MEMORY for this run. No direct status or loader record was read, the specific predicate within CHOSEN remains unresolved, and subsequent gates and native USB remain unverified.

The owner reports Fastboot displaying `Console [NULL]: null` and identifies `console=null` as a possible loader-appended bootarg. In [the reporting candidate](https://github.com/Drzet/linux/blob/931a386b0fe03a7cf4120053cd7203ba1095709d/arch/arm64/kernel/pi/oneli-fdt-test.h#L543), a plain `console=null` token is not on the forbidden bootargs prefix list (site 6). Site 8 checks the separate stock `stdout-path` property and its DT alias. The screen label does not establish either live value. A site 6 or 8 result identifies that predicate group for narrow follow-up; the literal token alone does not justify a parser or DDR change.

Astra independently recommended this same-kernel status trial, reuse of the existing calibration for a classification-only PID 1 change, and finer first-failure reporting. The combined kernel already supports the reviewed forms of DDR region, `mmi,bootconfig` and DDR type; any new acceptance change needs exact predicate and writer/consumer evidence. UART and splash observability remain separate offline investigations; no access to the pads or splash memory is authorized here.

## CHOSEN predicate reporting · Host design accepted

Accepted Boot6’s [first-failure design](https://github.com/Drzet/razr2022_nuc/blob/1f58e5de7d739f540964264232e5c52b0819fd33/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Independently confirmed [CI passed](https://github.com/Drzet/razr2022_nuc/actions/runs/49410820500) and the retained text artifact digest matches. Boot6 reports 93 original-versus-instrumented controls in each host configuration, all 14 predicate groups distinguished and 12 selected outputs byte-identical. No live predicate or unsafe input was identified. The approved next step is an isolated reporting-only kernel candidate. Existing selector checks, device tree, status/reason ABIs and fallback remain required. No widening or handset run is approved by this design.

## CHOSEN first-failure producer · Offline accepted

Accepted reporting-only kernel [`931a386b`](https://github.com/Drzet/linux/commit/931a386b0fe03a7cf4120053cd7203ba1095709d), release `7.3.0-rc6-g931a386b0fe0`, after the [ARM64 build](https://github.com/Drzet/razr2022_nuc/actions/runs/49413079472) and [retained-binary QEMU replay](https://github.com/Drzet/razr2022_nuc/actions/runs/49413183444) passed. Independently confirmed build artifact 16819558627, replay artifact 16821207662 and their published archive digests. Linked early stack subtotal was 1376/4096 bytes. The replay verified the exact retained archive, showed CHOSEN sites 3, 2 and 7 through the actual QEMU PID 1 record reads, retained site 0 for representative non-CHOSEN outcomes, and exercised selected early return. Selected replay stopped before native initialization.

The new read-only site record is additive; legacy status and reason formats, selector policy and boot contract remain intact. The [interim Boot handoff](https://github.com/Drzet/razr2022_nuc/blob/966def2ce4ccdd40c723ca585b615ccdb7d5cd0d/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) predates completed CI; the linked build and replay logs close those gates. Userspace will bind the dedicated CHOSEN profile and a matching short calibration control to the immutable producer. No new handset observation has resolved the specific CHOSEN predicate.

## CHOSEN site profile and short control · Offline accepted

Accepted the [Userspace 4 handoff](https://github.com/Drzet/razr2022_nuc/blob/daf96a00b2e5418d22c42ffa687e612da2a4af3a/docs/handoffs/2026-10-11-userspace-debian.md) for release `7.3.0-rc6-g931a386b0fe0`. Independently confirmed [CI](https://github.com/Drzet/razr2022_nuc/actions/runs/49421356035) passed and verified the published text artifact digest. On local Debian ARM64, reproduced 118 cases per entry under static and sanitizer fixtures, with matching per-entry logs. Two static builds per entry matched each other and passed strict ELF/import inspection. Both are 712832 bytes. Site profile SHA-256 `e19a6813776502d29b54f02202d6a37478374416975b43e661bc961f97d4b5a5`; 41-second control SHA-256 `0fe497a7b30c6cd74e0f706904958892bf1a6fd55e43dac9de5442226d46e23a`. Output executables were discarded. The new reporting release remains uncalibrated on the handset. The owner hold on handset and USB access remains in force.

## 15 December · Owner stock-A evidence narrows CHOSEN

[Claude’s sanitized stock-A report](https://github.com/Drzet/razr2022_nuc/blob/632c6e1af84083b8dfaa5e32233b6b126d7a7b6f/docs/notes/claude-2026-12-15.md) records two live `/chosen` children, `mmi,storage` and `mmi,bl_sigs`, plus numerous properties absent from the current whitelist. In the exact reporting candidate, `no_children()` is evaluated at site 1 before the property whitelist (site 2), bootargs checks or console checks. **[INFERRED]** If those children are present in the experimental handoff, site 1 is the leading first failure and site 2 is the next known hurdle after structure. Stock `stdout-path` has the exact accepted value, and plain `console=null` passes the bootargs prefix check. Stock and experimental append sources can differ, so the report does not constitute a direct experimental first-failure read.

The owner reports stock `boot_a` and `vendor_boot_a` hashes matching the pinned inputs. I independently reproduced the reported full `dtbo_a` hash using the pinned stock file followed by 1 MiB of zero bytes, consistent with the documented partition size. This changes no restoration recipe. Observed GPIO7 low and unclaimed while stock USB worked challenges the assumed active-low reset role. Keep that as a separate offline hardware hypothesis; do not change GPIO7 based on this observation alone.

The raw readout stays private; use only the sanitized evidence and synthetic fixtures. The owner’s separate Magisk RAM session did not flash or switch slots according to the report; possible `/data/adb` effects remain unconfirmed. This report does not lift the hold on handset access or USB observation.

## 15 December · CHOSEN timing points to the structure check

Both reporting-release test images were independently verified locally. [Synthetic packaging CI](https://github.com/Drzet/razr2022_nuc/actions/runs/49426000766) passed, and its 91 new rejection controls were reproduced on the coordinator host. The owner restored standing permission for verified RAM-only tests. Read-only preflight confirmed the expected stock Android A build and verification metadata, with enforcing SELinux and no shell-visible root indicators.

The single 41-second calibration returned to stock Android USB in **63.515 s**, establishing a **22.515 s** overhead on the same host path for this reporting release. The single CHOSEN-site diagnostic returned in **63.578 s**, **0.063 s** above the calibrated site-1 normal centre. There was no retry-window match. ADB independently confirmed completed stock Android A after each run. There were no extra USB enumerations, flashes, slot changes, retries or manual recoveries.

**[INFERRED]** The diagnostic timing identifies site 1, CHOSEN node structure, under this profile. The two children in the sanitized stock report are the leading explanation because the exact site rejects children before the property whitelist. The timing does not distinguish that predicate from other site-1 structure failures, establish raw property values or show which later checks would pass. Continue offline schema/consumer review before any acceptance change.

## Stock retention comparison · Inconclusive

Owner restarted stock Android on A once and unlocked it. Both private captures reported zero SYSTEM_LAST_KMSG entries. Console-ramoops listing was unavailable before restart. Post-restart listing outcome unconfirmed. This establishes neither DRAM loss nor readable persistence. No repeat requested. Keep an independent live diagnostic path. [Protocol](https://github.com/Drzet/razr2022_nuc/blob/8c521b66e9f5361e493146a638ede42c482c9f78/docs/NEXT_TASKS.md)

## Native USB integration accepted · Offline only

13 December · [Assignment](https://github.com/Drzet/razr2022_nuc/blob/00609cca2026b3a461af80d0f6aa7eacc5017b38/docs/NEXT_TASKS.md) · [Reproduction](https://github.com/Drzet/razr2022_nuc/blob/9f6ce20e5c7824be035b5e00d3b9b3c783354ee5/docs/boot/native-usb-integration.md) · [Previous status](https://github.com/Drzet/razr2022_nuc/blob/00609cca2026b3a461af80d0f6aa7eacc5017b38/docs/STATUS.md). Coordinator closed the pending verification after both jobs finished. No rebuild or promotion.

[Kernel 01ace3b60993646b34e4dc3d38fd857834621a49](https://github.com/Drzet/linux/blob/01ace3b60993646b34e4dc3d38fd857834621a49) adds only the approved GPIO7 DTS change over 145af22a. Independently reproduced source hashes. [Build](https://github.com/Drzet/razr2022_nuc/actions/runs/49163468781) at c9d1f2077c6a57b5acb7ba386bead7f0ac4666a6 passed graph/schema checks, 59 native controls in both normal and sanitizer modes, Image/modules, modpost, installation, built-in linkage and template checks. Run failed on ambiguous fdt32_ld stack records. [Replay](https://github.com/Drzet/razr2022_nuc/actions/runs/49164187657) at 62bf70f71650ca889096f7673f5d8453066f2c6d passed on the same binaries using ELF ownership to disambiguate local symbols. Conservative static stack subtotal 1344/4096 bytes.

Independent download of [artifact 16698690747](https://github.com/Drzet/razr2022_nuc/actions/runs/49163468781/artifacts/16698690747) verified ZIP SHA256 bc499026292437e17af67fcfcc0b26b70dfc478e23b671b04fabb1f7bdb25295, CRC and all 11 release manifest entries. Release **7.3.0-rc6-g01ace3b60993**. Image SHA256 d188da7e551dbe80b5e86a7513a4fc76257a37727cf84410c341e7aa6c588f5a. Approved 108559-byte DTB SHA256 4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065 occurs once at Image offset 26116096. Config matches R41 byte for byte. PTN3222, SNPS PHY and DWC3 built in. ACM, u_serial and libcomposite remain modules. Future Userspace work must bind to the new release and verify the exact module dependencies and gadget setup for an ACM trial. No runtime binding, shell or status 9 resolution demonstrated.

## Outside review · N1

[Claude's 13 December note](https://github.com/Drzet/razr2022_nuc/blob/21e659405dcacc8fe38c40e5be7e0c86a8831084/docs/notes/claude-2026-12-13.md) reviewed. That review informed the separate N1 diagnostic. Verified PSTORE=y, PSTORE_RAM=m, PSTORE_CONSOLE unset. The [adapter](https://github.com/Drzet/linux/blob/01ace3b60993646b34e4dc3d38fd857834621a49/arch/arm64/kernel/pi/oneli-fdt-test.h#L710-L738) treats stock ramoops as an exclusion. Adding the same compatible span to the native template would hit overlap rejection. [Fallback population](https://github.com/Drzet/linux/blob/01ace3b60993646b34e4dc3d38fd857834621a49/drivers/of/platform.c#L559-L571) can bind a stock node even after adapter rejection. Validate the single live region and layout independently before writes on either path. Capture a bounded sanitised summary and first rejection reason before fallback, with explicit later emission. Keep the existing status ABI. A stock retention comparison would inform readback feasibility, without proving the experimental reset path. The offline N1 assignment supersedes the previous build hold.

## Hardware hold

Leave B parked after the boot loop. Keep the temporary adapter as fallback. Loader fixups, DDR and secure ownership, rollback and [recovery](RECOVERY.md) remain open. No native shell or recovery demonstrated.

[History through Round 50](STATUS-through-round50-2026-12-13.md) · [Resume on another machine](PORTABILITY.md)
