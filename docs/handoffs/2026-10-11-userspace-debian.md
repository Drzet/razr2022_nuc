# Userspace · CHOSEN site profile and short control · offline PASS

Issuing main f460e61039ac62f9624035fd68b8ad731f10f459. Isolated branch razr/userspace-chosen-site from accepted status-profile handoff d540ac5bfc1b37588f41db82f2033cca0760a251; [tested source f9015aac954ee1fbc63bbcffc342f5250960561a](https://github.com/Drzet/razr2022_nuc/commit/f9015aac954ee1fbc63bbcffc342f5250960561a). Read AGENTS, NEXT_TASKS, STATUS, WORKFLOW, [prior status profile](https://github.com/Drzet/razr2022_nuc/blob/d540ac5bfc1b37588f41db82f2033cca0760a251/docs/handoffs/2026-10-11-userspace-debian.md), [CHOSEN design](https://github.com/Drzet/razr2022_nuc/blob/1f58e5de7d739f540964264232e5c52b0819fd33/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md), and [reporting producer handoff](https://github.com/Drzet/razr2022_nuc/blob/966def2ce4ccdd40c723ca585b615ccdb7d5cd0d/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Main advanced to 7223b0d81c78a801f2f5eb685e1a42af5b08bc3e; rechecked NEXT_TASKS/WORKFLOW. Explicit owner hold supersedes previous standing handset permission: no access, including read-only probes, USB communications/enumeration or logs. Offline scope and inputs unchanged. Only owner may lift hold. No handset or private input accessed.

## Immutable producer and source contract

Kernel [931a386b0fe03a7cf4120053cd7203ba1095709d](https://github.com/Drzet/linux/commit/931a386b0fe03a7cf4120053cd7203ba1095709d); exact release 7.3.0-rc6-g931a386b0fe0. Retained [build 16819558627](https://github.com/Drzet/razr2022_nuc/actions/runs/49413079472/artifacts/16819558627), project c9d6bb9096fc29484169dc2d57b8882b03ebb4d2, 84858867-byte archive SHA256 4a143be15a20531bb9b97e6952573ac09ebbd16fbfe6f9b2ba8c2fcdcbaff4a5, Image SHA256 c8da9ff220c97377133c84eac29f360550d6596c48b087c9f50e7af119650112, config SHA256 21b39f49d35e781a080e4a0377c6e0901ad861602a030c6ce6e28ad3f41363b6 and DTB SHA256 4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065. Verified build artifact metadata and successful retained replay; no kernel archive download or rebuild. [ABI header](https://github.com/Drzet/linux/blob/931a386b0fe03a7cf4120053cd7203ba1095709d/arch/arm64/kernel/pi/oneli-fdt-status.h) blob da76e43dd7ae4ba3f929ccd76fbada47a1bcb23d SHA256 ed790fce6fbb1771b4f6b8f998c1bc0bcb58a4cc8fb08ed92fb55c6c1c73b21a. Independently reviewed setup.c writer: separate RO /sys/firmware/oneli_fdt_site, canonical v1 S V F newline; site normalizer only S6/V1/F1..14, otherwise zero. S6/V1/F0 is unavailable, not a predicate. Legacy status/reason remain unchanged. Prior status-profile handset return 245.528s matched legacy slot8 CHOSEN 6/1 [INFERRED]; no direct record or predicate read. No live site now established.

Separate immutable GPL-2.0-only entry userspace/n1-chosen-site/init.c, marker N1_CHOSEN_SITE_PROFILE_V1; separately compiled control41.c marker N1_CHOSEN_CONTROL_41_SECONDS_V1; exact literal kernel.release checked by verifier before generating expected-release.h. Shared profile.h includes unchanged accepted R42/N1/handset helpers via calibration core.h. No runtime profile/delay switch or new I/O interface. Shared bounded worker reads the three records once under existing common 10s absolute cutoff, read-only sysfs/mount ID/regular file/no-follow and EOF checks; site max11 plus extra byte, same canonical S/V prefix, exactly one space and decimal site token without leading zero and LF terminator. First n1_records validates status/reason, then legacy coherent(identity,legacy) validates actual root versus selector result before interpreting site; distinct worker functions carry native/stock identity, SYS_UNSAFE private transport sentinel for contradiction. Site1 is not SELECTED. Positive 1..14 only exact CHOSEN6/1/R0/F1..14 with known stock fallback identity; coherent non-CHOSEN with site0, invalid/missing/unavailable/late triple gives slot0; known-root release/uname failure slot15, no record reads on failed release. Valid pair/root contradiction holds, unknown root/identity timeout/clock/sleep failures preserve hold. No positive site from failed pair. The short control accepts only complete coherent valid triples, including selected/non-CHOSEN site0 and CHOSEN valid site, then returns fixed transport slot1 (41s); invalid/late/unknown/release mismatch holds. No diagnostic site interpretation for control. Both retain absolute monotonic deadline, ordinary RB_AUTOBOOT, one returned-syscall retry after 15s and elapsed check, terminal hold, no alternate restart/storage/service. Existing reason/status profiles, fixed controls, verified images, producer policy and ABI untouched.

## Profile-specific table and decode rules

Frozen D=15+26*slot seconds. Positive site ID equals slot. Labels exactly follow Boot's 14-group ABI; first group only, no raw metadata, no subsequent gate claim. Prior loader-fixup overhead midpoint 22.688s is illustrative only for the new reporting kernel; this release is not calibrated. Normal centre D+O, inclusive ±5s; nominal retry centre D+O+15s, inclusive ±5s. Table uses prior midpoint for illustration.

| Slot | Meaning | Delay (s) | Illustrative normal centre (s) | Normal window (s) | Nominal retry centre (s) |
|---:|---|---:|---:|---:|---:|
| 0 | Observation failure/non-CHOSEN | 15 | 37.688 | 32.688–42.688 | 52.688 |
| 1 | CHOSEN structure | 41 | 63.688 | 58.688–68.688 | 78.688 |
| 2 | Property whitelist | 67 | 89.688 | 84.688–94.688 | 104.688 |
| 3 | mmi,bootconfig | 93 | 115.688 | 110.688–120.688 | 130.688 |
| 4 | Bootargs string shape | 119 | 141.688 | 136.688–146.688 | 156.688 |
| 5 | Bootargs token syntax | 145 | 167.688 | 162.688–172.688 | 182.688 |
| 6 | Forbidden bootargs prefix | 171 | 193.688 | 188.688–198.688 | 208.688 |
| 7 | linux,stdout-path present | 197 | 219.688 | 214.688–224.688 | 234.688 |
| 8 | Stock console | 223 | 245.688 | 240.688–250.688 | 260.688 |
| 9 | Template console | 249 | 271.688 | 266.688–276.688 | 286.688 |
| 10 | KASLR width | 275 | 297.688 | 292.688–302.688 | 312.688 |
| 11 | RNG length | 301 | 323.688 | 318.688–328.688 | 338.688 |
| 12 | Initrd endpoint shape | 327 | 349.688 | 344.688–354.688 | 364.688 |
| 13 | Initrd range/order | 353 | 375.688 | 370.688–380.688 | 390.688 |
| 14 | Kernel/initrd placement window | 379 | 401.688 | 396.688–406.688 | 416.688 |
| 15 | Release/uname failure | 405 | 427.688 | 422.688–432.688 | 442.688 |

Decoder in tests/userspace/chosen-profile-run.py requires explicit accepted new-release calibration, exact profile/release, matched image/path, clean single return and no manual/reset/retry flag, integer elapsed and approved overhead 0..25000 ms (O+5s<=30s); rejects any retry-window match and nonunique normal hit, no nearest slot. Control/legacy profile not accepted. Minimum normal/retry centre spacing11s; at illustrative midpoint latest retry upper447.688s; actual returned-call latency/watchdog/path uncertainty can defeat nominal classification. Prior 60s transfer,450s observation,480s escalation only subject to reviewed matching conditions and actual approved calibration; no device permission. One short control is a transfer check for minor reporting release, not independently sufficient to establish long-delay linearity, same native/fallback latency or exclude shared retry offset. Coordinator must review applicability of prior calibration and new control evidence before any future interpretation. No retrospective mapping of earlier status-profile result to site IDs.

## Producer replay audit

[Retained replay 16821207662](https://github.com/Drzet/razr2022_nuc/actions/runs/49413183444/artifacts/16821207662), project ecda8a4e33eeab2a9e87078a7d8d9366e3b580c7, job152093713289. Independently downloaded 99026-byte ZIP SHA256 35a0ebb6d462f4b1ed7f311e2bb577b5c30a13dd71611a87800e0d470f816d07, 58 unique members CRC pass; exact manifest release/Image/config/DTB/producer pins read. New CI audit checks all eight rows, actual PI witnesses and serial SHA256, unchanged fallback source and seven actual Boot synthetic PID1 record reads plus selected early-only return. New wrapped fixtures replay these exact tuples on recognized handset root fixtures, not accepting virt as handset. No new guest kernel boot. 

| S/V/R/F | Site slot | Delay | Prior scope |
|---|---:|---:|---|
| 4/1/0/0 | 0 | 15s | fallback Boot PID1 |
| 9/1/3/0 | 0 | 15s | fallback Boot PID1 |
| 9/1/4/0 | 0 | 15s | fallback Boot PID1 |
| 6/1/0/3 | 3 | 93s | fallback Boot PID1 |
| 6/1/0/2 | 2 | 67s | fallback Boot PID1 |
| 6/1/0/7 | 7 | 197s | fallback Boot PID1 |
| 5/1/0/0 | 0 | 15s | fallback Boot PID1 |
| 1/1/0/0 | 0 | 15s | selected early PI only |

## Verification and reproduction

[CI 49421356035](https://github.com/Drzet/razr2022_nuc/actions/runs/49421356035), job152122320577, first run SUCCESS. 118/118 named host cases per entry, 118/118 ASan/UBSan per entry, 118/118 ARM64 statically linked wrapped qemu-aarch64 user-mode cases per entry (708 named passes across modes); 118 unique labels and byte-identical logs per entry in all three modes. Matrix and real blocked third-read witness passed for both. All 450001 decoder comparisons passed. No actual unwrapped standalone execution, new system boot or live site observed. Install slow (59.2 MB in 11min29s, 85.9 kB/s), completed within original 25-minute job budget; no retry or duplicate CI.

Ubuntu 24.04 runner 20261129.29.1; exact cross gcc-aarch64-linux-gnu 4:13.2.0-7ubuntu1, gcc-13-aarch64-linux-gnu/libgcc-13-dev-arm64-cross 13.3.0-6ubuntu2~24.04.2cross1, binutils-aarch64-linux-gnu 2.42-4ubuntu2.12, libc6-arm64-cross/libc6-dev-arm64-cross 2.39-0ubuntu8cross1, linux-libc-dev-arm64-cross 6.8.0-25.25cross1, qemu-user 1:8.2.2+ds-0ubuntu1.20. Compiler specs SHA256 6d49bdb2e2c3640a12374c76b8ea244d4ceb61b73cca84abd102cb9b7cc36ba8. Compile -std=c11 -Os -Wall -Wextra -Werror -fno-ident -fno-pie -ffunction-sections -fdata-sections -fstack-protector-strong; generated header SHA256 808d3f7193af8d2d9617d3dcf8540c2261a9044370100f8a544a6aa4a55871ce; link -static -no-pie -Wl,--gc-sections,--build-id=none. Two clean temporary builds each, matching within entry, distinct between entries. Static AArch64 little-endian ELF64 ET_EXEC entry 0x400800; RX/RW loads no W+X, NX stack, no INTERP/DYNAMIC/NEEDED. All 33 application-object imports match prior accepted diagnostic, 36 allowed, all 17 required and both guard symbols, zero unexpected or missing. Guard relocations, excluded legacy symbols, exact new release/all three record names, unique exclusive profile/control marker, absent old release and emulator/old profile markers pass. CI-produced digests only, executable deleted and not independently rehashed.

| Entry | Bytes | SHA256 |
|---|---:|---|
| CHOSEN site profile | 701808 | 08ffd29ce908cb01f5e0ce72568ab7f219911f0e9f1a85df7b1eacc369352f8f |
| 41-second control | 701816 | 2f21c1300051975e5448c420bbf2295c8c215e2648c0a5e66eeb475bd416ea6f |

[Text artifact16825233296](https://github.com/Drzet/razr2022_nuc/actions/runs/49421356035/artifacts/16825233296) independently downloaded 21433 bytes SHA256 80d8eb1de118a60b9e335f9d6f9d2a50d28c507a16ab5bb9f336ff7b3f7ec8c1, 31 unique text/log/JSON members and all CRCs pass; tested SHA, package pins, 118 unique log lines and exact normal/sanitizer/ARM64 equality, both manifest output records, ELF/import reports, and all seven new source hashes match. Exact evidence hashes:
- chosen-manifest.json e9ff697805e5a6614031ff0e291a812f4f473b6f4f38699008c2d402c9a12b61
- slot-table.json 17d6eb8a7bb85e0d14488ac044bdd0d8a65b584fdb0389aa19eb3f85372c16f3
- producer-audit.json 5d552afce3dbd4f4fa1461df2f53031b664b138229c64e3c8d217b6ef24dedf1
- new-source-sha256.txt 2b41058753e079c0dd23eb24e73bb61bcc86579c1e0ffb6f65cb67e7bafe44a1
- diagnostic logs 39935890e6f8f56f32da22f16da7774278b26e373b469e23b1eb63b03decd9a8
- short-control logs 3dc86e729fe598ec0597abf0386d1394b64f875df045cfd9a0aacb61d9d7418b
- both imports 478fbf61a396159a1a50c30af3b029d886d43f1ac29e1a18db95fd61cf9d6d72
- diagnostic ELF 35ae02865a53437cf051b166b728416243f5e0e31f83059e5dc6a76a833a4be9
- control ELF 64fc35aeec49e499b63a30448932a121976ccaa7060308139b37a6f26a2fd5a9

[Scoped workflow](https://github.com/Drzet/razr2022_nuc/blob/f9015aac954ee1fbc63bbcffc342f5250960561a/.github/workflows/userspace-chosen-profile.yml) uses accepted source pins and prior status verifier hash, exact source checkout, pinned Ubuntu cross GCC and libc/binutils, and qemu-user. Fixture mode includes exact new entry with main renamed inside disposable generated TU, actual bounded file reads with mock sysfs metadata, legacy identity and dual-record tests reused, new exhaustive 20160 S0..13/V0..2/R0..14/F0..15/native-or-stock combinations per entry, all 14 sites, all eight retained producer tuples, malformed/oversized/missing/incoherent triples, release and root failure, simulated late cutoff and real blocked third-file worker with witness, ordinary restart/retry/hold. Decoder audit tests all 450001 integer-ms values 0..450000 against independent interval oracle and flag exclusions. Wrapped fixture is not unwrapped standalone PID1 or actual phone. No kernel build, initramfs or packaging. 

Independently computed seven new source SHA256 pins:
- userspace/n1-chosen-site/profile.h b8ae0ca8a4b6b4794867d8ac0175f4a1627ba5f9f1468419345d80592313d393
- userspace/n1-chosen-site/init.c 4c9c84e7a0c9a5b83189f5b76504bf2f7d0b33c758b5bf289c4b37d4e5fd991d
- userspace/n1-chosen-site/control41.c 2eb2b22b9a994a46d0a909d0f515b09d7aa93235f36cfd7ed014f19c96ecac92
- userspace/n1-chosen-site/kernel.release e514d44edbb4c2aecba2e9a809d36ddde58a06ef34ac0d647adc876515f090fc
- tests/userspace/chosen-profile-test.c af7dab9c02cac84ae89cf7cfb57ee0a880eb0eb82f478c78877a3fc66778a344
- tests/userspace/chosen-profile-run.py 9b1ec840cdd67d55f4b6d137b5d428b404ecf5bfe898c1dca7ec444efd0a291d
- .github/workflows/userspace-chosen-profile.yml 77b4d84b3b5e086a804ed3382db618d86a9949bde3618259234a3873260fb8a8

Reproduce from exact tested revision: python3 tests/userspace/chosen-profile-run.py audit --archive <retained-replay-zip> --evidence <text-dir>; fixture --control 0 or 1 --evidence <text-dir> normal and --sanitizer; fixture --control 0 or 1 --cc aarch64-linux-gnu-gcc --static --runner qemu-aarch64 --evidence <text-dir>; inspect --cc aarch64-linux-gnu-gcc --evidence <text-dir>. Separate future authorized native Debian qualification uses --cc gcc --static without runner for fixture, --cc gcc --readelf readelf --nm nm for inspect; match accepted local toolchain and verify actual packages/specs, private distinct digests and exact markers. Do not reuse CI digest as private. All output executable/object files temporary and deleted; evidence text only.

## Disposition

Offline source, host/sanitizer, wrapped ARM64 and static verification complete; ready for coordinator review. Private qualification and packaging binding remain outside this assignment. Preserve all prior images and legacy entries; no private transfer, packaging, executable publication, handset/USB access, kernel work, splash, promotion or merge. Active owner hold; only owner can lift. STOP.
