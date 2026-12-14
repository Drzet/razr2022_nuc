# Userspace · Loader-fixup status-discrimination profile · offline PASS

Issuing main `8e7e3abbdb6118acdb23d96e46ceaf03c0baba90`; isolated branch `razr/userspace-status-profile` from `f5803dcd1f757af45fa8ebcf7c232cd3c729e23a`; tested `5be20e0474854f7adae3b966ca8c0f335f1932a3`. Main advanced to `2922df1ce514ec720e9fc1e73f334d596f6e5e22` during work: read current queue/STATUS and compared heads; sole changed file NEXT_TASKS adds coordinator-only standing authorization, unchanged agent offline scope and inputs. Both accepted Userspace branches unchanged. [Prior reason-profile/control handoff](https://github.com/Drzet/razr2022_nuc/blob/f5803dcd1f757af45fa8ebcf7c232cd3c729e23a/docs/handoffs/2026-10-11-userspace-debian.md), [producer handoff](https://github.com/Drzet/razr2022_nuc/blob/4270961e963f82f2c89f2d2526900b7181cc316d/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md), [stable ABI](https://github.com/Drzet/linux/blob/f7de4e49f6918286f511c3d980f74737b8cc349c/arch/arm64/kernel/pi/oneli-fdt-status.h).

## Contract

Same kernel f7de4e49f6918286f511c3d980f74737b8cc349c; existing immutable release file userspace/n1-loader-fixup/kernel.release = 7.3.0-rc6-gf7de4e49f691. Build artifact 16805312634 archive SHA256 105c76155d0220c5beb76bf00110dec07ca91a205fcdebf29312a8930f35d2f5; Image 37030400 bytes SHA256 537d2c50839626882062e1511918f000a3ecda49709ab0b7ccbb701794a1e14a; unchanged config 21b39f49d35e781a080e4a0377c6e0901ad861602a030c6ce6e28ad3f41363b6 and DTB 4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065. No new kernel download/build/boot.

Separate opt-in GPL-2.0-only userspace/n1-status-profile/init.c; retained unique marker N1_LOADER_STATUS_PROFILE_V1, no runtime switch. Reuses exact R42/N1/handset helpers through core.h. First n1_records validates the coherent dual record and must produce positive legacy slot1..14; then parse_status returns original R42 enum as status slot. All admitted non-9 S/V combinations distinct; status9/V1/R1..12 aggregates slot11, R0/13 or invalid reason slot0. Non-9 requires R0. BOUNDS/MALFORMED V0 remain admitted separately from V1. Missing, malformed, unknown, inconsistent, unsupported pairs and observation timeout give slot0 (no status claim). Known-root release/uname failure at either worker slot15, no record read on release failure. Unknown root/identity, identity timeout, selection/root contradiction, invalid initial clock and failed deadline checks hold without restart. Bounded read-only sysfs, mount IDs, RAM root, handset identity and two workers sharing 10s cutoff retained. Independently compared observation body identical except name/mapping, main identical except entry name, unused-helper references and worker. Ordinary RB_AUTOBOOT at absolute D, single returned-syscall retry after 15s with elapsed check, then hold. No changes to diagnostic/control source, previous releases, images, kernel, fallback policy or ABI.

## Exact status slot table

D=15+26*slot seconds, frozen 0..15. Prior accepted loader-fixup calibration 63.662/63.752s at 41s; 401.623/401.739s at 379s; overhead 22.623–22.752s, midpoint 22.688s, poll gap <=0.057s. Normal and nominal retry centers conditional on that calibrated path, not a new profile calibration.

| Slot | S/V/R and meaning | D (s) | Normal center (s) | Inclusive normal window (s) | Nominal retry center (s) |
|---:|---|---:|---:|---:|---:|
| 0 | Observation failure (no status) | 15 | 37.688 | 32.688–42.688 | 52.688 |
| 1 | 1/1/0 SELECTED | 41 | 63.688 | 58.688–68.688 | 78.688 |
| 2 | 2/0/0 BOUNDS invalid | 67 | 89.688 | 84.688–94.688 | 104.688 |
| 3 | 3/0/0 MALFORMED invalid | 93 | 115.688 | 110.688–120.688 | 130.688 |
| 4 | 2/1/0 BOUNDS valid | 119 | 141.688 | 136.688–146.688 | 156.688 |
| 5 | 3/1/0 MALFORMED valid | 145 | 167.688 | 162.688–172.688 | 182.688 |
| 6 | 4/1/0 IDENTITY | 171 | 193.688 | 188.688–198.688 | 208.688 |
| 7 | 5/1/0 MEMORY | 197 | 219.688 | 214.688–224.688 | 234.688 |
| 8 | 6/1/0 CHOSEN | 223 | 245.688 | 240.688–250.688 | 260.688 |
| 9 | 7/1/0 PLACEMENT | 249 | 271.688 | 266.688–276.688 | 286.688 |
| 10 | 8/1/0 RESERVATION | 275 | 297.688 | 292.688–302.688 | 312.688 |
| 11 | 9/1/R UNSUPPORTED, R=1..12 | 301 | 323.688 | 318.688–328.688 | 338.688 |
| 12 | 10/1/0 DYNAMIC | 327 | 349.688 | 344.688–354.688 | 364.688 |
| 13 | 11/1/0 SPACE | 353 | 375.688 | 370.688–380.688 | 390.688 |
| 14 | 12/1/0 TEMPLATE | 379 | 401.688 | 396.688–406.688 | 416.688 |
| 15 | Release/uname failure (no status) | 405 | 427.688 | 422.688–432.688 | 442.688 |

Retry window = nominal retry center ±5s inclusive. Require unique normal match, reject ANY retry-window match, wrong/unknown image/profile/release/path, extra USB events, reset, manual intervention, no departure or failed Android A verification. Decoder tests/userspace/status-profile-decode.py requires explicit matched profile/release/image/path, clean/single return and no manual/reset/retry flag. No nearest-slot interpretation. Min normal/retry center separation 11s; latest retry upper 447.688s. Actual syscall latency/watchdog and path uncertainty can defeat nominal separation; timing evidence is not direct observation. Slots0/15 are failures, not status. Legacy reason profile retains slot1 selected, 2..13 status9 reason1..12, 14 non-9 rejection group, 0/15 failures; its images and controls unchanged. Earlier 401.938s physical return matches legacy slot14 alone (0.250s above center); [INFERRED] group only, not TEMPLATE, MEMORY or CHOSEN individually. Never decode that observation using new table.

## Verification

[CI 49404858448](https://github.com/Drzet/razr2022_nuc/actions/runs/49404858448), job 152064174540, SUCCESS first run. Only scoped new workflow. 141/141 host, 141/141 ASan/UBSan, 141/141 statically linked ARM64 qemu-aarch64 wrapped user-mode execution; identical logs, 141 unique names each. 82 legacy cases (legacy reads and grid/restart tests on new entry) plus 59 new cases, including 630 canonical/out-of-range S/V/R combinations, all admitted statuses, all 12 known unsupported reasons, invalid/missing/malformed pairs, release mismatch, incoherent roots and identity/mount failures. Exact production source included with main renamed, disposable files and accepted sysfs/clock/worker/restart wrappers. All 450001 integer-ms decoder inputs 0..450000 checked against independent interval oracle, including exact centers, boundaries, retry and matching flags. No unwrapped standalone execution, no new PID1 guest boot.

Reused retained Boot replay artifact 16804684513 SHA256 2199b76704c92bd1a645efaa6979650bd5d4808ab821b6aeac8ddb24b2e85c32; accepted audit validates 55 members/CRC, exact release/Image, serial hashes and PI witnesses. Five previous ARM64 Boot PID1 fallback cases, one selected early PI only. New mapping verified with synthetic wrapped identity and records; no new physical result.

| S/V/R | Legacy slot | New slot | Delay | Retained producer scope |
|---|---:|---:|---:|---|
| 4/1/0 | 14 | 6 | 171s | fallback Boot PID1 |
| 9/1/3 | 4 | 11 | 301s | fallback Boot PID1 |
| 9/1/4 | 5 | 11 | 301s | fallback Boot PID1 |
| 6/1/0 | 14 | 8 | 223s | fallback Boot PID1 |
| 5/1/0 | 14 | 7 | 197s | fallback Boot PID1 |
| 1/1/0 | 1 | 1 | 41s | early PI only |

## Compiler and evidence identity

Ubuntu 24.04 runner image 20261129.29.1. Cross gcc-aarch64-linux-gnu 4:13.2.0-7ubuntu1; gcc-13-aarch64-linux-gnu/libgcc-13-dev-arm64-cross 13.3.0-6ubuntu2~24.04.2cross1; binutils-aarch64-linux-gnu 2.42-4ubuntu2.12; libc6-arm64-cross/libc6-dev-arm64-cross 2.39-0ubuntu8cross1; linux-libc-dev-arm64-cross 6.8.0-25.25cross1; qemu-user 1:8.2.2+ds-0ubuntu1.20. GCC specs SHA256 6d49bdb2e2c3640a12374c76b8ea244d4ceb61b73cca84abd102cb9b7cc36ba8. Compile -std=c11 -Os -Wall -Wextra -Werror -fno-ident -fno-pie -ffunction-sections -fdata-sections -fstack-protector-strong; generated expected-release.h SHA256 280bcff18b944a28df3be2ed3c5697a66bd14c40c1b9a81cffe1002236969fec; link -static -no-pie -Wl,--gc-sections,--build-id=none. Two clean temporary static builds match **701688 bytes SHA256 a1326ca2ab5f4b0c1a58d5ed4a68a4d9ccf52297335f50b65b0f2ef05da848d5**. Distinct from all prior CI entries. Little endian AArch64 ELF64 ET_EXEC, entry 0x400800 RX/RW loads no W+X, NX GNU_STACK, no interpreter/dynamic/NEEDED, main present, excluded unused_round42_main/handset_main/n1_host_slot/n1_observe absent. 33 imports identical to accepted diagnostic, 36 allowed, all 17 required + both stack guard symbols, zero unexpected/missing; guard relocations, exact release and record strings present, old release/QEMU/calibration markers absent, unique profile marker. CI digest only, binary deleted, not independently rehashed.

[Text artifact 16814348695](https://github.com/Drzet/razr2022_nuc/actions/runs/49404858448/artifacts/16814348695) independently downloaded 16593 bytes, ZIP SHA256 1c1d04b19161e64f477f2ff5dd0462444b5ce4742ef1dc1fae8b2c72c7174497. 23 unique text/log/JSON members CRC pass, independently checked complete imports/ELF, toolchain pins, six replay rows, manifest, 141 unique PASS and identical logs. Text hashes:
- status-manifest.json 5cce4ca3d8a53b12aaca1f22cf0ddd8d1357fc9c58dffd7603b3924ef1485ed4
- status-slot-table.json 4e090e874d8f28164d6dbb6b51b2c3ba086dd400c79490374e2f4ac80166786c
- status-producer-audit.json 3a3a49cf34cccc8314f559024ecff48fb9f39c371d264cbe02c7917afea41624
- host/sanitizer/arm64-fixture.log 8b2ec399ed029940d370fa6afdec72a4104888884059538280919c35b15dfe91
- control0-elf.txt 306d518864b26e211e328c23c8d76c08c6b959836f909fa5aee1457c534b8cf9
- control0-imports.txt 478fbf61a396159a1a50c30af3b029d886d43f1ac29e1a18db95fd61cf9d6d72

Five new source SHA256 independently recomputed and matched CI:
- userspace/n1-status-profile/init.c fb4022d307ec11da715bcdec75ea59517c094fa656975467ae3e884da53d3861
- tests/userspace/status-profile-decode.py 6eb840e21b30ca262a78d93de77c8ecd1fe6aaea9aeaf9aeb28499838b1f7833
- tests/userspace/status-profile-run.py 2dccf8e7381bc358f146ab4c346e78c5f1f8f41c6fb06a1c1cf9279990daefe5
- tests/userspace/status-profile-test.c 998195f20a0c0553d527851bacce974f4e88a51201a0344d75b2023a8bbd8bef
- .github/workflows/userspace-status-profile.yml 0db5c70883c1431ba47736cb51265d76f94fdbef757ca3f64dcbd9511ad8fbc7

15 accepted source pins plus prior verifier and literal release checked in CI. Reproduce from exact tested revision using [workflow](https://github.com/Drzet/razr2022_nuc/blob/5be20e0474854f7adae3b966ca8c0f335f1932a3/.github/workflows/userspace-status-profile.yml): python3 tests/userspace/status-profile-run.py audit --archive <retained-replay-zip> --evidence <text-dir>; fixture --evidence <text-dir> normal and --sanitizer; fixture --cc aarch64-linux-gnu-gcc --static --runner qemu-aarch64 --evidence <text-dir>; inspect --cc aarch64-linux-gnu-gcc --evidence <text-dir>. For separately authorized native Debian ARM64 qualification, use --cc gcc --static without runner for fixture, --cc gcc --readelf readelf --nm nm for inspect. Match prior local hardened GCC 14.2.0-19/binutils 2.44-3/libc 2.41-12+rpt1+deb13u4/libgcc 14.2.0-19/headers 1:6.18.50-1+rpt1/specs 590b57fd3355d2e718617aeb11b1b9b7702fb507d23b8d2843ad214ab13c5220; not newly observed here. Record local distinct repeat digest and profile marker; do not reuse CI digest as local.

## Disposition

Offline acceptance ready. Private compiler qualification, separate immutable profile-specific packaging binding and saved-image independent verification remain open. Preserve original N1 and all three loader-fixup private images. No private files accessed. Reassess prior calibration applicability to exact new profile and path; no new calibration or direct status observation. Pre-init/archive/loader/SCM/MMC/EFI/resume gates and recovery checks retained. Existing 60s transfer, 450s observation, 480s escalation only for reviewed matching conditions. Any future trial coordinator-only under current queue and exact owner authorization; stop on ambiguity/risk/live-check failure, no flash/slot change/automatic boot retry or B use. No handset, private input transfer, packaging, executable publication, kernel work, splash, merge or promotion. STOP.
