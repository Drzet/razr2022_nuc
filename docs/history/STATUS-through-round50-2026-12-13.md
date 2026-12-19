# Oneli project status · 13 December 2026

**Native boot on A is the preferred investigation. No handset changes assigned.** First target is an interactive USB ACM shell in RAM. [Assignments](NEXT_TASKS.md) · [Policy](WORKFLOW.md)

## Round 50 closed · Source review only

[Boot](https://github.com/Drzet/razr2022_nuc/commit/75f90670b22009c93941127dfbfcb87f3760a13a) identified an ordering risk. [INFERRED] A dynamic reserved-memory pool can claim a header-only exclusion before it is reserved. The adapter previously mirrored uncovered spans. The static Round 49 projection alone cannot establish runtime safety. Test the order on a host before selecting a direct-tree policy.

[USB](https://github.com/Drzet/razr2022_nuc/commit/9186798746d5cc8c895fca7280a26dd2ee4af20e) traced cached pad values through pre-probe pin control and active-low driver acquisition. [INFERRED] A retained high may deassert reset before rail votes. Physical levels and off-rail tolerance remain unknown. Hold the GPIO7 DTS change pending electrical evidence. No guessed forced level. No new builds or hardware results. See [current assignments](NEXT_TASKS.md).

## Round 49 closed · Host evidence accepted

[Userspace handoff](https://github.com/Drzet/razr2022_nuc/commit/41c9fc094e1be3828f0940ff75fde550f348ecc4) consumed the exact producer summary. [CI 49108703590](https://github.com/Drzet/razr2022_nuc/actions/runs/49108703590) succeeded at a94bb08e592b66071eebc7d0bdd942f955ae8bba with 17 host checks reported. No runtime readiness inferred. [USB review](https://github.com/Drzet/razr2022_nuc/commit/f8eb4567601a09e091950667ee292e748121037b) accepts the static projection only. [INFERRED] Selecting default pinctrl before PTN3222 probe may expose retained GPIO7 output before reset assertion and rail votes. No observed transition or established harm. Hold the actual DTS change. Do not force a level by guesswork. [Next assignments](NEXT_TASKS.md).

## Round 49 producer accepted · Consumers active

[CI 49106553061](https://github.com/Drzet/razr2022_nuc/actions/runs/49106553061) passed at 5c5d07ef677c5c1327937346a9c6edac78f343c2. The [producer summary](https://github.com/Drzet/razr2022_nuc/blob/e9a7ffd3b1218411c50aba01c00b3a393a56c25c/tests/boot-single/round49-summary.json) at e9a7ffd3b1218411c50aba01c00b3a393a56c25c reports 22 passing host cases. Coordinator verified run head, conclusion, summary SHA-256, marker bytes, controller and GPIO paths, coverage and absence of runtime claims. The USB predicate now runs on serialized and recomposed fixture bytes with the GPIO7 projection. All 35 fixed spans and 34 no-map ranges remain covered. This establishes host fixture consistency only. No kernel changes, deployable image, runtime memory proof, physical USB or recovery result. [Consumer assignments](NEXT_TASKS.md).

## Round 48 accepted · Separate host tests only

[Boot 59acd946](https://github.com/Drzet/razr2022_nuc/commit/59acd9465ae8f726a63b11fdea4770ddb6410173) · [USB 6e0bf288](https://github.com/Drzet/razr2022_nuc/commit/6e0bf288420a49d8fc9f96488dae34538520f342) · [Userspace 25668893](https://github.com/Drzet/razr2022_nuc/commit/2566889319cdc2aae021d5fc805ba75c2529321c)

- Boot [eb63e1d8](https://github.com/Drzet/razr2022_nuc/commit/eb63e1d811b0ba0d4cfe18504fce6017486e705a), [CI 49105777138](https://github.com/Drzet/razr2022_nuc/actions/runs/49105777138) succeeded. 4 controls and 55 rejection checks. Synthetic serialized vendor/overlay readback covers 35/35 reference fixed spans, 34/34 no-map, 42 active native spans with no overlap. Deliberately invalid ramdisk, no bootable set. This does not change the original DTB.
- USB [bba103ba](https://github.com/Drzet/razr2022_nuc/commit/bba103bacdc6b7f3e3863c4d2c431a31f2f0fc50), subsystem-reported host results 5 controls and 30 rejection checks. PM8350C GPIO7 reset is active-low but lacks default pinctrl on the accepted DTB. Proposed synthetic fix only. No causal hardware claim.
- Userspace [da6186f9](https://github.com/Drzet/razr2022_nuc/commit/da6186f938771ab59331e6d8146b772d0e78c6d2), [CI 49105845893](https://github.com/Drzet/razr2022_nuc/actions/runs/49105845893) succeeded. 22 mock methods cover evidence order, challenge and exit handling. No actual PID 1 deployment or proven Fastboot return.

The coordinator verified the three handoff commits and both CI run heads. Separate fixtures have not been integrated. Runtime reservations, bootloader behavior, verified recovery and real USB remain open. No hardware authorization. Use [the current queue](NEXT_TASKS.md). Historical assignments below are closed.

## Round 47 review accepted · Round 48 offline only

[boot d7d2888c](https://github.com/Drzet/razr2022_nuc/commit/d7d2888c6917eebb48f3d8ba332fb77d932ddf62) · [usb 5ab0e79d](https://github.com/Drzet/razr2022_nuc/commit/5ab0e79d3988b4ca60c22762af523ce7cf91d91a) · [userspace 208f5d0c](https://github.com/Drzet/razr2022_nuc/commit/208f5d0c09ea6a8acc26a31e258b6c6c6efe4d9b)

All three design reviews accepted for offline tests. The recovery candidate matches A's reported verification metadata. Physical rollback remains unproven. Boot's dual markers are selected over the alternate Userspace names. The path-based PVT proposal still needs serialized readback and memory review. USB identifies missing explicit PM8350C GPIO7 pin control as a source gap, not an observed cause. Userspace must distinguish kernel identity, native handoff, UDC binding, gadget readiness, shell response and independently observed Fastboot return. See [current assignments](NEXT_TASKS.md) for the frozen fixture interface. No hardware authorization.

## Round 47 · Recovery candidate verified, hardware hold

[Assessment](RECOVERY.md) · [Clean-host setup](PORTABILITY.md) · [Package inventory](boot/evidence/round47-inventory.json) · [Memory comparison](boot/evidence/round47-spans.json)

Coordinator verified the complete 4,353,164,507-byte archive, 35 CRCs, both XML lists, GPT sizes, three AVB payload hashes and clean extraction. The separate owner-approved read-only ADB comparison found the same 7,424-byte SHA-256 vbmeta chain digest as the package on Android A (XT2251-1 retgb). This supports the package as a recovery candidate despite product label differences. Numeric CID and rollback storage unconfirmed. No restore was attempted. No phone state changes in this assessment.

Host results with pinned inputs at [b1f1ce95](https://github.com/Drzet/razr2022_nuc/commit/b1f1ce957ad068c56fa7775aeabe445c72e6558b) reproduced the Test 9 image digest without the historical template, both v4 payload layouts, the stock PVT composition, the native missing-symbols rejection and a successful path-based marker control. Seven focused tests passed. 32/35 fixed stock spans are covered. Review splash, annotation, ramoops and runtime allocations. Do not copy the Diting erase procedure. No new kernel build or native trial. Boot, USB and Userspace reviews are closed above.

## Previous slot experiment

The temporary Acer demonstrated ADB and bootloader Fastboot. A completed Android startup on U2SLS34.1-42-14-11. Snapshot status was none. Activating B cleared both status flags and set retries to seven. Owner observed looping. At manual interception B remained selected with zero retries and unbootable=no. Selecting A manually restored Android, confirmed by ADB slot suffix and boot completion. No images flashed. Failure stage and automatic fallback unknown. Separate boot partitions coexist with shared super extents. Do not retry B.

[Round 46](https://github.com/Drzet/razr2022_nuc/commit/f41dea7d71c1b78aed882f063584025e94bc3b7b) reviewed. No source-proven safe correction. Retain the proposed reason diagnostic as fallback only. Test 9 timing is indirect evidence. Earlier scopes and handset permissions below are historical.

## Previous evidence through Round 46

**The previous experimental baseline is the owner's temporary v4 timed-reboot diagnostic with installed stock vendor_boot unchanged. Round 22 is suspended.** Preserve the tested kernel. Test 6 supports mainline PID 1. Test 7 supports an empty USB device controller class. Test 8 supports an enabled stock USB layout without bound drivers. Evaluate delivery of the reviewed USB graph. UART remains inaccessible. [Current assignments](NEXT_TASKS.md) · [Workflow](WORKFLOW.md)


**Round 40 input recovery:** owner confirmed /home/tiko/oneli/vendor_boot.img matches 1c27e22565f6f50919812bfcb5254cea2f3b629d98f5c26a7b54f5ece452036e. Local searches found no dtbo.img or matching archive. Coordinator recovered the prior successful bounded ZIP64 method from [October reference](https://github.com/Drzet/razr2022_nuc/blob/c0a2ae91156f14d9000c9a159cd3178fd31fbb0b/docs/vpu/2026-10-11-public-stock-boot-dtbo.md), script scripts/inspect-oneli-stock-ranges.py at c0a2ae91156f14d9000c9a159cd3178fd31fbb0b. Narrow exception to no firmware re-fetch: owner-local retrieval of only dtbo.img via existing bounded metadata/member functions from the same reference URL, CRC and exact SHA-256 daf02eb24af55cf4c20569db51b5bca70f0550d035846672ef3054f0c0484bd0, 24117248 bytes, no overwrite. No full archive download, other members, device operations, or firmware publication. Current mirror availability not verified. All other Round 40 scopes unchanged.


**Round 40 inputs recovered:** owner confirms both /home/tiko/oneli/vendor_boot.img and /home/tiko/oneli/dtbo.img match the pinned SHA-256 values. DTBO recovered using the previously successful RemoteZip method in the existing Acer .venv, not a full firmware download. No further firmware retrieval needed. For the owner-local composition check, reuse the existing Round 39 checker and the prior standalone packaging approach: Boot should provide a single self-contained owner-local checker artifact with pinned AOSP and dtc/fdtoverlay dependencies, including the existing DT parser. Use a host-compatible static fdtoverlay or an explicitly verified compatible bundled executable, validate the artifact and missing-file/hash rejection locally or in focused CI, and supply one command from ~/oneli to produce the sanitized report. No kernel rebuild for this tool, no raw firmware in CI, no phone operation. Userspace assignment and existing CI closeout unchanged. If a standalone bundle is impracticable, report the exact pinned local tool setup commands instead.

## Round 45 · Test 9 completed; status 9/1 supported provisionally

Owner reports 13 December 2026 USB 1-1 device 67 disconnected 09:31:55 and device 68 enumerated high-speed 09:37:18. Elapsed 323 s. Fastboot: Sending 'boot.img' (36584 KB) OKAY [1.649s], Booting OKAY [10.392s], Finished total 12.168s. Transfer size matches the accepted 37462016-byte candidate. Owner explicitly confirms Android booted and requests no redundant confirmations. Accept this evidence without repeating trial or demanding further device logs. Preboot checksum line and full returned descriptors were not supplied; exact image identity relies on accepted manifest, expected command and matching transfer size. No additional device intervention reported.

[INFERRED] Under the prior 23 s aggregate overhead model the observed 323 s lies in the unique normal status 9/1 window 319–329 s (301 s PID1 delay, nominal 324 s). Conditional overhead 22 s, not independently measured. Supports exact-release PID1 reached and native adapter rejected unsupported runtime data, retaining stock tree. Not a direct status read, not proof of precise rejection branch, native selection or USB functionality. No timing calibration or duplicate Test 9 commissioned.

Coordinator inspected pinned kernel 87a3382fb72119e68536469e615ea9bc8d94f3e0 arch/arm64/kernel/pi/oneli-fdt-test.h: eight ONELI_UNSUPPORTED returns, including no_unknown_memory gate, no-reg/no-size placeholder policy, allocated formerly unallocated secure placeholders (size/reg), dynamic pool policy, ramoops policy, static property whitelist, unsupported compatible on disjoint reservations. Actual runtime trigger unknown; do not identify a specific node from timing alone.

**Decision:** close Test 9, Boot only active for bounded source/evidence discrimination of status 9. Reuse recovered report, source pins and previous tests. Do not weaken memory safety, repeat broad firmware audits or automatically build a guessed fix. No owner task, new phone test or firmware fetch. If evidence cannot distinguish trigger, propose a minimal reason discriminator with a fixed producer/consumer interface rather than further speculative audits. Userspace and others paused.

## Round 44 · Owner-local assembly accepted; authorize Test 9 once

Owner supplied [sanitized packaging manifest](boot/evidence/oneli-native-r43-owner-manifest-2026-12-13.json). Uploaded original 29231 bytes SHA256 5f0f4a5ef32463d31db4261f8af761014f8f8c74c47e6bf84ec72143a09b5841, retained here as reconstructed complete JSON text from attachment lines with terminal newline. Coordinator parsed actual uploaded file and independently compared all three stock/template input pins and matching flags, accepted Image/PID1 digests, exact native release, 21 archive member paths/order and all 20 non-init full member metadata/payload digests against Test 5, executable init mode 100755, empty stock path/payload differences and 19 prior non-init metadata differences, section bounds/alignment/zero signature/no trailing padding and stock header field equality. All passed. Local copy of accepted zipapp independently rehashed to f091341ec477f0a484e9bbbc38ac9da030a4be2e645a698f4ee354b21c84302e; CRC and all five script digests and pinned AOSP unpacker digest match manifest. Owner tool reports independent AOSP unpack and saved image readback PASS. Private candidate bytes not uploaded or independently rehashed by coordinator; owner must verify exact whole-image hash before launch. Manifest is packaging evidence, not runtime evidence.

Exact accepted candidate ~/oneli/native-r43/oneli-v4.PRIVATE.UNSIGNED.img, 37462016 bytes, SHA256 7174ac15a9135c1942c5e62305c85deefdf833d8e577aef262f294d220078202. Header v4, 4096-byte page, kernel at 4096 size 37091840 SHA256 f5ff647bbea02133103d72c0e81220296d6e893438c09f01f6f28825422b71dd, legacy LZ4 ramdisk at 37097472 size 364164, SHA256 1b3f9a11577fcecb2c605e08f49fc363e2f5fd07c13f6ccc6e843707fe6b0a8b; no appended section/tail, zero signature. Init 532320 bytes SHA256 c31e90e6a082360f543040aeacb7f981a66257bec2c5c196f67e4a7444b37327; release 7.3.0-rc6-g87a3382fb721. All branch heads unchanged. Installed stock vendor_boot/dtbo assumed unchanged since prior test; do not modify them.

**Authorize Test 9 once, temporary fastboot boot only**, exact hash above, same handset and USB port/cable as prior tests, no flashing, slot changes, partition writes or other device changes. Capture preboot checksum, fastboot device listing, console result and USB disconnect/reconnect dmesg excerpt. Measure fastboot disconnect to first matching Android return, not command invocation; note any intervening USB enumeration, errors, spontaneous reset or manual intervention. Prior 23s overhead and +/-5s windows provisional. Selected 1/1 expected PID1 delay 41s, [INFERRED] nominal 64s under old model, window 59–69s. Maximum programmed PID1 delay 405s, retry adds 15s; nominal 428/443s under old model, not guaranteed. If no matching return by 480s after fastboot disconnect, stop observation and report as inconclusive, no automatic repeat or recovery command; owner may recover handset separately if necessary and document intervention. Any timing result is provisional, not proof of selection, boot or USB functionality. No nearest-window decoding, no extra calibration trial until reviewed. All agents paused. No rebuild or new firmware fetch.
## Round 43 · Standalone temporary v4 packaging accepted; owner-local manifest pending

[Boot f19fa9af62e3eddb0c15d4f147b30b8301c9f57a](https://github.com/Drzet/razr2022_nuc/commit/f19fa9af62e3eddb0c15d4f147b30b8301c9f57a), tested 6ee8096deac71aba9bacbc4a435d4b2f4ec12a89. Kernel 87a3382fb72119e68536469e615ea9bc8d94f3e0 and Userspace 34738cd0963c9adb653ed0d96f08b5f31605cdd9 unchanged. Reviewed canonical handoff, final changed paths, bundled entry point, native pins, and shared packer. [CI 49091475378](https://github.com/Drzet/razr2022_nuc/actions/runs/49091475378) job 151008760514 SUCCESS. Earlier cheap run 49091391355 failed consumer source snapshot path lookup, fixed without kernel/PID1 compilation. CI 5 existing layout, 9 legacy packer and 5 native integration test methods passed; deterministic repeat packaging, independent AOSP extraction, template/producer/consumer and changed archive/header/tail/overwrite controls. Coordinator inspected actual logs; no full test suite rerun. No raw owner files in CI.

Coordinator downloaded [artifact 16666662193](https://github.com/Drzet/razr2022_nuc/actions/runs/49091475378/artifacts/16666662193), independently verified ZIP 12389616 bytes SHA256 acc456f045165b82149bb82f04cebce467f51f36103ec18d9649162481ec8569, CRC all nine members, tested SHA. oneli-native-r43.pyz 12569515 bytes SHA256 f091341ec477f0a484e9bbbc38ac9da030a4be2e645a698f4ee354b21c84302e, all 11 members CRC and all nine embedded manifest hashes match. Embedded payload/Image and payload/init independently compared byte for byte with accepted original artifacts 16652458123 and 16666361769; exact matching release and identity pins reviewed. AOSP unpacker digest matches previously accepted a9d260978a63bd06a24b6347e7dee8a28ff96639793caea15dff6aa491316308. Independently executed zipapp --help and missing-baseline refusal (exit 2, no output directory). No actual private baseline or final package bytes tested by coordinator or Boot yet. Accept tool at offline fixture/integration scope.

Owner action authorized only for local packaging: place verified oneli-native-r43.pyz in ~/oneli and run cd ~/oneli && python3 oneli-native-r43.pyz --inputs . --out native-r43 . Output directory must be absent. Existing boot.img, vendor_boot.img and mainline-diag10.img checked by exact pins, including prior template metadata and kernel identity. Keep private candidate native-r43/oneli-v4.PRIVATE.UNSIGNED.img local; return only native-r43/manifest.json after successful pack and independent readback. Tool requires Python >=3.11 and existing liblz4.so.1. No network or firmware acquisition by tool. No device action authorized. All agents paused pending owner manifest and separate coordinator review. Round 42 timing interpretation remains provisional, no calibration payload commissioned.

## Round 42 · Actual-release PID1 accepted; proceed to temporary v4 packaging

[Userspace 34738cd0963c9adb653ed0d96f08b5f31605cdd9](https://github.com/Drzet/razr2022_nuc/commit/34738cd0963c9adb653ed0d96f08b5f31605cdd9), tested b5d8a35e7f31be2e8cdd81ea4b85fba6a9015409. Reviewed canonical handoff, exact changed files, producer verifier and workflow. Main advanced to 70f324cfa1b770ac72419638dcf1420d88491f07 with connector-first policy; Round 42 assignment unchanged. Kernel and Boot branch heads unchanged. [CI 49090137582](https://github.com/Drzet/razr2022_nuc/actions/runs/49090137582), job 151004552434 SUCCESS, including pinned producer verification, release gate, host/sanitizer tests, deterministic repeat build and static ARM64 mock tests. No kernel compilation.

Coordinator independently downloaded [artifact 16666361769](https://github.com/Drzet/razr2022_nuc/actions/runs/49090137582/artifacts/16666361769), ZIP 289045 bytes SHA256 3fb7a12262f4941f61603986a1eb5fd0055395e8e7b3a008938a9b4cd60a80f9, all 28 unique members CRC, all seven delivery and six source checksums match. init 532320 bytes, mode 100755, SHA256 c31e90e6a082360f543040aeacb7f981a66257bec2c5c196f67e4a7444b37327, ELF64 LE ET_EXEC EM_AARCH64=183, no PT_INTERP/PT_DYNAMIC. Exact NUL-terminated release 7.3.0-rc6-g87a3382fb721 present, fixture literal absent; expected-release and embedded producer release match actual release/kernel.release byte for byte from accepted 16652458123. Producer source identity and checksum manifest match accepted archive. Independently compared production init.c, Makefile, release generator and fixture file snapshots against Round 40 artifact; identical. Three logs each 119 unique PASS cases, original 118 unchanged in order plus round40-fixture-release-rejected. CI repeat build PASS; coordinator did not rerun suite. Accept offline PID1 artifact only, not hardware execution. Old fixture artifact must not be used.

**Timing decision:** preserve Round 40/42 exact delay table; 16 slots 15..405 s, spacing 26 s, 15 s retry. 23 s prior aggregate overhead and ±5 s tolerance provisional, not validated for new kernel or alternate selection/fallback path. [INFERRED] selected 1/1 nominal 64 s, window 59–69 s, maximum nominal normal 428 s and retry 443 s under old model, not completion guarantees. First diagnostic trial can be informative without another calibration binary; do not make a separate fixed-delay payload or run extra trial before observing the diagnostic. This deliberately defers Userspace's proposed 41 s matched control, rather than assuming old calibration transfers. Treat first timing as provisional evidence only; no nearest-slot decode, no inference on extra USB events, changed identity, retry window or no return. A reset/watchdog can imitate a timed outcome. If necessary for a consequential conclusion, separately authorize smallest matched control (same Image/stock inputs/worker/reboot guard, fixed 41 s only after release gate) or independent native topology observation, and require consistent evidence before asserting a particular status. A single control is not a variance measurement. Do not equate selected with USB functionality.

**Decision:** accept both exact producer and consumer for offline packaging; Boot only active. Reuse previously successful v4/Test 5 archive template path and owner-local deterministic packaging, not stock reconstruction or appended DTB. Distinguish verified historical template kernel from new replacement Image. CI handles nonproprietary artifact acquisition, packer tests and bundle construction; owner action only where existing private stock/template bytes actually needed. No firmware re-fetch, no new kernel build or PID1 build, no phone operation until package manifest reviewed and explicitly authorized.

## Round 41 · Native candidate accepted by independent binary and stack review

[Boot eadf3b7215dbf533de94bfbd9767355b84ed6ce8](https://github.com/Drzet/razr2022_nuc/commit/eadf3b7215dbf533de94bfbd9767355b84ed6ce8), [kernel 87a3382fb72119e68536469e615ea9bc8d94f3e0](https://github.com/Drzet/linux/commit/87a3382fb72119e68536469e615ea9bc8d94f3e0), tested project 749d4adb668eebbef467bf473b148c7db19f88fd. Both heads verified. Reviewed kernel diff, canonical handoff, stack checker and retained CI outputs. [Run 49056142671](https://github.com/Drzet/razr2022_nuc/actions/runs/49056142671), job 150896572589, official conclusion FAILURE at final automated stack checker due to GCC .su record adapt.constprop not matching ELF __pi_adapt.constprop.0. All preceding steps including full Image/modules/modpost/modules_install passed. This is not a failed link or measured stack overflow. Do not relabel CI green.

Coordinator independently downloaded [artifact 16652458123](https://github.com/Drzet/razr2022_nuc/actions/runs/49056142671/artifacts/16652458123), 35582867 bytes, SHA256 a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279, CRC all 47 members, all nine release SHA256SUMS entries match. Actual release/kernel.release exactly 7.3.0-rc6-g87a3382fb721 (newline-terminated file SHA256 8fabba1915f2863b68d1d523be1b0a697c1a5876e1b1a1188358c9f6ec60f250). Image 37091840 bytes SHA256 f5ff647bbea02133103d72c0e81220296d6e893438c09f01f6f28825422b71dd, config 419b2603ab45a0d318482925a39a4ad6071b10e30bb8c33d7991a57612271aa3, DTB a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2 (identical original native producer), modules.tar.zst 96ab75035b418cfb91dc0aefc1dbf4e1d8123f300003caa6077d42c6f24b138d. Header ARMd and 37814272-byte runtime footprint verified, embedded template bytes independently matched DTB using linked symbols; opt-in config enabled. Source identity matches selected coordinator/project/kernel. No build rerun.

Coordinator independently compared owner's composed report to recovered-coverage.json: 54 children = 35 static reg +14 dynamic size +5 no-extent; every ordered dynamic request tuple (size, effective alignment, allocation range) matches, total 468 MiB. Source change uses actual fixed CMA minimum 2 MiB, preserves explicit 4 MiB alignments. Narrow splash label and Gunyah unallocated placeholder checks reviewed; allocated secure variants rejected, no inferred physical span or imported peripherals. Absolute path resolver removes firmware alias recursion. Status ABI unchanged. CI normal and ASan/UBSan logs identical, independently counted 59 cases each (12 selections, 47 rejections). Generated root, chosen, banks, placement, splash label and ramoops values not a recovered live firmware FDT; Gunyah label values source-derived. No actual memblock dynamic allocation proven for Oneli. No independent rerun of native host C suite.

**Independent stack gate accepted for this exact Image:** coordinator constructed minimal AArch64 ELF container around unchanged Image for local llvm-objdump disassembly, independently compared all 3708 retained GNU instruction words with Image bytes; parsed sized ELF symbol table and GCC .su records, resolved aliases by address and matched numeric clone suffix only to corresponding GCC clone/original record, taking max frame. Independently decoded branch immediate targets from raw instructions and cross-checked disassembly, followed reachable control-flow/direct call/tail edges of all three changed adapter roots, rejected recursion, indirect/trapping instructions, unresolved targets and missing records except instruction-proved SP-free noncalling leaves/tail wrappers. 101 functions visited, roots can_map 16, select 1200, input_valid 0; caller 144, bound 1344/4096, headroom 2752. Reproduces Boot's result exactly. Capacity from linked symbols early_init_stack minus __pi_init_pg_end. This is conservative static changed-closure budget, not full unrelated baseline paths or dynamic watermark. Automated checker numeric clone match remains a known maintenance defect; correct before a future changed-kernel build with regression fixture, no duplicate build solely to turn existing CI green.

**Decision:** accept this exact native producer for downstream offline integration. No more firmware retrieval, local extraction, synthetic feasibility rounds or native kernel rebuild. Only Userspace active for actual-release diagnostic artifact. Actual loader data/physical backing and native USB remain hardware gates; handset authorization and timing calibration/interpretation separately reviewed before packaging. Preserve original v4 working baseline and installed stock vendor_boot.

## Round 40 · Fixture Userspace accepted; native link passed, stack and real-input policy unresolved

[Boot ffa5b1886fe9b277dfb81dd3e31fc370f6e07b8f](https://github.com/Drzet/razr2022_nuc/commit/ffa5b1886fe9b277dfb81dd3e31fc370f6e07b8f), kernel unchanged c9bccca263d203cc9679b87164b49748d2abd30a. Existing run 49051320255 failed after vmlinux link and linked-region checker succeeded, at native_stack.py: ValueError unexpected call __pi_be64 -> __memcpy. No stack subtotal, actual kernel.release or retained vmlinux/Image. This is checker failure, not demonstrated stack overflow. Agent verified evidence ZIP 16649219128; coordinator reviewed handoff and source, not rerun kernel build. Reported footprint 37814272 bytes, scratch/output 262144 each, stack 4096. Standalone checker artifact 16650735834 successfully used by owner; no further checker/acquisition work.

Owner supplied [sanitized composed base0/PVT3 report](boot/evidence/oneli-stock-composed-pvt3-2026-12-13.json), original JSON 26716 bytes SHA256 bd6eec87bf40abe558f7ea21cbb2650e2ec0cf49102977b6f18f5fe0ba3500e7 (coordinator hashed uploaded bytes); composed FDT reported SHA256 9fa210471b442d9cc2be41ae9480114ccb3e27e9f82742672ee000cafd42d6a1, 662242 bytes. Stored reconstructed complete report from attachment lines, no proprietary firmware bytes, seed values or bootargs content. 54 reservation children: 35 fixed reg, 14 dynamic size (468 MiB requested total), five no-reg/no-size placeholders. mem_dump_region size 0x3000000, alignment 0x400000, alloc-ranges cells [0,0,1,4294967295], reusable shared-dma-pool. Two placeholders have gunyah-label (vblk0_ring and swiotlb); current native code rejects those property sets. Splash at 0xb8000000 size 0x2b00000 with label property, no-map absent and compatible absent; current generic static property whitelist rejects label. Ramoops and mmi annotate are distinct adjacent ranges. /memory reg is all zero; /chosen only bootargs length 417, phandle 4, stdout-path 35; /ddr-regions empty, header reservations empty. This is stock offline composition, not final bootloader-modified FDT. Report confirms actual metadata differences; it cannot establish runtime banks, live placements or values, and does not resolve RMTFS live placement. Do not ignore unknown allocated secure ranges or infer a reservation from a placeholder name. Prior local execution decision unnecessary; future static input processing on agent/CI side when possible, retain sanitized evidence once.

[Userspace 2d0003df142391dae3d83f9fee0c6e5f6e8c2fc1](https://github.com/Drzet/razr2022_nuc/commit/2d0003df142391dae3d83f9fee0c6e5f6e8c2fc1), tested 25996a9e2a7e3c05e2337b4598436c11fe0d5b2a, [CI 49054665560](https://github.com/Drzet/razr2022_nuc/actions/runs/49054665560) job 150891677824 SUCCESS. Coordinator independently downloaded artifact 16650409098 (285577 bytes), matched SHA256 849e1256f22d3f697399f0b43160e0ad8569a075e5660833302f93108fd78a99, CRC all 22 members, init SHA256 cf23ef184994c0dbda9ee26485650541fea377825b8aaa1caa3d962a8fb51ed2, ELF64 LE AArch64 ET_EXEC with no interpreter/dynamic segment, actual fixture literal, and 118 unique PASS cases in each normal/sanitizer/ARM64 mock log. No coordinator full test rerun. Accept fixture scope only; expected release oneli-round40-fixture-not-a-kernel not a handset input. Preserve status ABI and source. Timing protocol 16 slots 15..405 s, spacing 26 s, 15 s retry; old 23 s overhead +/-5 s only provisional for changed kernel, no calibration yet. Userspace paused until final actual release and timing interpretation are selected. No handset packaging or trial.

**Decision:** one Boot implementation stream to close static-policy and stack gates in one bounded native candidate build; do not make user repeat static extraction, run more standalone synthetic mechanism studies or commission another Userspace fixture build. Unknown actual loader values remain fail-closed runtime checks; reject genuinely unsupported firmware instead of pretending offline composition is live. After verified kernel producer, rebind existing status diagnostic to exact release, review timing, then separate temporary v4 packaging and handset authorization.

## Round 39 · Native implementation accepted at focused-validation scope; full-link and firmware gates open

[Boot 558d486ce791bd112000a6907dac8eb75e547adb](https://github.com/Drzet/razr2022_nuc/commit/558d486ce791bd112000a6907dac8eb75e547adb), [kernel c9bccca263d203cc9679b87164b49748d2abd30a](https://github.com/Drzet/linux/commit/c9bccca263d203cc9679b87164b49748d2abd30a), branch razr/oneli-fdt-adapter-native. Verified both heads, reviewed canonical handoff, final kernel correction diff and owner-local extraction script. [Run 49051320255](https://github.com/Drzet/razr2022_nuc/actions/runs/49051320255) job 150880841730 confirmed host/sanitizer gate and focused PI/head/setup build success. Reported 45 cases per mode, exact native DTB, 32 common static identities, three PVT ranges and 13 source-backed dynamic pool definitions. Earlier 49051072325 failed an incorrect overlap oracle, corrected in test source. Full vmlinux link/stack check still running at review; no final artifact available and no independent rerun or binary validation. Native option default off; output/scratch each configured 262144 bytes; final linked measurement outstanding.

Native status ABI is one newline-terminated line at /sys/firmware/oneli_fdt_status: v1 <decimal status> <decimal valid>. Status 0 unrun, 1 selected, 2 bounds, 3 malformed, 4 identity, 5 memory, 6 chosen, 7 placement, 8 reservation, 9 unsupported runtime data, 10 dynamic, 11 capacity, 12 template. valid=1 indicates bounded structural validation, not physical backing. Preserve this ABI. Exact native kernel release for future packaging requires the final build record, not inference from SHA.

**HOLD handset.** Lossless base0/PVT3 report missing; 14th dynamic pool mem_dump_region constraints and vendor reservation semantics (including gunyah-label and RMTFS placeholder) not settled. Offline composition is not final live firmware. Existing owner-local script scripts/check-oneli-native-firmware.py at Boot delivery requires matching vendor_boot.img and dtbo.img and pinned AOSP/dtc checkouts. Owner asked to locate/hash existing files first; no new firmware fetch. Do not retry denied stock Android DT export. Full-link completion must be verified before candidate selection. Boot may close already-running CI evidence and process owner-local report, without further speculative code. Independent Userspace implementation now useful because the status ABI is fixed; no dependency on the still-unresolved kernel release or firmware content. Other streams paused. No packaging or device testing authorised.

## Round 38 · Privileged ARM64 handoff accepted; proceed to real firmware adaptation

[Boot 7975a3e8f7a20e28c91e66e6b7fa50dca40f6768](https://github.com/Drzet/razr2022_nuc/commit/7975a3e8f7a20e28c91e66e6b7fa50dca40f6768), tested project 808c73bfad4577ec79efae5fa775ff12db2dc41b, kernel [5f12f5db491a3daffa3cf09dc4eb5f89c5ad658e](https://github.com/Drzet/linux/commit/5f12f5db491a3daffa3cf09dc4eb5f89c5ad658e) verified child branch razr/oneli-fdt-adapter-virt. Native Round 37 branch remains at 58b422e2; producer 8358090d untouched. CI run 49048299495/job 150870958389 SUCCESS. Coordinator downloaded artifact 16648422217, independently matched SHA-256 a4c0adc3b833a04f4007ac638cf50f80233556a5680335df82bfeab4c978030d, verified all 26 ZIP members' CRC and inspected both GDB and serial logs. Successful and fallback logs matched the handoff's reported hashes. No CI rerun; Image/vmlinux not included in evidence ZIP, their recorded hashes not independently rehashed.

On the same emulator Image, original PA 0x48200000 selected/saved/fixmapped as 0x406e6000 in success, original PA in fallback. Both reached late PID1 after init memory freed, preserved 56-node/221-property topology witness, consumed selected seed, kept initrd valid and powered down cleanly. Successful case retired original test seed, preserved disjoint banks and no-map exclusions and actually allocated reserved pool at 0xb0400000; fallback retained original tree and unchanged-source witness before normal consumers. Accept privileged execution for the emulator profile only. No actual oneli runtime data or hardware observation.

**Decision:** close synthetic PI handoff feasibility milestone. Round 39 implements the real Oneli firmware-input policy and native adapter, using Round 37 as native base and reusing only applicable Round 38 corrections (not the virt profile). No further standalone synthetic mechanism round. Final live FDT unavailable: October stock Android shell capture denied; six-tree export is selected properties, not a complete composed FDT. Reuse matching retained stock data and owner-local raw files if needed; do not invent final RAM banks, chosen values or physical placement. Real-input validation must fail closed on unsupported runtime data. An exact rejection witness, rather than silent return to stock, is needed for subsequent owner trial planning. No handset trial authorized yet.

## Round 37 · Isolated ARM64 PI compile/link and selector proof accepted

[Boot 6e05b24362b8bbabe69031de383a1388805c799d](https://github.com/Drzet/razr2022_nuc/commit/6e05b24362b8bbabe69031de383a1388805c799d), [kernel 58b422e28cb2d8e95ea11ab3a65ac751d00794d2](https://github.com/Drzet/linux/commit/58b422e28cb2d8e95ea11ab3a65ac751d00794d2), direct parent 8358090d0078139dcb5ac47d66a441232abd3822 on isolated razr/oneli-fdt-adapter-pi. Verified both branch heads and inspected kernel diff and canonical handoff. Option ARM64_ONELI_FDT_TEST defaults off and describes synthetic testing only. PI adds fdt_rw, fdt_addresses and fdt_wip; source selects after BSS clear and before chosen lookup, returns physical pointer from early_map_kernel and copies x0 to x21 for the later saved pointer. The return convention changes even with option off; option-off focused compilation is reported, not a byte-identical kernel comparison.

Producer-reported actual Kbuild/relacheck and vmlinux link pass, original host 2 successes/40 rejects twice, port adds 9 fallbacks/1 publication twice, ARM64 user-mode QEMU 2 fallbacks/1 publication. Reported vmlinux SHA-256 93607ac8b12eb4628bed5475a31536e8c84789e013c0584bc531f36d20e02aaf; config 5c62b1dd2440b3b978b1a95772b2eb2c02e552466261f6429e871c0c823bf25f; link checker ede55e4ecaa4f4694b69554dc654872025eceabb379de40ed4225621b95e6ae4. Compiler/toolchain-derived config differences (including RELR) documented. Reported template matches native producer DTB hash. Reported static stack subtotal 2560/4096 bytes; 114688-byte permanent output after __init_end, scratch in init, both before BSS. Coordinator did not obtain linked binary or rerun build/tests this session. Accept source-reviewed isolated compile/link and user-mode selector scope only.

**Next gate:** actual privileged execution of selected pointer across PI and normal setup, early consumers and reservation/fixmap lifetime. User-mode QEMU does not exercise those. Synthetic 983-byte grammar is deliberately not real firmware-compatible; do not enable on handset. No stock peripheral conversion. Source seed still present in original input; real readable extent/ownership, retirement and firmware reservations remain outstanding. Use one bounded system-emulation proof on a suitable emulator-native topology, explicitly distinct from oneli hardware. Preserve exact existing producer and tested v4 path. No handset trial or production input changes authorized. Prior Android DT capture was denied by SELinux; do not repeat it or assume rooted access.

## Round 36 · Single-tree host feasibility accepted; isolated ARM64 integration proof selected

[Boot c2935c9bb921ab65aee9f6caa6f9e6b961b81ce6](https://github.com/Drzet/razr2022_nuc/commit/c2935c9bb921ab65aee9f6caa6f9e6b961b81ce6) delivered tests/boot-single/{adapter.h,probe.c,run.py}. Reported normal and ASan/UBSan runs: two successes and 40 invalid cases, identical stdout SHA-256 255ed7ae46ab0ee9601b09f3e9cfe8027b07102039314a9d6c1ee07d97c23f87. Leak detection disabled after ptrace startup failure. Reviewed committed source and runner; full C runs not independently repeated (local Git DNS failure and no installed libfdt development library). Coordinator independently hashed existing producer ZIP and compiled DTB, both matched pinned hashes; parsed 921 native nodes, 39 static reservations, ADSP phandle 0xb4, SPI GPIO51 phandle 0x96, original remoteproc link, enabled USB and disabled UFS/PHY/SD. Independently enumerated the fixture pool against the actual 39 template reservations and synthetic exclusions: only 0x100000000 and 0x100400000 legal. Accept reported synthetic transaction feasibility; no claim of memblock execution or actual firmware adapter.

The prototype uses exact synthetic paths, test-only reference/bootargs and fixed synthetic ranges, not a real firmware input grammar. The tested 114688-byte output and scratch capacities and 1504-byte host frame are not target bounds. Do not copy fixture constants into production. Real input, reservation reconciliation, entropy retirement, physical placement and final firmware FDT are outstanding. [INFERRED] A coherent native tree remains the preferred route; further stock GCC graft audits are closed.

Coordinator independently read pinned PI map_kernel.c, Makefile, head.S and linker layout. First chosen lookup follows BSS/table clearing; existing PI only links read-only libfdt components. Current early_map_kernel returns void; head.S passes x21 and later saves it as the firmware FDT pointer. Need explicit selected pointer propagation and permanent backing distinct from freed init memory, with bounds, mapping and fallback checked. Round 37 authorizes an isolated opt-in target compile/link proof, not a production or phone candidate. Preserve the existing producer kernel and stock vendor_boot.

## Round 35 · GCC substitution rejected; return to one coherent Linux tree

[Boot 725519f1637af8401b9bb7571ec39cf4bfa901cd](https://github.com/Drzet/razr2022_nuc/commit/725519f1637af8401b9bb7571ec39cf4bfa901cd) reviewed. Its projected base 0/PVT 3 inventory reports 87 consumers, 251 references, 27 unmapped clock references (26 available), four shared GDSC register owners, and seven expected-invalid controls. Stock widths and some vendor properties are absent from retained metadata; source-derived widths are conditional. No full composed/live FDT. Reported summary 6907691fbd77139b316c022ecec122d9aef33b9e86a5c8b7597c8cdb9b1a0bea and full bae044599c733e802d14beb6a0f0e8a0707d8eb7ca00ec5ecdf967a59d362cda. Reviewed test source but did not independently rerun all cases (local Git access failed DNS; stock gzip not materialized).

Coordinator independently checked kernel 8358090d0078139dcb5ac47d66a441232abd3822 GCC header, output array and common lookup: IDs 4/5/6 are defined but absent in GCC outputs; the lookup returns NULL for unpopulated slots. Rehashed producer ZIP and DTB, both matched pinned hashes. Independently parsed compiled GCC clock names and phandles: UFS RX0/RX1/TX0 parents resolve to PHY at 0x1d80000, indices 0/1/2, in the opposite direction to the stock tuples reported by Boot. [INFERRED] A retained stock UFS PHY consumer cannot be preserved simply by substituting the mainline GCC. Accept narrow NO-GO for unchanged-consumer substitution; not a claim that every reported stock clock defect was independently reproduced or that UFS probes on the handset.

**Decision:** stop stock-tree peripheral/provider graft investigations. Do not commission the proposed additional GCC export merely to reconfirm this rejection. The reviewed native diagnostic tree already describes the intended provider graph. Resume the previously suspended Round 22 host-only adapter proof as Round 36, preserving its original agreed interface and hard failure conditions. This changes the selected route from translating stock peripheral bindings to using the coherent native tree with validated firmware runtime handoff. No new firmware download, kernel build, phone trial, partition changes or production adapter approved. Existing v4 timing baseline remains untouched. Recovered research index [40ccc05a](https://github.com/Drzet/razr2022_nuc/blob/40ccc05a3a92bff08f824de3418de4bd389e911e) remains the reuse reference.

## Round 34 · Boot USB device-tree graft feasibility reviewed (host evidence)

[Boot 48f4d3d14aa31a55698f4c80c914b4ba1b05cbfb](https://github.com/Drzet/razr2022_nuc/commit/48f4d3d14aa31a55698f4c80c914b4ba1b05cbfb) delivered a 410-line host-only inventory/test and canonical handoff against producer 16613391660 and retained six-FDT metadata. Reviewed source, deterministic input SHA checks, resolved-reference traversal, role/pin constraints, 12 expected-invalid controls and reported output hashes; no device tree was actually merged and no live kernel was tested. Its results are producer-reported and source-reviewed, not independently rerun in this coordinator session because the GitHub-hosted stock gzip could not be materialized for local execution. The producer artifact ZIP was downloaded for inspection; the original six-tree record remains in Git.

**Decision: accept the narrow NO-GO for a USB-only graft on the stock firmware tree.** [INFERRED] The reviewed diagnostic integrated controller needs mainline GCC and its six clocks, reset and domain. Stock qcom,cape-gcc/syscon is a different provider binding. A second GCC at the same MMIO creates overlapping owners; replacing GCC crosses into existing UART and UFS consumers. Resolved shared-provider references, regulator rail groups, QUP/I2C, TLMM, SMMU and ICC ABI differences require a board-level migration rather than a leaf-only USB overlay. This does not prove a full-tree adapter impossible or identify a physical driver failure.

Earliest candidate injection point is within unflatten_device_tree after late reserved-memory scanning and before unflattening and alias scan, using validated persistent copied FDT state. This is a source-based design proposal, not a tested hook or ready implementation; runtime overlay machinery cannot simply execute there before slab setup. Preserve the proven v4 boot, unchanged installed vendor_boot, all protected firmware properties and reservations, and no duplicate active controller. Round 22 full adapter stays suspended. Next bounded work: validate GCC cross-consumer ownership against a lossless firmware base+PVT tree model, with source tests and explicit unknown consumers. No kernel changes, packaging or physical tests approved.

## Round 33 · Test 8 stock USB layout timing accepted

Acer USB 1-1 on 12 December. Device 64 disconnected 23:28:33. Device 65 appeared 23:30:11 as Android 22b8:2e81, motorola razr 2022, matching earlier handset serial. Recalculated interval 98 s. No intervening event shown. Device 64 descriptors, fastboot console and checksum line were not supplied. Accept for offline planning. No repeat requested.

[INFERRED] Exact match for STOCK_UNBOUND (75 s plus 23 s). Reviewed e8e8b787: enabled stock USB wrapper and child with neither driver bound at both observations. Missing platform devices and present unbound devices share this result. This identifies the sampled USB topology only. Consistent with Round 20 driver mismatch and Test 7 empty UDC. No proof of a specific probe failure or of the complete firmware tree. Follow the [USB Round 23 vendor-wrapper decision](https://github.com/Drzet/razr2022_nuc/blob/6f87f7c98bac6012f7fd4421632585d80eb144b3/docs/handoffs/2026-10-13-usb-tenth-round.md). No compatible-only change or serial work yet.

## Round 32 · Test 8 accepted for one temporary trial

Base ed3f861f1c0069976587f220d551c02ece49e753. Acer reported pack, verify, independent AOSP unpack and manifest comparison PASS. Coordinator reviewed the supplied manifest SHA-256 ee8e3c0e1860fd296042a52eed4072c262270ba18610332e591da2e155279b97. Inputs, tools and kernel section match Test 7. Only init differs among 21 archive members, executable 0755, matching corrected Round 31 artifact. Legacy LZ4 ramdisk 368744 bytes at 36507648, v4, zero signature and no trailing padding.

Owner-local test8/oneli-v4.PRIVATE.UNSIGNED.img, 36880384 bytes, reported SHA-256 2d5202bb33152718c30074ad570505f3638e3ef3055911b7c6f2023cb21f2195. Verify locally before boot. See Round 33.

## Round 31 · Corrected Test 8 observer accepted offline

Base 5ca2e829251b6f5ae5a995fe529e94f77d1b4b03. Userspace e8e8b787fa4c7222f691f843b7ee471374698257, handoff cf91e230c99a3a6208091f1bfba73a0db1bc5f97. Coordinator verified [artifact 16642144250](https://github.com/Drzet/razr2022_nuc/actions/runs/49036146859/artifacts/16642144250) ZIP SHA-256 816386a9dbad271e61abb64742fe8ec9cff170555fa69692b54d28599c105e04, all four source hashes, tested SHA and static AArch64 init SHA-256 d58b9ced4602ecec2f0e3ab871b680c59971d261615d7eb3098faa914b32f8e8. Supersedes Round 30. Availability checks cover selected nodes and every ancestor. Stock and integrated key_swap regressions passed. Local normal and sanitizer tests passed 90/90 each. ARM64 QEMU log reports 90 passes. Synthetic packaging with producer Image and corrected init passed verification, independent unpack, manifest comparison and overwrite refusal. Live traversal and bindings untested.

[INFERRED] Provisional host intervals ±5 s: 38 unknown, 68 disabled, 98 stock unbound, 128 integrated unbound, 158 relevant drivers bound, 188 release mismatch or uname failure. Incomplete scans, errors or unstable classifications yield unknown. Extra USB events, changed overhead, retry ambiguity or missed windows are inconclusive.

## Round 30 · Test 8 packaging held after stock overlay regression

Main 80a193355f877153badf17c3cd0f1bc705d1035d. Userspace b9f04465f86774ae2a9bfb54dee6c98e30a54688, handoff 9adb24a50e579c815429443ad16f654883e95056. Coordinator checked artifact 16643195482, ZIP ca118fd6e5e181df24a9e39b547e64ff65acf7c30971c45785c193d128934ff9, static AArch64 init 8e74320137879855b8a65c499626f6459e56c86454ba0d09122fc2f747954d5a, tested SHA and all four source hashes. Local normal and sanitizer passes 81/81 each. CI ARM64 mock log also passes 81.

Stock six-FDT JSON SHA-256 1a07f09d9ce7c3c4c1bcd4317ef634b28197a93bffe464e1c63f737579063465. All four standalone overlays including PVT contain /fragment@56/__overlay__/key_swap compatible mmi,key_swap with status "disable". Live composition is unverified. tree.h walk checks availability on every visited node. Reproduced in a separate fixture with an unrelated key_swap sibling: STOCK_UNBOUND becomes TREE_CONFLICT (unknown) in both normal and sanitizer runs. A scratch prototype checking status only on identified target nodes and their ancestors passed 83 cases twice, including key_swap and invalid ancestor. No branch source changed, no candidate accepted. Preserve Test 7.

## Round 29 · Test 7 empty UDC timing accepted

Owner Acer log, USB 1-1 on 12 December. Fastboot 22b8:2e80 device 62 appeared 22:23:09 and disconnected 22:23:48. Device 63 appeared 22:24:56 with Android ID 22b8:2e81. Elapsed 68 s, no intervening event in the excerpt. Return serial, checksum line and fastboot console output not supplied.

[INFERRED] Exact match to 45 s EMPTY plus 23 s observed overhead. Reviewed 579c1b39: this branch requires exact mainline release, verified sysfs and six successful empty /sys/class/udc reads at 0–5 s. A missing class or read failure uses a different delay. Accept as timing evidence only. Later registration remains possible. No conclusion yet about delivered device tree, probe failure, cable or PHY. Producer config has CONFIG_OF_KOBJ=y, CONFIG_SYSFS=y and CONFIG_USB_DWC3_QCOM=y. Hold ACM and kernel changes pending live observation.

## Round 28 · Test 7 accepted for one temporary trial

Base 06d9bcdc13764ca4a471a6d01c5d0010a728ff0b. Acer reported pack, verify, independent AOSP unpack and manifest comparison PASS. Coordinator reviewed supplied manifest SHA-256 c1a3cacd8e11a86f06f1321dc288896eb3a87c525620d9b037afea7fc7609668 against Test 6 and producer pins. Same inputs, tools and kernel section. Only init differs among 21 archive members, executable 0755, matching Round 27 artifact. Legacy LZ4 ramdisk 364626 bytes at 36507648, v4, zero signature and no trailing padding.

Owner-local test7/oneli-v4.PRIVATE.UNSIGNED.img, 36876288 bytes, reported SHA-256 a0aa84aa631ca9e65ad14f23976df2553d4613fc4040f374a4019db464eed7ca. Recheck locally before boot. See Round 29.

## Round 27 · Test 7 read-only UDC observer accepted offline

Base b4be3a21b623ff679c06f101eec9d95e123ae3a7. Userspace 579c1b394a60f7170aef50d2d31a657a896e2195, handoff e7c0e3a5c38286ce78ad0a10d99415f6fc163b55. Coordinator checked [artifact 16640668758](https://github.com/Drzet/razr2022_nuc/actions/runs/49032328897/artifacts/16640668758) ZIP SHA-256 794eaeaeeb13f7080da2652c48aeebe11bc8dfd3a5b1af5b07896aa9c87f1eb3, tested revision, source hashes and static AArch64 init (597856 bytes, SHA-256 b0b32d426cde8304165b9598546886031cb11bb01c403cba8fff7b795d27b85e). Reran all 58 mock cases normally and with sanitizers. ARM64 QEMU log also reports 58 passes. Producer config includes SYSFS and USB_GADGET. Pinned packer with producer kernel, new init and synthetic archives passed pack, verify, independent unpack, manifest comparison and overwrite refusal. See Round 28.

Exact release gate, read-only verified sysfs, six samples at 0–5 s. Total deadlines 15 s indeterminate, 45 s verified empty throughout sampling, 75 s stable single controller, 105 s other release or uname failure. [INFERRED] Corresponding reconnect estimates 38/68/98/128 s ±5 s. Extra events, retry ambiguity, missed windows or no return are inconclusive. Registration alone cannot establish serial connectivity.

## Round 26 · Test 6 timing accepted

Owner host log on USB 1-1: Fastboot oneli S 22b8:2e80 device 60 present 21:52:35, disconnected 21:53:05. Android motorola razr 2022 22b8:2e81 device 61 at 21:54:08. Same serial, no intervening enumeration in supplied excerpt. Interval 63 s. Earlier device 59 disconnect excluded. Fastboot command output and local pre-boot checksum line were not supplied.

[INFERRED] Exact match for the predeclared mainline branch (40 + 23 s), 30 s longer than Test 5, as programmed. Strong evidence mainline reached the diagnostic PID 1. Accept for planning the controller observation. No direct uname transcript, USB gadget evidence or Debian boot claim. No repeat requested.

## Round 25 · Test 6 accepted for one owner-run temporary trial

Base d6fc3b020ec5087d102f3fc518436b9864b27aa4. Acer reported pack, verify, independent AOSP unpack and manifest comparison PASS. Coordinator reviewed the supplied manifest (SHA-256 1ba798931e3b251240bb6c92b6c8bba04c184181951477de7c18820b12d61c0d), without access to the private image. All three input pins, four scripts and AOSP unpacker match. Test 5 kernel section unchanged. Only init differs among 21 archive members, executable 0755, matching Round 23 artifact. Legacy LZ4 ramdisk 357317 bytes at 36507648, v4, zero signature and no trailing padding.

Candidate test6/oneli-v4.PRIVATE.UNSIGNED.img, 36868096 bytes, SHA-256 400fbf68894eb0f983c0eff290dda8af2811d18a6d61852d8a0e35f27f10d3a3. See Round 26.

## Round 24 · Acer baseline accepted for Test 5 template packaging

Owner summary against main 9af4c3dd0954dd1ddf26e746785ee7826c6e1461: boot.img, vendor_boot.img and mainline-diag10.img matched. Stock header compared. Release 7.3.0-rc6-oneli-usb2diag1-g8358090d0078, Image SHA-256 d610e33560193d9f9bd98cda8a500e683fcb72ec95680d7ff61ff9324050f297, ramdisk offset 36507648, length 300049, Test 5 init SHA-256 a34a8e7b32c6864455907c16abb8df819bf12e874e7acbf22239610739056da6.

Zero path and non-init payload differences. The 19 differing non-init CPIO headers relative to stock remain unclassified. Boot 5577916b uses the matched Test 5 archive by default. Its replace function preserves every other record verbatim and verify compares the complete decompressed result with the expected replacement. Accept those existing differences only for this controlled comparison. No claim of stock metadata equivalence or permission to reconstruct from stock. No candidate or handset trial accepted.

## Round 23 · Offline integration passed

- [Boot 5577916b](https://github.com/Drzet/razr2022_nuc/commit/5577916b9d09d0291271f1c78b8378ce4f3c8e76). Coordinator reproduced nine packaging, five layout and one independent unpack test with AOSP 7209a716. The default route uses Test 5 as the archive template and checks both original stock partners.
- [Userspace 4dd5df24](https://github.com/Drzet/razr2022_nuc/commit/4dd5df246f6b2f0fe6e42a48ea41b663431f9572). Reviewed [build 0312ef83](https://github.com/Drzet/razr2022_nuc/actions/runs/49025143213) and [artifact 16637838768](https://github.com/Drzet/razr2022_nuc/actions/runs/49025143213/artifacts/16637838768). ZIP SHA-256 `439a5ae7df5e11ddfe55b0f3ee6ca6878a15593cb04a6a933cd53e65ab372d4c`. Verified static AArch64 init, 532320 bytes, SHA-256 `2537fa56ca34b32df7def2d5e75d7cb4538a0b023fb85f1e8a125fe0a35eb0fc`. Coordinator reran 20 mocked cases normally and with ASan/UBSan, and checked the CI ARM test log. No real reboot or handset execution.
- [USB 6f87f7c9](https://github.com/Drzet/razr2022_nuc/commit/6f87f7c98bac6012f7fd4421632585d80eb144b3). Read-only UDC observation is a later proposal only. No USB setup in this PID 1.

Coordinator packaged the exact producer Image and exact new init with synthetic stock and Test 5 fixtures. Two runs produced byte-identical images and manifests. Independent AOSP extraction and verification passed. No owner-local image bytes were available for this test. No handset candidate accepted yet.

PID 1 selects 10 s for exact stock, 40 s for exact mainline, 70 s for another release, 100 s for uname failure. [INFERRED] With the observed 23 s overhead, provisional Android reconnect intervals are 33, 63, 93 and 123 s respectively. The 15 s retry, abnormal USB events, changed overhead or lack of a return make interpretation uncertain. Do not equate elapsed time with a literal kernel transcript.

## Hardware results · 12 December 2026

Owner-reported on physical oneli XT2251-1, firmware U2SLS34.1-42-14-11, active slot A. Acer Aspire running Linux Mint, USB cable, ADB and fastboot. No partition modification reported. SYSTEM_LAST_KMSG had no retained entries. Continuous host USB monitoring worked. Times below are the owner's host clock, measured from fastboot disconnect to Android USB enumeration. They include reboot and re-enumeration time.

| Test | Temporary input | Disconnect | Android USB | Interval |
| --- | --- | --- | --- | ---: |
| 3 | Original stock v4, Android started | 19:21:16 | 19:21:23 | 7 s |
| 4A | Stock kernel, 30 s PID 1 | 20:18:09 | 20:19:02 | 53 s |
| 4B | Stock kernel, 10 s PID 1 | 20:31:07 | 20:31:40 | 33 s |
| 5 | Mainline candidate, 10 s PID 1 | 20:35:53 | 20:36:26 | 33 s |

The coordinator recalculated the four earlier intervals. Changing only the stock diagnostic delay by 20 s shifted the observed interval by 20 s. This supports execution of the custom PID 1 on stock. [INFERRED] Test 5 strongly supports mainline reaching PID 1. Its one 33 s interval cannot identify the running kernel independently. No repeat of this unconditional timing test. Android re-enumeration does not establish a diagnostic USB gadget. The Round 20 stock-tree driver mismatch remains relevant to USB. The delivered device tree and cause of the earlier v2 return to fastboot remain unknown. Several inputs changed between v2 and v4.

### Preserve this configuration

- Matching stock v4 boot header (1584 bytes), 4096-byte alignment, stock kernel 46,854,172 bytes, generic ramdisk 1,380,093 bytes at offset 46,862,336, original signature 4096 bytes. Original boot image 100,663,296 bytes.
- Installed stock vendor_boot v4 unchanged. One PLATFORM fragment, 13,335,589 vendor ramdisk bytes, 958,962 DTB bytes, 85 bootconfig bytes. Owner reports module lists and no competing root /init in the vendor ramdisk.
- Owner retained stock generic directory layout, replaced /init with static ARM64 PID 1, used newc and legacy LZ4, updated component sizes, set boot signature size to zero and omitted old signature and AVB footer. No appended diagnostic DTB. No replacement vendor image, slot change or flashing.
- PID 1 loops on remaining sleep, checks getpid() == 1, requests RB_AUTOBOOT and pauses if it returns. Reported QEMU userspace timings were 30.080 s and 10.076 s. These do not identify a guest kernel.
- Test 5 used the uncompressed 36,502,016-byte Image from Round 4. Owner reports a 36,810,752-byte output. [INFERRED] The v4 aligned ramdisk offset is 36,507,648, leaving 303,104 bytes including padding. Determine the actual unpadded length from the header.

### Evidence identities

Owner-local SHA-256 values below. The two stock digests match the [October reference record](https://github.com/Drzet/razr2022_nuc/blob/3c9acf3c52f3b805d0f6c8c23db4bd93dbf792a4/docs/oneli_boot_v4_reference_layout_2026-10-11.md). The private v2 digest matches the Round 4 record. The coordinator did not inspect the owner's local v4 files or raw event logs.

| Owner file | SHA-256 |
| --- | --- |
| boot.img | `287b3b5e3c61dec6a40f2b9203942b57533df206b0ed2ef16ecdb6bbe01e305d` |
| vendor_boot.img | `1c27e22565f6f50919812bfcb5254cea2f3b629d98f5c26a7b54f5ece452036e` |
| oneli-usb2diag1.PRIVATE.RAM-TRIAL.UNSIGNED.img | `571f1bc9b40f6a2901e7d00a6e970f6f909ca74384b25e212fbec3a3ab416500` |
| stock-diag30.img | `55f32f1b9866107ee937446a004c4586ac9312d0614af977395539589453ea1a` |
| Stock diagnostic 10 s | Digest not supplied |
| mainline-diag10.img | `2f8c5ceeeff440c99303a5139356895043f959729d3b87a0194de7a4c0091009` |

Coordinator independently rehashed [producer 16613391660](https://github.com/Drzet/razr2022_nuc/actions/runs/48963434302/artifacts/16613391660) release/Image, SHA-256 `d610e33560193d9f9bd98cda8a500e683fcb72ec95680d7ff61ff9324050f297`, and read release `7.3.0-rc6-oneli-usb2diag1-g8358090d0078`. Owner-reported stock release `5.10.233-android12-9-00008-gf5ac1bdc50ed-ab13743812`. Compare the local packaged kernel separately before future use.

## Decision · diagnostic controls supersede Round 22

[Round 22 adapter assignment](https://github.com/Drzet/razr2022_nuc/blob/99fa3f9b7bc05fbe5b73524e97556dc00c3d5ea3/docs/NEXT_TASKS.md) is archived by revision and suspended. Hold U-Boot, embedded trees, hardware rewrites and the v2 route. Earlier sections below are historical. The immediate experiment changes only the diagnostic PID 1 behaviour on the preserved mainline v4 baseline.

## Round 21 · An embedded tree needs an early consumer

[Boot 7f3fd585](https://github.com/Drzet/razr2022_nuc/commit/7f3fd5854422744943eeca322ca42789b51f0457) accepted for source review. No existing selector was demonstrated for direct ARM64 entry that combines the diagnostic board description with the firmware runtime data. The coordinator checked the pinned Linux early chosen lookup, saved FDT pointer and reservation order. Dynamic pools are allocated before header reservations are processed. A late tree swap cannot reconcile earlier decisions.

The coordinator verified that stock base 0 phandle 0x96 identifies ADSP memory at 0x85700000. The diagnostic DTB uses 0xb4 for that region and 0x96 for an SPI pin state. References must resolve within their own tree. Round 22 tests a limited host-only interface. Real handoff, safe workspace, ramdisk composition, PID1 provenance, storage isolation and USB output remain open. No target work selected.

## Round 20 · Unchanged stock-tree USB route closed

[USB b339e24e](https://github.com/Drzet/razr2022_nuc/commit/b339e24e0a15c9a0ddb01d1312f0b717ac4d67ba) accepted. Coordinator ran the committed Node syntax check and both full CLI modes. Stock output SHA-256 09c4bf85aa1511d3cfc1cc958cd14a1fe3b081f20eb7fb4b11ee0e8a258c49c1 and producer output ab2c844a5c4e525ba0dc194e7e466cb8a88cdcfad852cf157cb18f28352ffa89 match the handoff. Three controls passed per mode.

All nine stock reference predicates failed, spanning controller population and layout, PHY, repeater, I2C, clocks, RPMh, pin control and regulators. A wrapper alias alone cannot deliver the chain. The existing diagnostic tree passed the selected structural checks with 22 built-in settings and four gadget module settings. No driver probe or live USB activity was tested. The earlier v2 return to fastboot remains unexplained. Preserve the existing candidate and pause USB.

## Round 19 · Direct stock-tree USB blocker confirmed offline

[Boot 3c9acf3c](https://github.com/Drzet/razr2022_nuc/commit/3c9acf3c52f3b805d0f6c8c23db4bd93dbf792a4) accepted for source review. No trial with unchanged inputs. Coordinator verified the diagnostic kernel config SHA-256 f7b1895f306b55a92c65449120ec9dbcd561b54a0667d68a1e2cdbcdded8ccfc. Basic interrupt, timer and PSCI drivers are built in. Actual entry and RAM handoff remain unknown. Display output is unproven. Vendor and generic ramdisk compression, PID1 provenance and storage isolation remain separate blockers.

**The October export is preserved in git.** Use [six-tree metadata](https://github.com/Drzet/razr2022_nuc/blob/c0a2ae91156f14d9000c9a159cd3178fd31fbb0b/docs/vpu/evidence/stock-six-fdt-full-properties.json.gz) even though Actions artifact 11734430639 expired. Coordinator verified uncompressed SHA-256 1a07f09d9ce7c3c4c1bcd4317ef634b28197a93bffe464e1c63f737579063465. Both October live DT archives contain zero regular files.

Base 0 usb0 points to /soc/ssusb@a600000 with only qcom,dwc-usb3-msm. PVT overlay 3 targets it at fragments 23 and 50. Neither adds a compatible or status override. The nested snps,dwc3 child does not resolve wrapper discovery. The pinned Qualcomm drivers match qcom,snps-dwc3 or qcom,dwc3 and the wrapper is outside the default OF bus matches. This is a reference metadata comparison, no live temporary tree or proven reason for the earlier v2 return. USB owns the next review.

## Round 18 · Reference loader measured, U-Boot route on hold

[Boot 348e911d](https://github.com/Drzet/razr2022_nuc/commit/348e911d8b096e1b94fea5f9a2f51bc9aec48a8b) accepted for reference layout only. Coordinator verified oneli-round18-reference-evidence.zip SHA-256 2166dec4372f8aae11a74a9e08b6d17b5c59fd089b7fc06675cee3514b7bf19e, CRC and all 22 manifest entries. The saved map and header report agree on image size 0x285d60. The reference is qcom_defconfig with DragonBoard 845c defaults. The archive contains text reports, no ELF. No independent rebuild claimed.

The reported ARM64 text offset 0xffffffff80000000 differs from the verified zero offset in our diagnostic Linux Image. Neither a real placement address nor a collision follows from that field. No matching temporary v4 entry data or read-only observation of the complete handoff is established. Hold U-Boot placement and delivery. The earlier physical attempt was v2. Next assess a direct Linux diagnostic using the firmware-supplied tree.

## Round 17 · Early memory protection remains unproven

[Boot 8bcc7960](https://github.com/Drzet/razr2022_nuc/commit/8bcc7960e6216ce8c8deb76babfdbd103752d8b4) accepted for source review. Coordinator checked the pinned U-Boot startup order, previous-stage data helper and Qualcomm configuration. Early writes and relocation precede LMB protection. The later helper saves the initrd start only. This does not establish whether the external tree also contains an end. The measured Linux inputs total 37,670,383 bytes before FIT and loader overhead. The proposed control-tree embedding is unsuitable as supplied.

A comparable placement replay needs a measured loader layout and a matching temporary v4 handoff. Neither is available yet. The owner's earlier attempt used v2. No U-Boot execution or memory collision on the phone has been observed. Hold image packaging and handset testing.

## Round 16 · Conditional FIT location on the host

[Boot f88f04f8](https://github.com/Drzet/razr2022_nuc/commit/f88f04f8dc65d7f242a8203889f0954e4ae64721) accepted for host scope. Coordinator reproduced baseline, adapted and locate modes with clean pinned U-Boot, normally and under ASan/UBSan with leak detection disabled. All six exited 0. Output was byte-identical per pair and matched the reported hashes. Locator stdout SHA-256 ad286820bfd97b863481ae6835c5ec49d83dc375679b7c28811dc2fe62a9211d.

The reader found a unique pinned 1301-byte inline FIT without a supplied offset in three synthetic layouts. It still required a validated tree, independently accessible mapping, 64-bit bounds, immutable data and expected length and digest. Its 16 KiB test limit cannot accommodate our real kernel. No evidence yet that the phone supplies and preserves the needed range. Early relocation and actual payload placement remain open.

## Round 15 · Host memory reservation test passed

[Boot 89f6f6b5](https://github.com/Drzet/razr2022_nuc/commit/89f6f6b54c9d0cea0073a6c48d2038f7e79556f3) accepted for the synthetic host case only. Coordinator reproduced the unchanged baseline and adapted probe with pinned U-Boot v2025.10, normally and under ASan/UBSan with leak detection disabled. All four exited 0, each pair byte-identical. Baseline stdout matched Round 14 and adapted SHA-256 was a91664c8eec2cc6cef4ce49705d6d6db776d94805823de1c41a79f61131adfb4.

Upstream allocation routines blocked both firmware and both Linux exclusions. The project fixture kept all four in the Linux tree and replay protected those plus the inner initrd. Keep independent whole-range containment within a single RAM bank. The fixture accepts only a fixed synthetic schema. The FIT offset and destination are still supplied. Early relocation, real firmware layout, payload transfer and hardware entry remain unverified. No handset trial selected.

## Round 14 · U-Boot host probe reproduced

[Boot ea471c2f](https://github.com/Drzet/razr2022_nuc/commit/ea471c2fb7b24d5599c4e1d9f267b8d6b0e03be2) accepted as a demonstration of gaps. Coordinator reran the committed native probe with clean U-Boot e50b1e8715011def8aff1588081a2649a2c6cd47 normally and under ASan/UBSan with leak detection disabled. Both exited 0 with stdout SHA-256 34b0217d4d4600a28636083850ab703951d2b4198111507ebd21e575626e2a40.

Selected upstream functions preserved the Linux tree identity, two synthetic banks and the gap between them. The firmware control tree requested both exclusions, the internal control tree neither. The Linux output lost both exclusions and a synthetic chosen marker. Requests were observed with a spy. Allocator enforcement, early relocation, MMU handling and handset entry remain untested. The test supplied the FIT offset and inner initrd bounds. No automatic discovery demonstrated. Hold all target work.

## Round 13 · Appending a tree is insufficient

[Boot b6f1f972](https://github.com/Drzet/razr2022_nuc/commit/b6f1f972d823feba3b4bf184e8423e81f4cd265f) accepted for source review. The Nothing Phone 2 recipe as supplied does not establish a working v4 route. The pinned packer concatenates bytes but only explicitly requests header version 2 for that setting. Our earlier v4 pair carried the tree in a separate vendor_boot. The reviewed Motorola v4 path selects from the vendor buffer and Linux uses the tree passed at entry. No component was shown to select the appended tree. Do not repackage on this basis.

[INFERRED] A temporary U-Boot payload could select a separate Linux tree from a FIT bundle. Its ability to preserve the firmware memory map, reservations and chosen data requires testing. Entry on oneli, platform support, relocation and access to a complete FIT remain unproven. No handset experiment selected.

## Round 12 · Standalone tree decision

[Boot 2cfa9cc9](https://github.com/Drzet/razr2022_nuc/commit/2cfa9cc953b0d96dd501c80a32c2ab20047b4a83) accepted. Coordinator reran the committed tests with the full parser against the original producer and Round 9 archives. All 39 compatibility cases, 25 observed-input cases and 16 collector fixtures passed. Both metadata output hashes match the handoff. The collector correction was tested on host shells only.

Do not build an ID-only variant. On the ranked path, the default four PMIC entries do not provide the sixteen exact model comparisons required to skip the stock overlay. The single exposed Android value cannot establish the ordered model data. No supported full tuple was established. The actual temporary boot path and failure stage remain unknown.

The Nothing Phone 2 recipe is a lead only. Our earlier paired v4 build required a separate generated vendor_boot. Single-download delivery of the Linux board tree remains the decision point.

## Round 11 · Stock Android identification on the physical handset

[Boot b127ed69](https://github.com/Drzet/razr2022_nuc/commit/b127ed69925a6259c4d32f64e4704f17e2ce3559) supplied the field list. The original interactive line produced ten fc errors. [INFERRED] The r helper collided with the shell alias. The owner succeeded with direct loops without that helper. Use the corrected approach for future reads.

Owner-reported stock Android values on 12 December 2026

- soc_id 530, revision 1.0, hw_platform MTP, platform_version 65536, platform_subtype_id 0. platform_oem_variant_id file absent, value unknown.
- pmic_model 65583 (0x1002f), pmic_die_revision 131072 (0x20000). These describe the exposed entry only.
- dtb_idx 0, dtbo_idx 3. Earlier hardware revision PVT 0xc000.

Coordinator reproduced all 39 Round 10 cases and applied the SoC predicate to 530. Reference base 0 passes and base 1 fails. The reference PVT list includes 530 and overlay 3 has board pair 0x45/0xc000. [INFERRED] The reported indices align with this reference ordering. Stock boot does not establish the temporary path, complete PMIC match or failure stage. The supplied tree still lacks the stock overlay targets.

## Round 10 · Chip and board IDs alone are insufficient

[Boot e94b64de](https://github.com/Drzet/razr2022_nuc/commit/e94b64dee93f3a6ae4502d1de03ed03b388496f1) accepted for offline metadata tests. Coordinator ran the committed test with the full repository parser against original producer 16613391660 and Round 9 archive 16622505267. All 39 cases passed and stdout SHA-256 matched `9c461d234e423152b5d35f86664331a6e8901e2356cfe7fe25c7dfecb52b0b63`.

For the reference ranked path, SoC eligibility does not establish a full match. The supplied tree lacks root PMIC metadata required for the full match and lacks the fsa4480 and reserved_memory symbols referenced by stock overlays. The synthetic positive test establishes no physical tuple. Live selection and kernel execution remain unknown. Preserve the trial image. No ID-only patch or stock overlay application.

## Round 9 · Conditional device-tree mismatch

[Boot ea82dc77](https://github.com/Drzet/razr2022_nuc/commit/ea82dc775aafe89f3198f658fa20126e13c04af4) accepted for reference behaviour. The first job failed before acquisition on analyzer syntax. [Corrected run](https://github.com/Drzet/razr2022_nuc/actions/runs/48987089370) succeeded. Coordinator verified [artifact 16622505267](https://github.com/Drzet/razr2022_nuc/actions/runs/48987089370/artifacts/16622505267) SHA-256 `49b39e47379f84286075988c990dac0c6e280c85133464f7f95574b08dbdfd21`, CRC, all nine manifest entries, six unchanged Round 8 analysis files and relevant property names. The producer DTB lacks qcom,msm-id.

The reference requests a named dtbo even with zero recovery DTBO fields on the ordinary temporary path. A valid table selects ranked matching and the supplied tree fails the required SoC match. The single-tree fallback remains possible without a valid table. The handset branch is unknown. A matching ID alone does not establish compatibility with stock overlays. Memory node naming and cell widths are compatible in the reference. Final RAM contents remain unobserved. Preserve the trial image.

## Round 8 · Conditional single-tree support

[Boot 963b8c20](https://github.com/Drzet/razr2022_nuc/commit/963b8c20048b72c4e2c0479b440a5a7cca71983c) accepted for partial static coverage. Coordinator verified [artifact 16621495091](https://github.com/Drzet/razr2022_nuc/actions/runs/48984678404/artifacts/16621495091) SHA-256 `52e299d499ef4eee47ed7f289c7ff72f22ff3aa1c24056a1f5f3dc297e001a2b`, CRC, seven manifest entries, four unchanged Round 6 files and key branch and loop instructions.

The public Motorola v2 calculation lands at the supplied tree. With no valid DTBO table, a single raw FDT can be copied after ranked matching fails. A valid DTBO table instead selects a ranked path without that fallback. Which path ran remains unknown. The update loop can continue after an individual insertion error. [INFERRED] It supplies RAM banks, but exact node lookup and property writes are unresolved. The new extractor recovered zero property references. Passing CI alone cannot close those gaps. No demonstrated candidate defect or confirmed Linux execution.

## Round 7 · Device tree and RAM

[Boot 8ee8e466](https://github.com/Drzet/razr2022_nuc/commit/8ee8e466dd97e93f42d1b4f6e1c83ddeabdb7164) accepted. Coordinator verified that the generic v2 image contains the 108326-byte producer DTB once at offset 37568512, with no qcom,msm-id or qcom,board-id and a zero size in /memory@a0000000/reg. This describes the offline input. The final tree passed to Linux remains unknown.

The Qualcomm comparator can accept one raw tree without IDs on one path and can supply RAM from firmware. Neither behaviour is established on this Motorola path. The recovered reference contains calls to 0x67ef0 and 0x73820 but lacks their bodies. [INFERRED] These are the selection and update stages respectively. Neither suspected defect justifies changing the candidate or repeating the trial. Round 8 targets those missing routines.

## Round 6 · October evidence restored

[Boot d5974e0b](https://github.com/Drzet/razr2022_nuc/commit/d5974e0bcad44c732622a1b026b328912ed6d38c) accepted. [Run 48982327444](https://github.com/Drzet/razr2022_nuc/actions/runs/48982327444) succeeded. [Artifact 16620660881](https://github.com/Drzet/razr2022_nuc/actions/runs/48982327444/artifacts/16620660881) expires 2027-03-12. Coordinator independently checked the separately saved github-actions-artifact-16620660881.zip, 447810 bytes, SHA-256 `b93d6e49794460d07dae71c26d14127dee961bd12ab1bc15ae3523a7c479927d`. CRC and five manifest entries passed. All four analysis files matched the October report hashes. New provenance is expected. No regeneration needed.

In the public reference the load/auth return and length check precede a success-side response call, which precedes the separate Linux loading routine. [INFERRED] This likely corresponds to the observed OKAY, but the literal response and live handset path are unverified. Later failure remains possible before kernel entry. The reason for the return is unresolved. Round 7 reviewed DT selection and memory description.

## Round 5 · loader review

[Boot 92f92e71](https://github.com/Drzet/razr2022_nuc/commit/92f92e713c75eef623c335811f925fb16d255311) accepted for the limits of existing evidence. The two OKAY responses cannot identify kernel entry. The current DTB needs loader memory fixups and lacks Qualcomm board/MSM IDs. No observed rejection establishes that either caused the return. The unchanged USB path does not locate the failure.

An owner-operated stock Android SYSTEM_LAST_KMSG capture could provide positive evidence if timestamped and attributable to the diagnostic release. Absence is inconclusive. The delivered initramfs lacks the modular ramoops backend, the DTB lacks its node and PSTORE_CONSOLE is disabled.

Coordinator confirmed empty artifact lists and direct HTTP 404 for artifacts 12356911086 and 12364725668. The October 15 inventory and loader-structure ZIPs are different outputs. Both job logs, reports, member hashes and the combined generator remain available. Recovery completed in Round 6.

## First RAM trial · 12 December 2026

Owner-reported oneli trial using the Round 4 private filename from Termux. Host transfer 36,796 KiB OKAY in 0.846 s, Booting OKAY in 10.405 s, total 11.289 s. Transfer size matches the candidate. No independent host-side digest was supplied for this attempt.

The handset displayed the unlocked warning, briefly showed an animation, then returned to fastboot without operator intervention. No diagnostic serial transcript or confirmed ACM enumeration was reported. This does not exclude transient USB activity. The same host USB path was reported and cannot establish reset history.

Before the explicit stock reboot, reason had changed from “Volume down key pressed” to “Reboot mode set to fastboot”. The separate boot-reason variable was unsupported. Slot A remained active and bootable. Slot B remained marked unbootable. Both successful flags, both retry counts (6), and enforcing verity were unchanged. The owner then issued a normal fastboot reboot and confirmed Android started.

**Outcome** — stock return confirmed. The resident diagnostic was not observed. Neither the final loader stage nor the cause of the return is established. No evidence yet warrants a USB driver change or another identical trial.

## Round 4 · private USB2 RAM candidate verified offline

[Assignment](https://github.com/Drzet/razr2022_nuc/commit/a80a7f9b05a1d4a2be2ab7de9c5213238b8afc7b) complete. The owner has the private output. No native Linux execution or live USB transcript yet.

- [Userspace delivery 648b1587](https://github.com/Drzet/razr2022_nuc/commit/648b15872b34bde68811618f737bfe530284b661), [run 48969089937](https://github.com/Drzet/razr2022_nuc/actions/runs/48969089937) passed. Artifact 16613834667 SHA-256 `b8f35c4fea09f1cd056cc46941ab49ec13a875341a64271a0f69cfab3a42489d`. Coordinator reran 18 host fixtures and checked the recorded QEMU shutdown, hold and no-controller results. No-controller fallback is intentional. QEMU did not exercise the physical USB path.
- [Boot delivery 3da4a2c8](https://github.com/Drzet/razr2022_nuc/commit/3da4a2c84c54b528680bb3f403c0307b3783887a), [run 48971669317](https://github.com/Drzet/razr2022_nuc/actions/runs/48971669317) passed. Use corrected finalizer 16615796015 SHA-256 `5ca7699736c10cfcf641a66638b27939e29eb36f14e55388832896e4563d1260`. Earlier bundle 16615093814 superseded. The generic CI image has USB diagnostics disabled.
- Coordinator verified all 21 bundle manifest entries and both input ZIPs, ran the finalizer fixtures and private AOSP pack/unpack/repack, then separately compared embedded kernel, ramdisk and DTB with the pinned inputs. The 29-member archive includes the matching modules. Only the command-line field differs from the generic image. The private output is unsigned, output-only and uses a shared, non-unique testing identity for this isolated bench only. No redistribution, sale, manufacture or publication.
- Private `oneli-usb2diag1.PRIVATE.RAM-TRIAL.UNSIGNED.img` is 37,679,104 bytes, SHA-256 `571f1bc9b40f6a2901e7d00a6e970f6f909ca74384b25e212fbec3a3ab416500`. No interactive shell or QEMU shutdown argument. Actual USB current and charging behaviour remain unmeasured. The 2 mA declaration does not establish either.

### Owner-reported bootloader observations · 12 December

Redacted summary only. Product and board oneli, XT2251-1 PVT, UEFI/ABL c66ed235df0, Android 14 U2SLS34.1-42-14-11. Bootloader fastboot (is-userspace no), securestate flashing_unlocked, secure yes, verity enforcing, download maximum 805306368 bytes. Download capacity is sufficient. Loader acceptance of this unsigned v2 image remains unknown.

Active slot A is successful and bootable. Slot B reports both successful and unbootable. Preserve the flags as observed and do not assume B can boot. Owner reported stock Android returned. A forced restart from a stalled Linux payload remains untested.

Primary display `csot_nt37701A_667_1080x2400_dsc_cmd_v2`, secondary `boe_269_800x600_cmd`. The loader identifies both command-mode panels. This resolves the reported panel names only. Framebuffer address, ownership, stride and live scanout across handoff remain unknown.

## Round 3 review · 12 December 2026

**Kernel and modules accepted for packaging in Round 3.** The [Boot handoff](https://github.com/Drzet/razr2022_nuc/commit/97f8fe2e9bfd88c09b4ed165d99505c96a814abb) captured a running job. [Corrected run 48963434302](https://github.com/Drzet/razr2022_nuc/actions/runs/48963434302) completed successfully, including DT validation, Image, modules, MODPOST and installation. The earlier failed DT parse was corrected by ordering status before node deletion. Do not rebuild.

| Input | Verified identity |
| --- | --- |
| [Kernel](https://github.com/Drzet/linux/commit/8358090d0078139dcb5ac47d66a441232abd3822) | `8358090d0078139dcb5ac47d66a441232abd3822` |
| Tested workflow | `c21cb59e17a0fc32184101455663ccafd04745fc` |
| Release | `7.3.0-rc6-oneli-usb2diag1-g8358090d0078` |
| [ZIP 16613391660](https://github.com/Drzet/razr2022_nuc/actions/runs/48963434302/artifacts/16613391660) · 44,661,310 bytes | `b7e9e2ceb7f9ab827d8a3781302cd37294cf38c6043246f0a2bd29fd4526f7a1` |
| Image · 36,502,016 bytes | `d610e33560193d9f9bd98cda8a500e683fcb72ec95680d7ff61ff9324050f297` |
| DTB | `a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2` |
| kernel.config | `f7b1895f306b55a92c65449120ec9dbcd561b54a0667d68a1e2cdbcdded8ccfc` |
| radio-modules.tar.zst | `e1ed2be277cae0152eb3ccf0b1d807884622ad65479920ffa54aace7967c8a24` |

Coordinator independently verified the ZIP, 10 release checksums, ARM64 Image header (runtime size 37,224,448 bytes), all 1,175 module hashes, inventory, AArch64 ELF and vermagic release strings. Config diff against the reproduced baseline contains only the four planned m to y transport changes. Resolved DTS shows peripheral DWC3, enabled HS PHY and PTN link. CI load order is libcomposite, u_serial, usb_f_acm. PCI pre-power remains separate. These checks do not prove physical clocks, supplies or enumeration.

[Userspace review 1f08e6ba](https://github.com/Drzet/razr2022_nuc/commit/1f08e6ba0e458aaec9a818d550f55ffe763c1e48) accepted for design only. Select the [Microsoft IAD parent](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-interface-association-descriptor) EF/02/01 with one ACM function and the shared [private test policy](https://pid.codes/1209/0001/) under the restrictions in the round 4 queue. CONFIG_USB_GADGET_VBUS_DRAW=2 is a descriptor input, not a measured current. Verify actual power behaviour separately. Windows binding remains untested.

## Round 2 review · 12 December 2026

[Round 2 scope](https://github.com/Drzet/razr2022_nuc/blob/9e5c213d4525af470817866b77c0455d5175bce7/docs/NEXT_TASKS.md) complete. Accepted for implementation and offline validation. At that review integration was pending.

- [USB 196f368f](https://github.com/Drzet/razr2022_nuc/commit/196f368fc0b1d261a0a964ef7dfb4d382275ee21). Verified the four-line [clock patch](https://github.com/torvalds/linux/commit/0645645582ee82e834e4039cf069671c8eb411af) and the existing single source clock in sm8475.dtsi. Select the parented eUSB gate plus paired PHY reference change. Existing clock framework handles sequencing. No new driver required for this decision.
- [Power a963ed40](https://github.com/Drzet/razr2022_nuc/commit/a963ed4077cac414651e417e76a4a578f2850a02). Accept the fixed board constraints for the diagnostic source candidate. The pinned BOB table starts at 3000000 µV with 32000 µV steps. Selector 10 gives 3320000 µV. [INFERRED] This floor provides nominal margin over the 3080000 µV L2B selector. Actual dropout and behaviour under combined load remain unverified.
- [Boot b9166dab](https://github.com/Drzet/razr2022_nuc/commit/b9166dab80d85261f6045538e72985991cf728d1). [Run 48960688966](https://github.com/Drzet/razr2022_nuc/actions/runs/48960688966) remains **FAILED**. The historical snapshot conflicted with runner binutils-common and libelf1t64. The separate December diagnostic preflight passed. No full compilation attempted.

Coordinator downloaded [artifact 16611311698](https://github.com/Drzet/razr2022_nuc/actions/runs/48960688966/artifacts/16611311698), verified ZIP SHA-256 `c7ba96c1f1ad0b0005ba4b185148ad8dbb87a9cad90a22b335a5057bd576c026` and compared the reduced config directly with the verified 1 December package. Exactly one byte differs at position 171 in CONFIG_CC_VERSION_TEXT (24.04.1 to 24.04.2). All feature selections match. Accept snapshot `20261211T214512Z`, GCC `13.3.0-6ubuntu2~24.04.2cross1`, binutils `2.42-4ubuntu2.11`, Rust 1.99.0 and pahole 1.25 for the new diagnostic. Baseline broad SHA-256 `b4c8afae1dbed6c626b0ad4e687744cde098e0c5a25355dab4b697875f7e1b63`, reduced `4a4faf9c58b0a4e79ed96d63e9ded892fe6e48ec1c2a475a013cb7ef0516d227`. These precede intentional USB changes. Keep prior acceptance identities unchanged.

## Round 1 review · 12 December 2026

All four deliveries satisfy the [round 1 scope](https://github.com/Drzet/razr2022_nuc/blob/0def800719b788bd8307aca53f0d5098a282abae/docs/NEXT_TASKS.md). Acceptance is limited to the evidence below. USB serial is the primary target. At that review the payload was a prototype.

- [usb 5cab6dde](https://github.com/Drzet/razr2022_nuc/commit/5cab6ddea58debfcb1449141afc491c87ac68505) — Fixed peripheral mode is supported in the controller code. The pinned GCC has distinct eUSB and USB gates. The PHY consumes a rate-bearing reference. Gate ownership and L5B, L10C and BOB parent votes remain open. [INFERRED] Physical attachment and repeater behaviour need handset validation.
- [boot edc79fc7](https://github.com/Drzet/razr2022_nuc/commit/edc79fc7a16108933618b9a96c30589f81d05ba1) — The preflight design preserves historical checks and separates future configuration changes. Availability of the exact signed Ubuntu package set remains unproven. No recovery rerun.
- [userspace 30ca68eb](https://github.com/Drzet/razr2022_nuc/commit/30ca68eb49d4347395672aaca555d87c1a713af4) — Opt-in ACM prototype accepted for host scope. Coordinator reran all 12 fixtures successfully and staged a derivative from the December ramdisk, config, module archive and digest list. Host modinfo was absent, so a temporary readelf adapter extracted vermagic from .modinfo. The archive passed structural checks with libcomposite, u_serial and usb_f_acm in that order. No ARM64 execution, hardware enumeration or live serial transcript. Transport modules are outside this closure.
- [display-earlycon 4909839c](https://github.com/Drzet/razr2022_nuc/commit/4909839c7d2069d0a5c0844c610de6e84174f98a) — The agent found command-mode DSI definitions for both screens. [INFERRED] A static logo can persist without the panel reading changed RAM. The supplied DT lacks a usable simple-framebuffer handoff. Neither screen is cleared for writes.

December config has I2C_QCOM_GENI, QCOM_GPI_DMA, PHY_NXP_PTN3222 and PHY_SNPS_EUSB2 modular. The proposed next kernel should build the transport chain in and verify the resolved config. The ACM payload alone cannot activate a disabled controller. Success requires a fresh host serial transcript with RAZR_USB_ACM_READY_V1, the expected Linux release and kernel output.

## Available diskless diagnostic

The owner holds `oneli-ram-trial-v2-2026-12-01.zip` outside Git. The October GitHub artifacts for the broad kernel, reduced config, reduced modules and v2 trial were absent when checked. Do not use an October image checksum for the December rebuild.

| Item | Verified SHA-256 |
| --- | --- |
| December ZIP | `394735c2bb527cb5a425bd1ac236935143dd952c475f904621553df32fd79b13` |
| `oneli-reduced-radio-diag-boot-v2.2026-12-01.RAM-TRIAL.UNSIGNED.img` (37,572,608 bytes) | `5014d5bdf9da636101bc374f65cbcef7e602648f246658352738fc139b43ceaf` |
| Reduced config | `97ee634780847771163608e353e0086eceee6347ccd42a4d9d87d04f967981be` |
| Oneli DTB | `70d5c7b08ddda1c0974ac85e95bb1328528bb533c344a0681b5e95b88cd17435` |

Source recorded as Drzet/linux `7f3865ee17c37146e183a45cd8ff2b6c59d0e9ce`, release `7.3.0-rc6-oneli-reduced1-g7f3865ee17c3`. Independent review verified 8 manifest entries, embedded kernel, ramdisk and DTB, v2 layout and ID, all 1,179 module digests and release strings, and the embedded PCI module against the archive. The reduced config and DTB match October. Kernel, ramdisk and image hashes differ. Recorded QEMU logs show module insertion, readiness and separate hold and shutdown tests. No fresh QEMU or handset run was performed during review.

The December payload has no USB console or display logging. The board source disables USB controller, HS PHY and repeater transport. Gadget modules in the separate archive do not provide an active console. The isolated earlycon port requires verified framebuffer ownership and geometry plus evidence of live scanout. No device trial, flash, unlock or slot change is assigned.

## Recovery failures · 11 December

Both GitHub runs stopped at the broad config checksum before kernel compilation. Neither produced a boot image.

- [Run 48879536660](https://github.com/Drzet/razr2022_nuc/actions/runs/48879536660) used GCC package `13.3.0-6ubuntu2~24.04.1cross1`. Both uploads contained only toolchain.txt. [INFERRED] Runner Rust drift may have contributed. The failed config was not retained, so the precise cause remains unknown.
- [Run 48882251656](https://github.com/Drzet/razr2022_nuc/actions/runs/48882251656) pinned Rust 1.99.0 but installed GCC `13.3.0-6ubuntu2~24.04.2cross1`. Both uploads contained the same six evidence files. The broad config hashed to `b4c8afae1dbed6c626b0ad4e687744cde098e0c5a25355dab4b697875f7e1b63`. Changing only the Ubuntu suffix from 24.04.2 to 24.04.1 in CONFIG_CC_VERSION_TEXT on a diagnostic copy reproduced the accepted `e10f77e9c982a4c3c81c94e69922ad8ae623b71e99df88e40c415e5a6fc0b273`. This isolates the difference. Actual builds must use the intended toolchain.

## October acceptance record

The following results describe their original scope. Historical artifact IDs identify evidence and do not imply current availability. Only the main assignment queue selects new work.

**Combined radio kernel 7f3865e is accepted for development source/build scope: Image, DTB, matching modules and dependency records pass. Userspace radio packaging and diskless early-loader QEMU tests are accepted. Prepared Debian rootfs systemd/network/DNS/module smoke now passes. The signed regulatory database correction passes focused QEMU validation with the existing kernel. VPU RESUME adaptation passes source/host/build review and remains disabled. The reduced Image/modules and Debian rootfs pass both early-loader and combined runtime QEMU tests. Isolated earlycon production-path host tests and ARM64 object compilation are accepted; the native boot/vendor_boot bundle now passes offline packaging checks. Boot's component-acquisition findings are accepted for bounded static scope; the self-contained v2 RAM-trial image is now accepted for offline structure.

| Owner | Reviewed state |
| --- | --- |
| DP | Kernel d28598f; run 38987006218 host/schema and real ARM64 module/modpost PASS |
| Boot | Kernel 7f3865e; run 39050113058 full combined build PASS |
| Wireless | Kernel 5d191e2 accepted; final successful result now recorded in handoff |
| Power | b8e85bb wireless map/L7E review accepted |
| USB | Project 3c949fe; CI 57d4d32 / 305bc34 accepted |
| VPU | Kernel daf47c5 / project c0a2ae9 accepted; packet tests and ARM64 build PASS |
| Userspace | Tested c1b8f0a; delivery b82a4f1; run 39237882830 both QEMU guests PASS |
| GPU/display | Kernel 0739fea / project cd98f2a; production scanner/render/remap host tests and ARM64 object PASS |

Accepted legacy diagnostic integration **2b5acf108ae37040ac1e652e029bb37f5609e886**, [integration manifest](../configs/accepted-integration-2026-10-12.json) and [diagnostic-v2 manifest](../configs/accepted-native-console-v2-2026-10-13.json) unchanged. New radio development build **7f3865ee17c37146e183a45cd8ff2b6c59d0e9ce**, artifact **12109240146**, is accepted for Userspace consumption; it does not replace the packaged diagnostic-v2 release.

## Eqs audit review — 2026-10-22

[Coordinator assessment](COORDINATOR_EQS_AUDIT_REVIEW_2026-10-22.md): pinned eqs/oneli source comparison corroborates SE18/L8C redriver wiring and AUX GPIO2/71. The WAS7227Q binding and powered SBU driver already exist in accepted d28598f; do not repeat their implementation or tests. PTN BUK identity policy remains accepted. No new native boot, UART-access or display solution was established.

## Remaining work and qualifications

- Wireless branch implements optional WCN6855 vddasd in the existing common regulator sequence. Host coverage uses mocked regulator/shared-consumer accounting; it is not kernel lifetime or hardware proof. The incorrect inline-function export assertion is corrected; actual ARM64 module link/MODPOST passes. Runtime lifetime and hardware behavior remain untested.
- Boot has enabled the reviewed radio paths with deliberate voltage envelopes and supported selectors; unrelated UFS-only outputs remain disabled. Low stock initial voltage is not itself a fault. Parent mapping and installed hardware compatibility retain [INFERRED] labels where based on reference evidence.
- Normal Linux drivers select firmware revisions; physical PCI/HCI identity and missing board-data entries are runtime checks, not requirements before disabled staging.
- SWCTRL GPIO82 is not actively consumed by current upstream PMU; do not invent output behavior. Preserve diagnostic UART7 and established USB/DP pins.
- DP source/build acceptance does not establish external-display operation, board power or sleep/wake.
- VPU remains disabled/unintegrated. /3 is [INFERRED, USER-ACCEPTED FOR DEVELOPMENT]; retained 480-fps startup limits, IOVA errors, uncertain OPP recovery and reclamation remain explicit.
- Shared USB/DP L2B and PTN 3.080V selector result remain accepted; 8mV rounding is non-blocking. No new BUK chip-ID gate.
- UART7 is the best evidenced early-output route, conditional on physical access/logic level. Stock splash/ramoops reservations are not working consoles; live memory/retention/readback remain untested. No repeated broad bootloader research is selected.

[Canonical schematic evidence](oneli_schematic_evidence_2026-10-15.md) remains authoritative. No phone Linux execution, wireless association, BT pairing or DP display result is claimed.

Reduced development artifact **12153785196**, release **7.3.0-rc6-oneli-reduced1-g7f3865ee17c3**, is accepted for build/package scope. Image 36,436,480 bytes; 1,179 matching modules. It reuses kernel source 7f3865e and the accepted DTB. QEMU compatibility for this variant now passes with rootfs artifact 12180241062 and early/evidence artifact 12180445735; neither older release is replaced.

Native diagnostic bundle **12338654148**, tested project **31d75a7**, final delivery **cddb2bf**, is accepted for offline structure. It contains our generated boot-v4 and vendor_boot-v4, not stock vendor_boot. Source/log/artifact metadata review is complete; no hardware execution or coordinator byte-level artifact rehash is claimed in this review. The selected experiment candidate is now the self-contained header-v2 image; split-v4 installation is not selected.

Component-acquisition delivery **d6b2160** reviewed: static evidence accepted, runtime callback/source behavior still unresolved. Coordinator verified the ZIP and all four member hashes of artifact **12364725668**, inspected the recorded main-function coverage and selected instructions. Run **39638655285** remains FAILED due to a post-analysis assertion; the useful output is accepted without relabeling CI. V2 packaging subsequently passed run **39642219570**, tested **a9b5b0288341820e29772ae96f7f6805c4b2b9fe**, delivery **cc8caae0dd7c7f2bb030cd167e69f366aec876d4**. Coordinator independently verified artifact **12365726243**, six manifest entries and embedded Image/ramdisk/DTB bytes. October candidate SHA256 **5176f3d442fc7c307d80ac23c2e87659d6d5975a594a6ee8388331046f4a8e31**. No Motorola boot success is claimed. Stock vendor_boot and all handset partitions remain unchanged; split-v4 installation is not selected.
