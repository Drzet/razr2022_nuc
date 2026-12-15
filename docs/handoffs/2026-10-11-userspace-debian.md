# Userspace · LED-kernel dedicated CHOSEN site profile · offline PASS / retained ELF

Sol dispatched at main `ee8c75ea1883e3dc2ff3515b5458cd79d277e21d`; pinned/rechecked main, read AGENTS/NEXT_TASKS/WORKFLOW and [accepted site handoff daf96a0](https://github.com/Drzet/razr2022_nuc/blob/daf96a00b2e5418d22c42ffa687e612da2a4af3a/docs/handoffs/2026-10-11-userspace-debian.md). Isolated branch `razr/userspace-led-chosen-site` from exact accepted tested source `f9015aac954ee1fbc63bbcffc342f5250960561a`; original branch unchanged. Reused [accepted same-kernel grouped qualification](https://github.com/Drzet/razr2022_nuc/blob/6ad6859fd3ac3bea573f804858eb1d1e5183148b/docs/handoffs/2026-10-11-userspace-debian.md) toolchain/producer and static verification adaptation. No other Userspace/Boot branches modified, no control ELF, kernel build, LED/gadget worker or activation, unwrapped standalone execution, local Codex/files, packaging, handset/USB or monitor work. All existing images preserved.

## Qualified ordinary ELF

[Tested source 5cc4ee40ad7a7194a3e8156db58ccb910df40258](https://github.com/Drzet/razr2022_nuc/commit/5cc4ee40ad7a7194a3e8156db58ccb910df40258). [CI49638533226](https://github.com/Drzet/razr2022_nuc/actions/runs/49638533226), job152878737802 SUCCESS. Ordinary unencrypted [ELF/report artifact16925857035](https://github.com/Drzet/razr2022_nuc/actions/runs/49638533226/artifacts/16925857035), ZIP296028 bytes SHA256 `553554ec14545839c93ca1854005944a631dff671d2ec497a2ae6f5d18fcd4d0`. [Full text evidence16926066968](https://github.com/Drzet/razr2022_nuc/actions/runs/49638533226/artifacts/16926066968), ZIP17388 bytes SHA256 `6b89301a1ddcec56f1b28eabfa4ebac8635c04f3508b0bac251821e7e4e12589`. Run status, decoded job logs and artifact metadata independently checked. Archive digests from upload logs agree with metadata. No independent archive or ELF byte download/hash here; CI verified retained first-build readback and repeat identity. Owner verifies retrieved bytes and copies durable before expiry.

| Member | Bytes | SHA256 |
|---|---:|---|
| profile.elf | 701808 | 6c0db838bacd8a3c3a8e989edb57b60759b866721888c9f8db37772b11a157fd |
| qualification-report.json | 1161 | f5f63d2fccc56acf50674b87c7b7ef3872a5bddac297922bcac585788502d353 |

Report independently reconstructed from actual CI log (sorted keys, two-space indent, final LF), digest matched. [Boot7 dedicated packager](https://github.com/Drzet/razr2022_nuc/blob/74a6aee0fd97761752efb4354d290d0fcb5dea5d/scripts/package_oneli_led_chosen_site.py) schema independently checked during assignment (Boot qualification separate/in progress). Report schema oneli-led-chosen-site-qualification-v1, entry profile, PASS, exact kernel/release/source/ELF and four source pins below, release header pin, repeat_builds2, static_elf/strict_imports/negative_symbols/stack_guards/exclusive_markers PASS, wrapped_cases host121/sanitizer121/arm64121, standalone_executed/led_activation/gadget_activation false. Matches wrapper's exact field set, source pins, equal count>=118. Binding schema oneli-led-chosen-site-binding-v1, same fixed producer/base and actual tested source/report/ELF, qualification_handoff must name this immutable handoff. Binding candidate in separate follow-up metadata-only commit; Sol must review and approve its exact digest. No assumption of packaging acceptance.

## Kernel ABI and exact source

Retained kernel `026dc9430077222e734a0edc551b72a85c892fc4`, release `7.3.0-rc6-g026dc9430077`, [producer16903051178](https://github.com/Drzet/razr2022_nuc/actions/runs/49582395464/artifacts/16903051178), ZIP84888420 bytes SHA256 a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d; Image37095936 SHA256 d49b4e4c956acc8ddea0bfca776eea068588537f88719821c6e6917e91aa3acb. CI checked producer run/head/success/artifact size and digest; retained producer linkage and DT audit reused, no kernel download/rebuild. Retained QEMU16903041280 ZIP SHA256 a099128071668c4f3e05128b124cc082a6f60a2059a11921f8b2177d612d11fd downloaded in CI, exact three unique members CRC, results SHA25650045149469a432b706b231ccbaa91b2f3f7739d449c070622854e6d29b5c9f6, eleven exact tuples, nine fallback and two selected early PI only. No new native initialization witness.

Independently read exact kernel [site ABI header](https://github.com/Drzet/linux/blob/026dc9430077222e734a0edc551b72a85c892fc4/arch/arm64/kernel/pi/oneli-fdt-status.h) blob da76e43dd7ae4ba3f929ccd76fbada47a1bcb23d and [sysfs writer](https://github.com/Drzet/linux/blob/026dc9430077222e734a0edc551b72a85c892fc4/arch/arm64/kernel/setup.c#L214) blob31acb68e5fcab23f2c37f70c95b6927f389a25ea; both byte-identical to original accepted kernel931a386b. Canonical RO v1 S V F LF, site normalized to 1..14 only for CHOSEN6/V1, else zero. All 14 predicates explicitly checked against [current selector](https://github.com/Drzet/linux/blob/026dc9430077222e734a0edc551b72a85c892fc4/arch/arm64/kernel/pi/oneli-fdt-test.h#L733), blob418e263cca5ea7a771d9460019ed345f00bcb422. Original predicate file blob178b17f6ba15b0479e7ba17832d97d6db6ea1cc3 differs (do not claim unchanged selector source), IDs and intended site semantics preserved. Shape/keys first, MMI/args next, console, seeds, initrd last. No new kernel logic needed; reuse original GPL-2.0-only consumer. Existing marker N1_CHOSEN_SITE_PROFILE_V1 retained. Sole production delta kernel.release old931a386b -> 026dc943. Four source hashes independently verified and CI pinned:
- profile.h b8ae0ca8a4b6b4794867d8ac0175f4a1627ba5f9f1468419345d80592313d393
- init.c 4c9c84e7a0c9a5b83189f5b76504bf2f7d0b33c758b5bf289c4b37d4e5fd991d
- control41.c 2eb2b22b9a994a46d0a909d0f515b09d7aa93235f36cfd7ed014f19c96ecac92 (source only, not built)
- kernel.release 92f298b57a65585768c71d5c718e41ed0a27cad75e238771d36ea843ddc14a92

Generated release header SHA256 ff94374efd61fe9ff6bc2b62e3806ffb11fe3289154222433b75f88d62bbe43f. Exact compare vs accepted base changes only release, C fixture (old release guards, three additional tuples), verifier, scoped workflow. Reverse reconstruction of fixture checked against old accepted hash. Changed fixture SHA256 d784f5f8b0f70390bca3dff4d3792606e9a819b7b436b166719f1084885a853d, verifier ce06ca8eadcf86e79e64335627ac0f7cab43a4d7fedbdfcdc80141cb0d59ab90, workflow d9be02c18af2e662f6d1c33403ec3c0646c7c73466a28d9ff8a63c415af9cbeb. All shared pins unchanged and verified.

## Delay table and inference limits

D=15+26*slot seconds unchanged. Slot0 observation failure/non-CHOSEN (including coherent SELECTED), slot15 release/uname failure. Positive 1..14 requires coherent stock fallback CHOSEN6/V1/R0 and exact matching site; unavailable site0 not a positive result; root contradiction/unknown root/identity timeout and unsafe clock/sleep preserve hold. Site1 is NOT SELECTED. 10s observation cutoff, ordinary restart, nominal 15s returned-call retry/hold unchanged.

| Site | Meaning | Delay s | Illustrative return s* |
|---:|---|---:|---:|
| 1 | Structure | 41 | 63.692 |
| 2 | Keys | 67 | 89.692 |
| 3 | mmi,bootconfig | 93 | 115.692 |
| 4 | Bootargs shape | 119 | 141.692 |
| 5 | Bootargs token syntax | 145 | 167.692 |
| 6 | Forbidden bootargs prefix | 171 | 193.692 |
| 7 | linux,stdout-path present | 197 | 219.692 |
| 8 | Stock console | 223 | 245.692 |
| 9 | Template console | 249 | 271.692 |
| 10 | KASLR width | 275 | 297.692 |
| 11 | RNG length | 301 | 323.692 |
| 12 | Initrd endpoint shape | 327 | 349.692 |
| 13 | Initrd range/order | 353 | 375.692 |
| 14 | Kernel/initrd placement window | 379 | 401.692 |

*Illustrative offset22.692s conditional on grouped slot8 normal restart, derived 245.692-223; NOT independent calibration. Grouped result 245.692s reported by Sol/queue, [INFERRED] compatible with grouped slot8 (sites3..14), cannot map old measurement to site8 despite same delay. Reconstructed captured-based bootargs reported passing exact parser, not a live capture; no sites excluded on that basis. No raw live selector read. Slot0/15 illustrative centres37.692/427.692s.

Exact decoder unchanged except release. Requires exact site marker/release, accepted calibration, matched image/path, clean single return and reset/retry exclusion; integer elapsed>=0 and overhead integer0..25000 inclusive. Normal centre D+O inclusive ±5000ms, nominal retry centre D+O+15000 inclusive ±5000ms; reject any retry window, no nearest match. Fixed-O minimum centre spacing11s, 1s gap between closest inclusive windows. Latest accepted normal upper435000ms, nominal retry upper450000ms at maximum overhead. Outside any window -> None. Unknown overhead/path/retry can create real ambiguity despite fixed-O disjoint windows; e.g. 245.692s could be site8 normal with O22.692 or site8 retry with O7.692. Decoder tests reject grouped profile and uncalibrated use. Real syscall latency/watchdog/manual reset not bounded by nominal model. No formal site classification without justified calibration and independent reset exclusions.

## Qualification

121 unique named cases in each mode normal host, ASan/UBSan and wrapped static ARM64 qemu-user (363 total), byte-identical logs. 20160 tuple/root combinations per mode, actual disposable record files for all14 sites and exact eleven current producer tuples (three additional cases vs original118), malformed/missing/unavailable/site/root/release/uname controls, real blocked third-read, cutoff/restart/retry/hold. Previous reporting release rejected in native and fallback paths. Decoder450001 integer-ms comparisons at illustrative offset, plus320 edge tests across O0/25000 and all16 slots, exact integer/type/boolean bounds, old release/profile, grouped marker, uncalibrated and retry exclusions. No production mapping change. Exact 33 application imports (accepted nm hash478fbf61a396159a1a50c30af3b029d886d43f1ac29e1a18db95fd61cf9d6d72), 36 allowed and17 required plus two guard relocations, static AArch64 ELF64 ET_EXEC, no PT_INTERP/DYNAMIC/NEEDED/W+X, NX stack, exact marker/record/release, no other profile or experimental/LED/gadget/module/tty/shell markers or prohibited process-launch symbols. Two repeat profile-only builds equal; retained first verified readback. Pinned Ubuntu24.04 cross-toolchain identical to accepted grouped qualification; specs6d49bdb2e2c3640a12374c76b8ea244d4ceb61b73cca84abd102cb9b7cc36ba8, CFLAGS/LDFLAGS unchanged. [Workflow](https://github.com/Drzet/razr2022_nuc/blob/5cc4ee40ad7a7194a3e8156db58ccb910df40258/.github/workflows/userspace-chosen-profile.yml) exact reproduction. First run PASS; no control option permitted; no standalone ELF execution.

## Owner assembly inputs (not performed)

Use exact approved Boot7 dedicated site wrapper and accepted stock inputs, producer16903051178, artifact16925857035 profile.elf and qualification-report.json, binding candidate follow-up and Sol-approved digest. Dedicated entry profile only, new output oneli-led-chosen-site-profile. No recompilation, no second control, no overwriting prior images. Boot7 handles independent pack/verify contract; Sol must review that handoff and exact binding/ELF/report hashes before owner assembly. No handset or packaging authorization in this handoff.

**STOP.** Offline qualified dedicated site profile and retained ordinary ELF/report delivered. Physical calibration and site result remain provisional. No handset work.
