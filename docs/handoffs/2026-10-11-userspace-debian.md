# Userspace · Discard-candidate grouped status/site profile and short control · offline PASS

Issuing main `4bb33dce24b6895fa589fd7e9bfdd47fa73e8911`. Read AGENTS, NEXT_TASKS, WORKFLOW and STATUS. Isolated `razr/userspace-chosen-discard` from [accepted CHOSEN profile daf96a00b2e5418d22c42ffa687e612da2a4af3a](https://github.com/Drzet/razr2022_nuc/blob/daf96a00b2e5418d22c42ffa687e612da2a4af3a/docs/handoffs/2026-10-11-userspace-debian.md); [tested implementation 25719f5ed5a4299f24e22ede512649ed2cb8aa76](https://github.com/Drzet/razr2022_nuc/commit/25719f5ed5a4299f24e22ede512649ed2cb8aa76). Current queue permits only coordinator-run verified queued RAM tests; none queued in this assignment. No device, USB, private data, packaging, executable publication, kernel work, merge, promotion or slot change. All older profiles, source, ABIs and images preserved. Rechecked main and every previous Userspace branch.

## Exact producer and contract

[Kernel 781ee925acaecb234447a2cf9dbe676c7a460f1f](https://github.com/Drzet/linux/commit/781ee925acaecb234447a2cf9dbe676c7a460f1f), release **7.3.0-rc6-g781ee925acae**. [Boot handoff](https://github.com/Drzet/razr2022_nuc/blob/5e66ba2b9328833f9e295ccda806532ad13081eb/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) plus coordinator acceptance in issuing STATUS closes full build and retained replay gates. Accepted [build artifact16839196024](https://github.com/Drzet/razr2022_nuc/actions/runs/49448326876/artifacts/16839196024) run49448326876, tested project096d16c3c713c6c5df603610e8610e292fe3d3ec, 84876038 bytes ZIP SHA256 7cc612fca244a8196e70d719a4c57be4f7da8474e2366dae73a0be7a0f7f5417. Image SHA256 a2e03b23bffddbc91a6c3d9f61653a0561a3f42ddeabff28d2a44fa36a76bad7, config21b39f49d35e781a080e4a0377c6e0901ad861602a030c6ce6e28ad3f41363b6, DTB4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065. Verified metadata and exact retained replay manifest; full binary archive not downloaded anew. ABI header blobda76e43dd7ae4ba3f929ccd76fbada47a1bcb23d identical to reporting candidate. Only discard policy changed in producer, not status/reason/site ABI. No new kernel build or full-system boot.

Separate opt-in GPL-2.0-only `userspace/n1-chosen-discard/init.c`, marker **N1_CHOSEN_DISCARD_PROFILE_V1** and `control41.c`, marker **N1_CHOSEN_DISCARD_CONTROL_41_SECONDS_V1**. Exact literal kernel.release bound by unchanged configure-release generator. Reuse accepted CHOSEN triple observer, R42/N1 parser, sysfs mount/regular-file/no-follow/EOF checks, recognized native or stock board/SoC and exact release. Independently compared observation functions and deadline/restart suffix byte-identical to accepted CHOSEN profile. Only final validated mapping and corresponding mapped-slot root-coherence check change. Worker validates status/reason with n1_records and original coherent(identity,legacy) before interpreting the site, canonical matching S/V and decimal F with LF, bounded max11 plus extra byte, only CHOSEN6/1/R0/F1..14; non-CHOSEN requires F0. BOUNDS/MALFORMED group only accepted validity variants, UNSUPPORTED requires R1..12, otherwise R0. Unknown/absent/malformed/late record or unavailable CHOSEN site maps observation failure slot0; release/uname mismatch on known root maps15. Valid selector/root contradiction holds (SYS_UNSAFE), unknown identity or identity timeout holds; mapped slot1 exclusively SELECTED on native root, other positive slots require stock fallback. The control uses the identical triple gate and fixed transport slot1 irrespective of valid result, holds on invalid/late/unknown/mismatch. No runtime profile switch or arbitrary delay. Preserve shared absolute 10s cutoff and absolute PID1 monotonic delay, ordinary RB_AUTOBOOT, one returned-call retry after 15s and elapsed check, then terminal hold. No alternate reset or new I/O authority.

## Frozen grouped slot table

D=15+26*slot seconds. **Previous reporting release** overhead22.515s (63.515s short control) is illustrative only; new discard release not physically calibrated. Normal centre D+O, ±5s inclusive, nominal retry centre D+O+15s ±5s inclusive.

| Slot | Meaning | Delay s | Illustrative normal centre s | Normal window s | Nominal retry centre s |
|---:|---|---:|---:|---:|---:|
| 0 | Observation failure | 15 | 37.515 | 32.515–42.515 | 52.515 |
| 1 | SELECTED | 41 | 63.515 | 58.515–68.515 | 78.515 |
| 2 | BOUNDS | 67 | 89.515 | 84.515–94.515 | 104.515 |
| 3 | MALFORMED | 93 | 115.515 | 110.515–120.515 | 130.515 |
| 4 | IDENTITY | 119 | 141.515 | 136.515–146.515 | 156.515 |
| 5 | MEMORY | 145 | 167.515 | 162.515–172.515 | 182.515 |
| 6 | CHOSEN site 1 | 171 | 193.515 | 188.515–198.515 | 208.515 |
| 7 | CHOSEN site 2 | 197 | 219.515 | 214.515–224.515 | 234.515 |
| 8 | Other valid CHOSEN site | 223 | 245.515 | 240.515–250.515 | 260.515 |
| 9 | PLACEMENT | 249 | 271.515 | 266.515–276.515 | 286.515 |
| 10 | RESERVATION | 275 | 297.515 | 292.515–302.515 | 312.515 |
| 11 | UNSUPPORTED | 301 | 323.515 | 318.515–328.515 | 338.515 |
| 12 | DYNAMIC | 327 | 349.515 | 344.515–354.515 | 364.515 |
| 13 | SPACE | 353 | 375.515 | 370.515–380.515 | 390.515 |
| 14 | TEMPLATE | 379 | 401.515 | 396.515–406.515 | 416.515 |
| 15 | Release/uname failure | 405 | 427.515 | 422.515–432.515 | 442.515 |

Site1 covers structure/child metadata, site2 root key/metadata; group8 includes sites3..14. No raw property values or later gate claims. Decoder tests/userspace/discard-profile-run.py requires explicitly accepted new-release overhead (integer ms 0..25000), exact release and profile, matched image/path, clean single return and no manual/reset/retry flag. Reject every nominal retry-window hit, unmatched/nonunique normal windows, and wrong/unknown identity/path; no nearest slot. Minimum centre separation11s, O+5s<=30s preserves latest nominal retry upper<=450s. Actual syscall latency, watchdog or path uncertainty can defeat nominal classification. Preserve 60/450/480s transfer/observation/recovery limits subject to matching reviewed conditions. The new short control checks transfer of prior calibration, not independent long-delay or selected/native latency proof; prior 41/379s and reporting-site observations cannot be retrospectively decoded under new mapping. Any future unique timing result is [INFERRED], not direct status/site read. New release calibration and any later packaging/trial require coordinator review under then-current queue and owner boundaries.

## Pinned producer replay

[Artifact16838865449](https://github.com/Drzet/razr2022_nuc/actions/runs/49448371346/artifacts/16838865449), tested project8087a0496f8d345b628b11aa920afea07b4c9164, job152215335234 SUCCESS. Independently downloaded 132864-byte ZIP SHA256 dfb86d368107a1e89d43163632126705094bc3a9cc8d542523817b2333fedf3b; 76 unique members, CRC all pass; exact release, source identity and manifest, qemu/results.json SHA256 1133e234b9521985853752ab02b8b2eb387babe46474bd365210a1e904a3f76d. Independently checked all eleven serial SHA256 values and PI witnesses, nine fallback same-boot status/reason/site printk and Boot PID1 reads, two selected early-only return/seed retirement cases. New CI audits the same pins and replays exact tuples through real disposable record files with recognized handset root fixtures. QEMU virt is not accepted as handset identity. No selected native initialization or unwrapped new PID1 boot inferred.

| Case | S/V/R/F | Group slot | D s |
|---|---|---:|---:|
| identity | 4/1/0/0 | 4 | 119 |
| bad-ddr | 9/1/3/0 | 11 | 301 |
| active-offline | 9/1/4/0 | 11 | 301 |
| bad-chosen | 6/1/0/3 | 8 | 223 |
| bad-key | 6/1/0/2 | 7 | 197 |
| bad-console | 6/1/0/7 | 8 | 223 |
| bad-type | 5/1/0/0 | 5 | 145 |
| bad-child | 6/1/0/1 | 6 | 171 |
| bad-root-meta | 6/1/0/2 | 7 | 197 |
| selected | 1/1/0/0 | 1 | 41 |
| selected-meta | 1/1/0/0 | 1 | 41 |

Last two rows prior early PI only. Short control maps all coherent tuples to fixed41s.

## Verification, exact identities and reproduction

[CI49454360277](https://github.com/Drzet/razr2022_nuc/actions/runs/49454360277), job152235499859, first run SUCCESS, only scoped workflow. Diagnostic147/147, control145/145 named cases in each of normal host, ASan/UBSan and statically linked wrapped ARM64 qemu-aarch64 user mode (876 passes across modes); unique labels, byte-identical per-entry logs. Both exhaustive20160 S0..13/V0..2/R0..14/F0..15/root combinations, all14 sites, all11 retained replay tuples, direct file reads for every grouped status and accepted validity/reason variant, malformed/missing/oversized/inconsistent triples and identities, old release and uname errors, real blocked third-record worker witness, exact deadline/cutoff and retry/hold, diagnostic transport contradiction guards. 450001 decoder integer-ms values and mismatch/retry gates verified. Exact production source included in disposable fixture with main renamed; actual disposable records with mock sysfs metadata, wrapped worker/time/restart; not actual new PID1 on retained kernel. No stand-alone execution. No actual live FDT or selection outcome established.

Ubuntu24.04 runner20261129.29.1, GCC cross13.3.0-6ubuntu2~24.04.2cross1, meta4:13.2.0-7ubuntu1, libgcc-13-dev-arm64-cross same revision, binutils2.42-4ubuntu2.12, libc6-arm64-cross and libc6-dev-arm64-cross2.39-0ubuntu8cross1, linux-libc-dev-arm64-cross6.8.0-25.25cross1, qemu-user1:8.2.2+ds-0ubuntu1.20. Compiler specs SHA256 6d49bdb2e2c3640a12374c76b8ea244d4ceb61b73cca84abd102cb9b7cc36ba8. Compile `-std=c11 -Os -Wall -Wextra -Werror -fno-ident -fno-pie -ffunction-sections -fdata-sections -fstack-protector-strong`, include generated expected-release.h directory (header SHA256 8344ed33555a06c0d8ed15912f842482a62faa077a1dc0e4f813a4b354329f2d); link `-static -no-pie -Wl,--gc-sections,--build-id=none`. Two independent builds per entry, equal within entry and distinct between entries; AArch64 ELF64 little-endian ET_EXEC entry0x400800, RX/RW loads no W+X, NX GNU_STACK, no INTERP/DYNAMIC/NEEDED. Strict 33 application-object imports identical to accepted diagnostic, 36 allowed, 17 required plus both guards, zero unexpected/missing. Guard relocations and negative symbols pass, exact new release/all three record names and unique exclusive entry marker, old releases/emulator/legacy markers absent. CI-produced digests, binaries deleted and not independently rehashed.

| Entry | Bytes | SHA256 |
|---|---:|---|
| Diagnostic | 701888 | 0395aff3f0c6d5073f4e14b4260a4c52c45e4d525bf0a64765e8c829de3c9388 |
| 41-second control | 701816 | 9b3821e258be05a03ea709521310cff39c2b36c55a25a93d2ac4a1a63e813657 |

[Text artifact16839213358](https://github.com/Drzet/razr2022_nuc/actions/runs/49454360277/artifacts/16839213358) independently downloaded22343 bytes ZIP SHA25637371e876b990049b602eac56c8560b085401d2a256e58ec7ebc6fe0879685b2; 31 unique text/log/JSON members CRC pass; source revision, both result/manifest equalities, per-mode log equality/counts, ELF/import reports and package pins inspected. All seven new source hashes independently recomputed and matched CI. Key hashes:
- discard-manifest.json bc4fec5a49bf606b3f2ac8b11a59ba167bdf7e76833eae62ca801734fe6b9625
- slot-table.json da670853fa444c4404cf21f9356795849cbc99974af3e9ea4a80322a295565f0
- producer-audit.json dae2a3deaee67ff750bd084ffae8ac5d8d8b09007984b2a37339c8e6a2c269b5
- new-source-sha256.txt d82f189870430d3592ddb3551f539bf9a6d15f08790dd725c706465e1431dc25
- diagnostic logs d323e8c5eba00e737ae1cf4c322022509179262f3402a6961266e4cda332196d
- control logs f95f8a44675f9ecbf5e7ec78b08e54ebcff181aa9aa8085cbf0c75c3155de32d
- both imports 478fbf61a396159a1a50c30af3b029d886d43f1ac29e1a18db95fd61cf9d6d72
- diagnostic ELF da8329cd43b11843c94c2eaa4b16da85bb10ce3dd9d952ea6fb845ce07567057
- control ELF a8a2fbb31657f111cd3baa1f44e31e2768029be9dd998377360a43f7e44e48d3
- toolchain-packages.txt fe8ee04bd0b3a605235bc9434aa9c0b07c103ba992983ca57400f957a034c713

Exact new source SHA256:
- userspace/n1-chosen-discard/profile.h aca433077050436655a1a87422a2f9a494361ebc7c3396c8073906e1f4ec426e
- userspace/n1-chosen-discard/init.c 3e87919522b1785efd0d70c5409698f3f6cc3ffd651d3f134cf7b764bd0cb580
- userspace/n1-chosen-discard/control41.c adb3183a1f3f761f4a07ba0c9d92db33be8dff63008302c46bbb89ca95d4c71d
- userspace/n1-chosen-discard/kernel.release 9197f92c5f9d8cffbbe6fdcd2ee043c163160f2e1edf17bd1be0ddccbbd0eb65
- tests/userspace/discard-profile-test.c 5266a3eb101c9c8de4ff0749eae9a602a57b826adfd85ffab2ae3c7d5ab2f00f
- tests/userspace/discard-profile-run.py 1adf8576e5ffb2e0763eccc06e096415f882bfc33022535fa04d717cc7020bdd
- .github/workflows/userspace-discard-profile.yml a841a16ae358ee5a37af1141c43d8f02200ed86f2bc02a30204fb93302ed7c85

[Scoped workflow](https://github.com/Drzet/razr2022_nuc/blob/25719f5ed5a4299f24e22ede512649ed2cb8aa76/.github/workflows/userspace-discard-profile.yml) checks 15 accepted source pins, prior binding/status/CHOSEN verifier pins, exact old/new release files and build/replay artifact metadata. Reproduce exact tested checkout: `python3 tests/userspace/discard-profile-run.py audit --archive <retained-replay-zip> --evidence <text-dir>`; fixture --control 0 or 1 --evidence <text-dir> normal and --sanitizer; fixture --control 0 or 1 --cc aarch64-linux-gnu-gcc --static --runner qemu-aarch64 --evidence <text-dir>; inspect --cc aarch64-linux-gnu-gcc --evidence <text-dir>. Separate authorized native Debian ARM64 check uses --cc gcc --static without runner for fixture, --cc gcc --readelf readelf --nm nm for inspect. Match accepted local GCC14.2.0-19/binutils2.44-3/libc2.41-12+rpt1+deb13u4/libgcc14.2.0-19/headers1:6.18.50-1+rpt1/specs590b57fd3355d2e718617aeb11b1b9b7702fb507d23b8d2843ad214ab13c5220; verify actual local packages, distinct local repeat digests and full text gates. No local qualification performed here. Do not substitute CI binary digest for private local identity. No executable/object/image publication.

**STOP.** Offline source, host, sanitizer, ARM64 wrapped and repeated static inspection complete. Await coordinator acceptance. Private qualification, immutable packaging binding and new-release calibration applicability remain open; no new handset test queued.
