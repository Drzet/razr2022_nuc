# Boot 7 · Combined indicator owner-local packaging · synthetic PASS / private qualification HOLD

15 December 2026. Sol direct assignment; initially pinned main 089aa557662e6dd5457767bb1c0f512516cbe0d6. AGENTS/NEXT_TASKS read; main advanced only NEXT_TASKS to 9d69b46cfa9b432d8c2c89ca562094a705492f70 and explicitly confirms Boot project-chat packaging, owner local build/assembly/verify and Userspace5 sole qualification responsibility. No conflicting assignment. Isolated branch razr/boot-combined-packaging from prior [LED build correction handoff484cb0a7](https://github.com/Drzet/razr2022_nuc/blob/484cb0a712cb00a9b751d9e9a5dc4da63f360d4c/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). **GO for public-input preparation and synthetic tooling only. Actual compile/pack HOLD until Sol accepts Userspace5's exact enabled source, private identity, release-matched observer and strict qualification. Handset remains HOLD.**

## Delivered immutable wrapper and evidence

Exact tested project [14623c8347a0d25da19437882ceca1ac4ea54ac6](https://github.com/Drzet/razr2022_nuc/commit/14623c8347a0d25da19437882ceca1ac4ea54ac6). [New wrapper](https://github.com/Drzet/razr2022_nuc/blob/14623c8347a0d25da19437882ceca1ac4ea54ac6/scripts/package_oneli_indicator_combined.py) blob1a54ed8c3ac04a51cfc9a47092dc3d8d1e3d75b1; [synthetic suite](https://github.com/Drzet/razr2022_nuc/blob/14623c8347a0d25da19437882ceca1ac4ea54ac6/tests/test_indicator_combined_packaging.py) blobd203abdeef2f4c1c8235e7ddf570e343f4ce4581; [workflow](https://github.com/Drzet/razr2022_nuc/blob/14623c8347a0d25da19437882ceca1ac4ea54ac6/.github/workflows/boot-combined-packaging.yml) blobd0d893b269c9b44f324b09270df361942a4a7b2b. Derived separately from exact immutable descriptor method ce6ee82948b256dcf486fe1ae1fbd812804b070b. Original descriptor wrapper blobb8317b18bfd0502a18eb15f4c430264e7ca02f80 and discard wrapper blob29f11a988b5583f52579077f11d01e4753276bc5 unchanged and tested; historical stock/template pins unchanged. Compare verified only three new files before this documentation handoff.

[CI49602496317](https://github.com/Drzet/razr2022_nuc/actions/runs/49602496317), job152749349671 SUCCESS; independently read logs. Read-only exact public retained producer gate PASS: 83 unique ZIP members/CRC, 11 release member digests and 15 evidence log digests, exact ARM64 header, release, embedded DTB. No actual kernel used for packaging in CI: full positive pack/repeat/separate verify/AOSP/libarchive tests use inert synthetic kernel/ELF/modules/stock fixtures only. **64 new rejection controls PASS**, original20 non-init records unchanged, exact4 additions, determinism and independent readback PASS. Original descriptor76 rejection controls and all seven older suites PASS. [Text-only evidence artifact16909159289](https://github.com/Drzet/razr2022_nuc/actions/runs/49602496317/artifacts/16909159289), API-reported9912 bytes SHA256 173ce1b6710d070077af5b1df2e795fd2bb7fca8000ec584dbca8195ca230f6b (metadata and job logs inspected; artifact ZIP not independently downloaded here). No enabled executable, private input, or actual private image in CI. No kernel rebuild.

## Exact producer and consumer gates

[Kernel026dc9430077222e734a0edc551b72a85c892fc4](https://github.com/Drzet/linux/commit/026dc9430077222e734a0edc551b72a85c892fc4), release7.3.0-rc6-g026dc9430077, [producer16903051178](https://github.com/Drzet/razr2022_nuc/actions/runs/49582395464/artifacts/16903051178), ZIP84888420 bytes SHA256 a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d. Actual Image37095936 bytes SHA256 d49b4e4c956acc8ddea0bfca776eea068588537f88719821c6e6917e91aa3acb; header(0,37814272,10), embedded DTB at26116096, size108746 SHA256 a1aa0efbb7502860d7b52b111cd960923ea6d02045ebef13491c0ee6458d8174; config SHA256 fa8dec989096c3b630b7a16184f379eed128ea9d283b2ade7321dbc8dc6cfd01. These values verified against actual retained archive by new CI, not inferred. All11 release member pins in wrapper. [QEMU16903041280](https://github.com/Drzet/razr2022_nuc/actions/runs/49582395464/artifacts/16903041280), SHA256 a099128071668c4f3e05128b124cc082a6f60a2059a11921f8b2177d612d11fd. Existing [Userspace4 exact release-bound handoff5c593dfa](https://github.com/Drzet/razr2022_nuc/blob/5c593dfaf177064a3f1cf0504336795e213e759b/docs/handoffs/2026-10-11-userspace-debian.md) and tested source f1b7b8b6dabf8f0d4d21e80f15e29f3b7aa66126 independently verified full producer, import closure and QEMU tuples. Only two milestone patterns (one native pulse, two USB-bound pulses); no third pre-restart pulse. 50mA/50ms requested, parent41s/returned-call15s/hold preserved. Real LED, USB, physical cutoff and shutdown still unverified.

Exact module order/bytes/hashes:
- libcomposite.ko 90744 49d7a52c89bda5bb68285a006ae91d160a0adb886a2d58eb5478f557f2085c42
- u_serial.ko 25480 b10f1a2018e9d66ae8f40c930cc8b4a8f037b150fb69a2808128a59bae861d82
- usb_f_acm.ko 16512 2f5b08c4a71b97c03e38655a0c8c017754cc4852144ad468c3c31159d4ae6843

Exact new vermagic 7.3.0-rc6-g026dc9430077 SMP preempt mod_unload aarch64, AArch64 ET_REL, dependencies none/libcomposite/u_serial,libcomposite. Require exactly these three flat regular single-link files. Never reuse old modules. Old fixture-disabled LED init707224/SHA25675d2882a255bb8a9a40aceb305ba354f99d4225cddcc2499c003245b9eb15063 is expressly prohibited, as is previous USB-only init.

Pending enabled binary is deliberately NOT pinned yet; new wrapper demands explicit owner-reviewed binding JSON, independent binding SHA, exact local private contract and strict qualification report, two distinct regular private repeat-build files identical to approved init size/hash. Reject stale/fixture/stock identities, old release/markers, W+X/executable stack, wrong LED/USB/module markers. Exact bound contract SHA256766a715a25d50046c0d7c34fa5f597bfc2e7e8699edfcef3465eb984237473ee must be recovered by normalizing ONLY the five identity macros (DESCRIPTOR_LAB_APPROVED 1->0, DESC_VID, DESC_PID, DESC_PRODUCT, DESC_MARKER). If Userspace5 changes any other contract bytes, or marker format cannot match, STOP for reviewed wrapper update; do not edit pins. Future source/review/observer commits and report digest are owner-attested inputs; wrapper checks their format and consistency, **does not authenticate the pending qualification or interpret an as-yet-unspecified report format**. The owner must verify Sol's acceptance, actual strict source/import/defined-symbol/guard/ELF/fixture checks and repeat output before authorizing the binding. A self-generated digest of arbitrary init is not qualification.

Only original Test5 init size/body replaced, plus new root oneli-descriptor-modules (0700 uid/gid0) and three exact regular modules (0400, nlink1 uid/gid0). No added configfs or indicator sysfs mountpoint (consumer creates those); reserve oneli-descriptor-cfg, oneli-indicator-sys, oneli-descriptor-modules in generic/vendor archive paths and direct vendor aliases. No new writer/opener, script, executable, link, service, loader or persistence. Preserve all unchanged raw records, trailer, legacy LZ4, stock boot header except kernel/ramdisk sizes/signature size, exact kernel/embedded DTB, section padding; old stock vendor/dtbo remain unchanged. The exact stock partner digest and prior reachability review are required; this is not a universal runtime no-writer proof. Independent AOSP unpack, raw newc parser, libarchive member modes/content and manifest equality. Pack reads output back; separate verify reads saved file anew and checks everything. Fresh0700 output dir, private single-link files; detailed manifest local only, CLI sanitized.

## Owner-only exact commands

Bash; do not run any private compile/pack until Userspace5/Sol acceptance. No local Codex needed. Paths below are variables supplied by owner, not guessed. Existing local repo, Python3, git, zstd, readelf, liblz4.so.1, libarchive.so.13, reviewed AOSP unpacker from ntherning/mkbootimg7209a7164f1772db43f92928012c86a00f6202ff (unpack_bootimg.py SHA256a9d260978a63bd06a24b6347e7dee8a28ff96639793caea15dff6aa491316308). For compile: accepted AArch64 GCC/binutils/libc toolchain, specs SHA2566d49bdb2e2c3640a12374c76b8ea244d4ceb61b73cca84abd102cb9b7cc36ba8 unless Userspace5 explicitly requalifies a different toolchain. No runtime execution of the enabled consumer. Do not run the old fixture-disabled --inspect and mistake its digest for enabled qualification.

### A. Prepare public inputs now

Set PROJECT_REPO (existing clone), PACK_TREE and BOUND_TREE (fresh local worktree paths), PRIVATE_BASE (existing owner-only directory), INPUTS (existing exact boot.img/vendor_boot.img/dtbo.img/mainline-diag10.img directory), STOCK_ZIP (original pinned stock archive), AOSP (pinned local unpacker directory), LED_ZIP and QEMU_ZIP (retained ZIPs). Fetch public sources/artifacts only if not already local; do not upload private files.

```bash
set -euo pipefail
umask 077
export LC_ALL=C
: "${PROJECT_REPO:?}" "${PACK_TREE:?}" "${BOUND_TREE:?}" "${PRIVATE_BASE:?}" "${INPUTS:?}" "${STOCK_ZIP:?}" "${AOSP:?}"
git -C "$PROJECT_REPO" fetch origin razr/boot-combined-packaging razr/userspace-indicator-milestones
git -C "$PROJECT_REPO" worktree add --detach "$PACK_TREE" 14623c8347a0d25da19437882ceca1ac4ea54ac6
git -C "$PROJECT_REPO" worktree add --detach "$BOUND_TREE" f1b7b8b6dabf8f0d4d21e80f15e29f3b7aa66126
PRIVATE_RUN="$(mktemp -d "$PRIVATE_BASE/oneli-indicator-combined.XXXXXXXX")"
chmod 700 "$PRIVATE_RUN"
```

If retained ZIPs already exist, set LED_ZIP and QEMU_ZIP to their exact local paths instead of downloading. Otherwise optional public-artifact retrieval (requires GitHub CLI/auth):

```bash
LED_ZIP="$PRIVATE_RUN/producer.zip"
QEMU_ZIP="$PRIVATE_RUN/qemu.zip"
gh api repos/Drzet/razr2022_nuc/actions/artifacts/16903051178/zip > "$LED_ZIP"
gh api repos/Drzet/razr2022_nuc/actions/artifacts/16903041280/zip > "$QEMU_ZIP"
```

```bash
printf '%s  %s\n' a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d "$LED_ZIP" | sha256sum -c -
printf '%s  %s\n' a099128071668c4f3e05128b124cc082a6f60a2059a11921f8b2177d612d11fd "$QEMU_ZIP" | sha256sum -c -
MODULE_DIR="$PRIVATE_RUN/modules"
python3 -B "$BOUND_TREE/tests/userspace/indicator-audit.py" "$LED_ZIP" "$QEMU_ZIP" "$MODULE_DIR" "$PRIVATE_RUN/producer-audit.json"
```

Must print PASS exact83-member producer,11 release/15 log hashes, linked backing, DT, three modules and11 QEMU tuples. This extracts only three public module bytes and checks actual imports. No kernel build. Optional repeat synthetic packing: from PACK_TREE, PYTHONPATH=scripts python3 -B tests/test_indicator_combined_packaging.py "$AOSP".

### B. Await and apply Userspace5 acceptance, owner compile only

Userspace5 must provide exact accepted source commit, qualification handoff commit, observer commit, locally prepared private contract, approved VID/PID/product/marker, exact source checks and strict enabled build verifier. No value is invented here. Set QUALIFIED_TREE to that owner-local private source tree; set QUALIFIED_SOURCE_COMMIT, QUALIFICATION_HANDOFF_COMMIT and OBSERVER_COMMIT to actual approved 40-hex revisions. Do not start with stale/disabled contract. If Userspace5's approved procedure already produces two audited builds, use those distinct file paths as INIT1 and INIT2 and skip the raw compile below. Otherwise the exact prior release-bound compile recipe, conditional on Userspace5 confirming unchanged source entry and toolchain/flags, is:

```bash
: "${QUALIFIED_TREE:?}" "${QUALIFIED_SOURCE_COMMIT:?}" "${QUALIFICATION_HANDOFF_COMMIT:?}" "${OBSERVER_COMMIT:?}"
test "$(git -C "$QUALIFIED_TREE" rev-parse HEAD)" = "$QUALIFIED_SOURCE_COMMIT"
test "$(cat "$QUALIFIED_TREE/userspace/n1-indicator/kernel.release")" = 7.3.0-rc6-g026dc9430077
test "$(aarch64-linux-gnu-gcc -dumpmachine)" = aarch64-linux-gnu
aarch64-linux-gnu-gcc -dumpspecs | sha256sum
for run in a b; do
  d="$PRIVATE_RUN/build-$run"
  mkdir -m 700 "$d"
  python3 "$QUALIFIED_TREE/userspace/adapter-status/configure-release.py" "$QUALIFIED_TREE/userspace/n1-indicator/kernel.release" "$d"
  printf '%s  %s\n' ff94374efd61fe9ff6bc2b62e3806ffb11fe3289154222433b75f88d62bbe43f "$d/expected-release.h" | sha256sum -c -
  aarch64-linux-gnu-gcc -std=c11 -Os -Wall -Wextra -Werror -fno-ident -fno-pie -ffunction-sections -fdata-sections -fstack-protector-strong -I"$d" -c "$QUALIFIED_TREE/userspace/n1-indicator/init.c" -o "$d/consumer.o"
  aarch64-linux-gnu-gcc -static -no-pie -Wl,--gc-sections,--build-id=none -o "$d/init" "$d/consumer.o"
done
INIT1="$PRIVATE_RUN/build-a/init"
INIT2="$PRIVATE_RUN/build-b/init"
cmp "$INIT1" "$INIT2"
stat -c '%s %n' "$INIT1" "$INIT2"
sha256sum "$INIT1" "$INIT2"
```

These commands compile only, not strict qualification; no execution. Before any pack, run Userspace5's actual accepted enabled verifier (exact command and report format pending, no guess) on these exact source/object/binary bytes; confirm two identical outputs, exact release, both backends, one/two milestone/fallback/parent gates, allowed+required imports, guard relocations, static AArch64 ET_EXEC, no dynamic/interpreter/NEEDED/W+X/executable stack, no prohibited shell/tty/exec/socket or stale/fixture markers, distinct release-matched observer and approved identity. Retain the exact qualification report. If the accepted verifier uses different outputs, use those audited outputs instead. Never replace accepted digest with an observed unexpected digest.

### C. Local binding after review, no auto-authorization

Set QUALIFIED_INIT_BYTES and QUALIFIED_INIT_SHA256 from the accepted strict repeat-build result (not guessed); PRIVATE_CONTRACT_SHA256 and QUALIFICATION_REPORT_SHA256 from reviewed actual private contract/report; QUALIFICATION_REPORT to actual report path; DESCRIPTOR_VID/PID (lowercase 0x plus four hex), DESCRIPTOR_PRODUCT and DESCRIPTOR_MARKER from Sol-approved private identity. The report can be text/JSON; exact bytes are hash-bound. Binding is owner's local approval record, not a substitute for the strict verifier. No fields can be omitted.

```bash
: "${QUALIFIED_INIT_BYTES:?}" "${QUALIFIED_INIT_SHA256:?}" "${PRIVATE_CONTRACT_SHA256:?}" "${QUALIFICATION_REPORT_SHA256:?}" "${QUALIFICATION_REPORT:?}" "${DESCRIPTOR_VID:?}" "${DESCRIPTOR_PID:?}" "${DESCRIPTOR_PRODUCT:?}" "${DESCRIPTOR_MARKER:?}"
CONTRACT="$PRIVATE_RUN/contract.h"
REPORT="$PRIVATE_RUN/qualification-report"
install -m 600 "$QUALIFIED_TREE/userspace/n1-indicator/contract.h" "$CONTRACT"
install -m 600 "$QUALIFICATION_REPORT" "$REPORT"
chmod 600 "$INIT1" "$INIT2"
cmp "$INIT1" "$INIT2"
test "$(stat -c %s "$INIT1")" = "$QUALIFIED_INIT_BYTES"
printf '%s  %s\n' "$QUALIFIED_INIT_SHA256" "$INIT1" | sha256sum -c -
printf '%s  %s\n' "$QUALIFIED_INIT_SHA256" "$INIT2" | sha256sum -c -
printf '%s  %s\n' "$PRIVATE_CONTRACT_SHA256" "$CONTRACT" | sha256sum -c -
printf '%s  %s\n' "$QUALIFICATION_REPORT_SHA256" "$REPORT" | sha256sum -c -
BINDING="$PRIVATE_RUN/owner-binding.json"
export BINDING QUALIFIED_SOURCE_COMMIT QUALIFICATION_HANDOFF_COMMIT OBSERVER_COMMIT QUALIFIED_INIT_BYTES QUALIFIED_INIT_SHA256 PRIVATE_CONTRACT_SHA256 QUALIFICATION_REPORT_SHA256 DESCRIPTOR_VID DESCRIPTOR_PID DESCRIPTOR_PRODUCT DESCRIPTOR_MARKER
python3 - <<'PY'
import os,json
from pathlib import Path
e=os.environ
q=dict(schema="oneli-indicator-owner-binding-v1",
       release="7.3.0-rc6-g026dc9430077",
       kernel="026dc9430077222e734a0edc551b72a85c892fc4",
       producer_sha256="a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d",
       bound_handoff="5c593dfaf177064a3f1cf0504336795e213e759b",
       qualified_source_commit=e["QUALIFIED_SOURCE_COMMIT"],
       qualification_handoff_commit=e["QUALIFICATION_HANDOFF_COMMIT"],
       observer_commit=e["OBSERVER_COMMIT"],
       contract_sha256=e["PRIVATE_CONTRACT_SHA256"],
       qualification_report_sha256=e["QUALIFICATION_REPORT_SHA256"],
       init_bytes=int(e["QUALIFIED_INIT_BYTES"]),init_sha256=e["QUALIFIED_INIT_SHA256"],
       descriptor_vid=e["DESCRIPTOR_VID"],descriptor_pid=e["DESCRIPTOR_PID"],
       descriptor_product=e["DESCRIPTOR_PRODUCT"],descriptor_marker=e["DESCRIPTOR_MARKER"])
with Path(e["BINDING"]).open("x") as f:
    json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
PY
```

Review owner-binding.json privately against Sol/Userspace5 accepted evidence. Only after confirming exact approval record its SHA256, independently retained as BINDING_SHA256. Do not merely derive an approval from unqualified files.

```bash
BINDING_SHA256="$(sha256sum "$BINDING" | cut -d' ' -f1)"
```

### D. Pack, then separate saved-file verification

From tested clean PACK_TREE (do not modify any source or old output):

```bash
cd "$PACK_TREE"
test "$(git rev-parse HEAD)" = 14623c8347a0d25da19437882ceca1ac4ea54ac6
git diff --quiet
git diff --cached --quiet
OUT="$PRIVATE_RUN/oneli-chosen-indicator-combined"
python3 -B scripts/package_oneli_indicator_combined.py pack --inputs "$INPUTS" --stock-archive "$STOCK_ZIP" --producer "$LED_ZIP" --init "$INIT1" --init-repeat "$INIT2" --modules "$MODULE_DIR" --aosp "$AOSP" --out "$OUT" --binding "$BINDING" --binding-sha256 "$BINDING_SHA256" --contract "$CONTRACT" --qualification-report "$REPORT" | tee "$PRIVATE_RUN/pack.json"
python3 -B scripts/package_oneli_indicator_combined.py verify --inputs "$INPUTS" --stock-archive "$STOCK_ZIP" --producer "$LED_ZIP" --init "$INIT1" --init-repeat "$INIT2" --modules "$MODULE_DIR" --aosp "$AOSP" --out "$OUT" --binding "$BINDING" --binding-sha256 "$BINDING_SHA256" --contract "$CONTRACT" --qualification-report "$REPORT" | tee "$PRIVATE_RUN/verify.json"
cmp "$PRIVATE_RUN/pack.json" "$PRIVATE_RUN/verify.json"
stat -c '%s %n' "$OUT/oneli-v4.PRIVATE.UNSIGNED.img"
sha256sum "$OUT/oneli-v4.PRIVATE.UNSIGNED.img"
```

Both must exit0, status PASS, same output bytes/SHA256/sections, release7.3.0-rc6-g026dc9430077, producer16903051178, independent_unpack/independent_record_validation/independent_libarchive all pass, unchanged_non_init_records20, added_records4, private_unsigned/private_in_house_only true, runtime_validated false. Independently compare actual final stat/hash to both reports. Detailed manifest includes approved binding and exact partner/module/producer pins. Image length/hash are intentionally unknown until actual local qualified assembly. If any gate fails, HOLD and keep diagnostic evidence local; never relax checks, overwrite old image or use partially written output. Fresh private directory for any authorized rerun. Sol accepts sanitized result only; private source/contract/binaries/image/bootargs/manifest not published.

## Scope / remaining gates

No private enabled output or actual private composition accessed or produced in this chat; no local Codex, remote/local machine access, other chat dispatch, monitor changes, kernel build, USB/handset, flash or merge. Public producer and synthetic packaging tooling ready. Strict pending Userspace5 enabled identity, actual owner local compile/report and independent saved-image verification still required. New image is a RAM-only candidate, not proof of physical boot or authorization for a handset test. Prior USB-only image and packager preserved. STOP.

## Userspace 5 completion: exact owner-local qualification entry

Userspace5 [handoff b1b342aae3652e2a8cf8e3f02b9886fe3d35b87b](https://github.com/Drzet/razr2022_nuc/blob/b1b342aae3652e2a8cf8e3f02b9886fe3d35b87b/docs/handoffs/2026-10-11-userspace-debian.md) delivers exact tested source15378815d3eafcdefbd72d4611510f78737f363b, five-definition patch and release-matched observer. [CI49601282604](https://github.com/Drzet/razr2022_nuc/actions/runs/49601282604) specification/observer synthetic PASS, not enabled production ELF qualification. Owner reported completion in chat. Main remains9d69b46cfa9b432d8c2c89ca562094a705492f70; Sol acceptance and handset hold unchanged.

New tested preparation commit [d6818b68ad6ef1a090de49c37292ee69d5310f16](https://github.com/Drzet/razr2022_nuc/commit/d6818b68ad6ef1a090de49c37292ee69d5310f16). [Owner-local qualifier](https://github.com/Drzet/razr2022_nuc/blob/d6818b68ad6ef1a090de49c37292ee69d5310f16/scripts/qualify_oneli_indicator_private.py) with [text-only test](https://github.com/Drzet/razr2022_nuc/blob/d6818b68ad6ef1a090de49c37292ee69d5310f16/tests/test_indicator_local_qualification.py). Existing combined packager remains byte-identical to tested14623c83. New helper verifies clean exact Userspace5 source, accepted compiler specs, all source/patch/observer pins, exact three modules. Runs public specification/observer tests, applies approved patch only in disposable owner-local worktree; runs enabled wrapped models (host/sanitizer/ARM64 qemu-user, 730 labels per mode required) with actual child processes suppressed by inherited fake fork. Test-only assertions and their exact source pin are adapted for approval1, restored after test. Compiles and statically inspects two private AArch64 outputs using accepted flags, exact imports/guards/markers/retained backend checks, file identity and byte repeatability. Never executes standalone PID1. Reports candidate binding, not approval. Refuses CI environment. No actual enabled compile or enabled wrapped run performed in this chat or CI; owner-local outcome remains unverified. Exact old Ubuntu cross-toolchain specs required, mismatch is HOLD, not an override.

[CI49613391762](https://github.com/Drzet/razr2022_nuc/actions/runs/49613391762), job152788579501 SUCCESS; exact pins, patch text, binding compatibility, transformed source derivation, exact rewritten fixture pin and CI prohibition checked without compiling enabled code. [Text artifact16915226696](https://github.com/Drzet/razr2022_nuc/actions/runs/49613391762/artifacts/16915226696), API size723, SHA256 870488ff82ad34024e4596acde5612088df50987d77ed009374ebee2fcbe9628; metadata/log verified, ZIP bytes not downloaded. Existing packaging synthetic CI remains49602496317. No private image/binary or device action.

Replace previous sections B/C with this exact local procedure after Sol accepts Userspace5, and use new tested PACK_TREE revision d6818b68ad6ef1a090de49c37292ee69d5310f16 (rather than 14623c83 in A/D). First complete section A producer audit, MODULE_DIR preparation. Existing prepared PACK_TREE can be switched if clean. Set QUALIFIED_TREE to fresh disposable worktree path outside PRIVATE_RUN; no guessed paths. Use the same shell/variables:
```bash
set -euo pipefail
umask 077
git -C "$PROJECT_REPO" fetch origin razr/boot-combined-packaging razr/userspace-indicator-private-spec
test -z "$(git -C "$PACK_TREE" status --porcelain)"
git -C "$PACK_TREE" checkout --detach d6818b68ad6ef1a090de49c37292ee69d5310f16
git -C "$PROJECT_REPO" worktree add --detach "$QUALIFIED_TREE" 15378815d3eafcdefbd72d4611510f78737f363b
QUAL_DIR="$PRIVATE_RUN/qualification"
python3 -B "$PACK_TREE/scripts/qualify_oneli_indicator_private.py" --source "$QUALIFIED_TREE" --modules "$MODULE_DIR" --out "$QUAL_DIR" --local-private-build
```
Expected status PASS_LOCAL_QUALIFICATION_REVIEW_REQUIRED; actual init size/hash not predicted. Inspect qualification-report.json, both builds, wrapped logs and owner-binding.json privately. If anything fails, no pack. Only after explicit Sol review and approval of actual report and binding bytes:
```bash
INIT1="$QUAL_DIR/build-a/init"
INIT2="$QUAL_DIR/build-b/init"
CONTRACT="$QUAL_DIR/contract.h"
REPORT="$QUAL_DIR/qualification-report.json"
BINDING="$QUAL_DIR/owner-binding.json"
BINDING_SHA256="$(sha256sum "$BINDING" | cut -d' ' -f1)"
```
Retain the approved binding digest independently. Run section D pack/verify commands unchanged except exact checkout gate now d6818b68ad6ef1a090de49c37292ee69d5310f16. No automatic approval or handset action. The previous USB-only image and wrapper remain untouched. STOP.

## Owner-authorized hosted qualification supersedes local compilation

Owner explicitly authorized the efficient hosted compile/qualify/retain workflow. Repository visibility independently confirmed PUBLIC, so plain enabled artifact publication was not permitted. Instead, generated one-time RSA3072 recipient key in the chat's working environment; delivered private key separately to owner in chat, never sent to GitHub. Public certificate SHA256 a63ef20b40c7a432d5fdf32f19d3b9794f090ce054c011788b9e2d1dae2c79a9 pinned; CMS AES256-GCM with RSA-OAEP SHA256, synthetic encrypt/decrypt byte comparison PASS. Actual encrypted bundle not decrypted by Boot. Public ciphertext is downloadable, not a private repository; confidentiality depends on owner keeping key private and trust in hosted CI/chat service. No repo visibility change. Do not commit key, plaintext or applied contract.

[Exact hosted workflow ab110934c7d9c1823ac2707d05b943e76272c105](https://github.com/Drzet/razr2022_nuc/blob/ab110934c7d9c1823ac2707d05b943e76272c105/.github/workflows/boot-indicator-encrypted-ci.yml). Qualifier source1685cc5ece0857c07565e574962d283d3ad520c7 permits explicit hosted scope only in exact project/ref and private runner-temp; direct CLI remains local-only. Uses same previously text-tested derivation and exact toolchain; no kernel build or stock/private image. [Run49619616747](https://github.com/Drzet/razr2022_nuc/actions/runs/49619616747), job152811019274 SUCCESS; independently read log and artifact metadata. Producer audit83 members/11 release/15 log hashes/DT/three modules/11 QEMU tuples PASS. Actual full enabled wrapped normal/ASan+UBSan/ARM64 qemu-user 730 each, byte-equal logs; two actual enabled static ARM64 builds identical, import/guard/ELF/marker gates PASS. No standalone PID1 execution or actual USB. Actual enabled init707224 bytes SHA256 4b0b17a6425d9c7c6a34c42043850f104689e6f5b6c11246810b673e9c48d8b0 (same length as disabled baseline but different digest). Candidate binding SHA256 f284ac9d71d2b6c292caa8ca6d656b7931d6e89cb2ae78ea13a5df1d30aa6e73.

[Encrypted artifact16916488569](https://github.com/Drzet/razr2022_nuc/actions/runs/49619616747/artifacts/16916488569), ZIP748687 bytes API SHA256 44d029a01cacf24eb88f6e49f31f9574b4384c59aab7cc34007de76d74cda271, retention7 days. Only qualification.tar.gz.cms and SHA256SUMS uploaded. Ciphertext SHA256 c9919e7f4e354da4d24c5d956de649cb957a2807c792f062511f0c4806d814ac verified from job log; plaintext files in runner temp removed before artifact step; public source restored. ZIP bytes not separately downloaded here. Bundle contains both builds, strict qualification report, wrapped logs, contract, candidate binding, three matching modules and producer audit. No stock firmware or boot image.

**No more local compilation.** Owner obtains key from chat and sets KEY to actual local key path. Set PRIVATE_BASE, PROJECT_REPO, PACK_TREE, INPUTS, STOCK_ZIP, AOSP as in prior instructions; actual paths not guessed. Create a fresh private run directory; use exact tested checkout ab110934c7d9c1823ac2707d05b943e76272c105, original packager bytes unchanged. Commands (GitHub CLI authenticated, openssl3, unzip, tar, sha256sum):

```bash
set -euo pipefail
umask 077
: "${KEY:?}" "${PRIVATE_BASE:?}" "${PROJECT_REPO:?}" "${PACK_TREE:?}" "${INPUTS:?}" "${STOCK_ZIP:?}" "${AOSP:?}"
chmod 600 "$KEY"
PRIVATE_RUN="$(mktemp -d "$PRIVATE_BASE/oneli-indicator-ci.XXXXXXXX")"
git -C "$PROJECT_REPO" fetch origin razr/boot-combined-packaging
git -C "$PROJECT_REPO" worktree add --detach "$PACK_TREE" ab110934c7d9c1823ac2707d05b943e76272c105
gh api repos/Drzet/razr2022_nuc/actions/artifacts/16916488569/zip > "$PRIVATE_RUN/qualified.zip"
printf '%s  %s\n' 44d029a01cacf24eb88f6e49f31f9574b4384c59aab7cc34007de76d74cda271 "$PRIVATE_RUN/qualified.zip" | sha256sum -c -
mkdir -m 700 "$PRIVATE_RUN/encrypted"
unzip -q "$PRIVATE_RUN/qualified.zip" -d "$PRIVATE_RUN/encrypted"
printf '%s  %s\n' c9919e7f4e354da4d24c5d956de649cb957a2807c792f062511f0c4806d814ac "$PRIVATE_RUN/encrypted/qualification.tar.gz.cms" | sha256sum -c -
openssl cms -decrypt -binary -inform DER -in "$PRIVATE_RUN/encrypted/qualification.tar.gz.cms" -inkey "$KEY" -out "$PRIVATE_RUN/qualification.tar.gz"
tar --no-same-owner --no-same-permissions -xzf "$PRIVATE_RUN/qualification.tar.gz" -C "$PRIVATE_RUN"
rm "$PRIVATE_RUN/qualification.tar.gz"
QUAL_DIR="$PRIVATE_RUN/qualification"
INIT1="$QUAL_DIR/build-a/init"
INIT2="$QUAL_DIR/build-b/init"
MODULE_DIR="$QUAL_DIR/modules"
CONTRACT="$QUAL_DIR/contract.h"
REPORT="$QUAL_DIR/qualification-report.json"
BINDING="$QUAL_DIR/owner-binding.json"
BINDING_SHA256=f284ac9d71d2b6c292caa8ca6d656b7931d6e89cb2ae78ea13a5df1d30aa6e73
cmp "$INIT1" "$INIT2"
test "$(stat -c %s "$INIT1")" = 707224
printf '%s  %s\n' 4b0b17a6425d9c7c6a34c42043850f104689e6f5b6c11246810b673e9c48d8b0 "$INIT1" | sha256sum -c -
printf '%s  %s\n' "$BINDING_SHA256" "$BINDING" | sha256sum -c -
```

If LED_ZIP already available use exact retained archive; otherwise download:
```bash
LED_ZIP="$PRIVATE_RUN/producer.zip"
gh api repos/Drzet/razr2022_nuc/actions/artifacts/16903051178/zip > "$LED_ZIP"
printf '%s  %s\n' a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d "$LED_ZIP" | sha256sum -c -
```

Review qualification report/binding and obtain Sol acceptance. Then exact same section D pack/verify commands, with checkout ab110934c7d9c1823ac2707d05b943e76272c105 and OUT="$PRIVATE_RUN/oneli-chosen-indicator-combined". Both must pass independently with identical saved image hash/sections and unchanged records20/new4. If existing PACK_TREE already prepared, check clean and checkout detached exact SHA instead of worktree add. No build, extraction of stock files beyond existing private packaging, device access, monitor changes or live trial by Boot. Actual decryption and private packaging remain owner-local; physical boot unvalidated. STOP.
