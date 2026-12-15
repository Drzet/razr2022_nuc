# Boot 7 · RNG512 producer finalized; placement replay and grouped package tooling PASS

Advisor dispatch main [57b3156fa87d3544329811329da22dd45d5e3e11](https://github.com/Drzet/razr2022_nuc/blob/57b3156fa87d3544329811329da22dd45d5e3e11/docs/NEXT_TASKS.md); AGENTS/NEXT_TASKS read, main and both assigned branch heads rechecked. [Prior RNG512 checkpoint](https://github.com/Drzet/razr2022_nuc/blob/5aa624e81dfca3629936102c44f6b54a70080386/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md), [prior grouped packager](https://github.com/Drzet/razr2022_nuc/blob/997968b60a88c265495058944b9e908d4fd90793/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). No kernel rebuild, private input access, local Codex, packaging actual image, handset/USB, monitor change or merge. Existing wrappers and images preserved.

## Accepted producer, final member identity

[Kernel25d4c756069c175c5bb37905d8a713cb826f741d](https://github.com/Drzet/linux/commit/25d4c756069c175c5bb37905d8a713cb826f741d), actual release7.3.0-rc6-g25d4c756069c. Producer workflow project46994d70778bcca5a28fec7d4eefa124c3e1a45c, [run49644659689](https://github.com/Drzet/razr2022_nuc/actions/runs/49644659689) job152900650473 SUCCESS. Independently reviewed logs: 99 old/new host site controls (16 selections) each normal/sanitizer; absent/1/256/257/512 accepted, empty/513 site11, valid512 with missing endpoint site12, nokaslr unchanged, 273 metadata regressions, 74 parser/35 reason/59 runtime/4 duplicate controls. Full Image/modules, config/DTB byte equality, USB/LED builtins and actual PREL32 initcalls, linked backing, stack, ABI and persistence checks PASS. Exact Image QEMU13 PASS: ten fallback PID1/powerdown, three selected early PI only; selected-rng512 full copy/retirement, bad-rng513 CHOSEN6/V1/R0/F11. No native hardware result.

[Producer16931975840](https://github.com/Drzet/razr2022_nuc/actions/runs/49644659689/artifacts/16931975840), ZIP84888241 bytes SHA256 7a05af79cda90dd35f5e9d3be8e80f6e850d7836bb0c9337627b4d5f2ebb3b48. [QEMU16929873807](https://github.com/Drzet/razr2022_nuc/actions/runs/49644659689/artifacts/16929873807), ZIP2202 bytes SHA25689a27dc7f7365fadd19e9f452037b2a80425b14312e3b9356ba5b3c0daedfb32 (upload log and API agree). All11 release member pins checked in new read-only CI against exact downloaded producer:
- Image37095936: 0afa6b10e1518114404dac3d40963ba4e520eef48dbac0adf352d49c3204231f
- System.map6766367: 563c5822b2e613c6d7980e1c4440085ba35db1ad0172b8d7661377693945b021
- Module.symvers1270930: 2b6d7c6e2b419ab4c503211d802fd978e35f9e48793d2851c4167e4234ae1481
- kernel.config260305: fa8dec989096c3b630b7a16184f379eed128ea9d283b2ade7321dbc8dc6cfd01
- kernel.release24: 36325ed7912c74d8b0a4f13bdf37c6e4cd06627e8545894ca264a2f15ec58ad8
- modules.builtin28271: 9c34ce2ca118af31dc78096426348ae1a6c4fb2aa58948394ac72e4e5f6a58a9
- modules.builtin.modinfo418478: 82e47bfd647effc5b6aa170018b49abd267501143842ddd16154d23cb5ad2330
- modules.order40498: 24fcc6a9f6f92547123c1e6f1ac10a8b38235c4f3a77d57796ba1a3a4a49c4e2
- modules.tar.zst16837895: 307080f3768e049ac7252d7bdb6ff5cb9c4199c7c5925a03dab462b62b946109
- sm8475-motorola-oneli.dtb108746: a1aa0efbb7502860d7b52b111cd960923ea6d02045ebef13491c0ee6458d8174
- source-identity.txt150: af5b054a19a96e9fcc333f4c881002d7886d53c9b472971742a2edfdd67d0d23
New modules (retained but **not added to grouped diagnostic**): libcomposite.ko90744 b0c6927800033f87285f1e4faca102bcac111ddae18eea646154b1318d831d1b; u_serial.ko25480 2732905f9c3eb54a2de78d19fedc2b4977fbed068032cf7f312abe4c2d58f8b5; usb_f_acm.ko16512 40515d6cf40154baab27aa6b91102570dedc6ba9ea8af08594ad6e71c3c44525; modules.dep 06a55c423f0516c54e9e48e27632304d5710f737c304f4d9c7ba20361ac22732. Exact new vermagic and existing dependencies checked. Prior producer16903051178 unchanged.

## Exact placement geometry and replay outcome

[Claude's original replay](https://github.com/Drzet/razr2022_nuc/blob/9d3e8befb9b426fe90fed44f37ad0706aaeb233d/docs/notes/claude-2026-12-15.md#addendum--offline-selector-replay-on-the-real-stock-tree) used guessed64MiB span, assumed DT positions and stock initrd. Both retained System.map archives now independently verified by CI: _end-_text=37814272 (0x2410000,36.0625MiB), not file size37095936. Both Image headers(0,37814272,10). All linked offsets equal: template[0x18e8000,0x19028ca), scratch[0x1903000,0x1943000), output[0x231f000,0x235f000). Actual template bytes identical and embedded. New selector header3161849155a15c4924ed8c8b24779075ad9a0da4, old418e263cca5ea7a771d9460019ed345f00bcb422, ABI da76e43dd7ae4ba3f929ccd76fbada47a1bcb23d. Copy/retirement exact production logic, no modulo restriction.

Observed **stock** code start0xa8000000, stock initrd0xb7236000–0xb7fff0e8 exclusive from Claude's owner-local report. [INFERRED] If same experimental text start then exact linked image occupies [0xa8000000,0xaa410000), much smaller than original assumed64MiB. No overlap with the **stock reference** initrd; not an experimental placement proof. Candidate text address, DT x0, bootargs and candidate initrd start/end remain unknown in accessible evidence. No derivation of absolute PA from boot.img header/file offsets. No claim that stock sanitization reconstructs actual loader metadata or actual live seed.

[Replay runner](https://github.com/Drzet/razr2022_nuc/blob/891893f63a7757bde523c5a194f556f7373a43a0/scripts/replay_oneli_rng512_placement.py) reuses prior descriptor probe's exact host front-end, both pinned selector sources and libfdt plus dtc2d10aa2afe35527728db30b35ec491ecb6959e5c. Model applies only synthetic512-byte RNG, raw candidate-equivalent bootargs and endpoints (existing endpoint widths preserved); supplied stock-derived tree and args never modified. Exact map_fdt bound, rounded FDT span, config-derived CMA2MiB and evidence-labeled physical limit; host probe checks full selected seed copy and retirement, rejects failed transactions without source changes. Runs old and corrected with same explicit PA scenario; reports S/V/R/F, selection size, physical interval overlap booleans. Every case explicitly labels each input as candidate_capture, loader_evidence, stock_reference or hypothesis; provenance not authenticated. Up to512 hypothetical x0 per case and1024 total, no automatic scanning guessed addresses. For unresolved initrd/text use separate evidence-labeled hypotheses, never substitute silently. Optional actual saved boot image and exact stock vendor_boot provide compressed generic/vendor fragment sizes and minimum combined bytes; optional captured loaded initrd verifies exact fragment order, zero padding or checksum-valid tail and total extent. File layout alone cannot establish PA or full actual loaded size. Older image layout is labeled LED256; its extent cannot be presumed identical to future RNG512 image. Always model replay, not direct captured entry.

[Focused CI49652395122](https://github.com/Drzet/razr2022_nuc/actions/runs/49652395122), job152928447686 SUCCESS. Exact both public producer archive digests, all release manifest/evidence hashes, embedded DT and System.map offsets verified; actual host probes executed on **synthetic stock-derived fixture**: old6/1/0/11 corrected1/1/0/0 at known nonoverlapping synthetic placement, BOUNDS2/0/0/0 at x0 inside image, corrected PLACEMENT7/1/0/0 in synthetic carveout. Four context rejections PASS. Synthetic grouped pack/repeat/independent saved readback20 unchanged/0 added,23 rejection controls PASS. [Text evidence16932098558](https://github.com/Drzet/razr2022_nuc/actions/runs/49652395122/artifacts/16932098558) ZIP1236 SHA2564d87b88a184881b05731af11078b92526bcb312d07ccce4dd36405aad7ec7801. Two earlier preparation failures were inherited undefined Python KERNEL variable and incorrect expected fixture rejection label; fixed, final run passed. No kernel or consumer build. Tested commit891893f63a7757bde523c5a194f556f7373a43a0.

### Owner-local replay (no handset commands)

Use existing private stock-derived FDT from Claude, raw candidate-equivalent bootargs property bytes **including single terminating NUL** (not guessed from v4 header or stock /proc/cmdline), context JSON, exact two retained public ZIPs, existing local git trees containing both kernel commits and dtc pin. No raw evidence upload. Python3, GCC, git, libfdt built from pinned sources by script, libarchive/LZ4 for optional image audit. Set actual paths:
```bash
set -euo pipefail
umask 077
git -C "$PROJECT_REPO" fetch origin razr/boot-rng-discard
git -C "$PROJECT_REPO" worktree add --detach "$PACK_TREE" 891893f63a7757bde523c5a194f556f7373a43a0
```
Use clean existing worktree instead if already prepared. Set RNG_ZIP/LED_ZIP to exact retained ZIPs, or fetch with gh api repos/Drzet/razr2022_nuc/actions/artifacts/16931975840/zip and .../16903051178/zip into fresh owner-private storage. No kernel build. Missing git objects fetched normally before offline invocation; replay itself does not fetch. Context exact schema:
```json
{
  "schema":"oneli-rng512-placement-model-v1",
  "source_fdt_sha256":"<sha256 of private stock-derived FDT>",
  "bootargs_sha256":"<sha256 of raw candidate-equivalent bootargs property>",
  "cases":[{
    "kernel_text_pa":"<0x hex actual or hypothesis>",
    "fdt_x0_pas":["<0x hex actual or hypothesis>"],
    "initrd_start_pa":"<0x hex>",
    "initrd_end_pa":"<0x hex exclusive>",
    "pa_bits":0,
    "evidence":{
      "kernel_text":{"kind":"hypothesis","reference":"<local evidence or explicit assumption>"},
      "fdt_x0":{"kind":"hypothesis","reference":"<local evidence or explicit assumption>"},
      "initrd":{"kind":"hypothesis","reference":"<local evidence or explicit assumption>"},
      "bootargs":{"kind":"hypothesis","reference":"<local evidence or explicit assumption>"},
      "pa_bits":{"kind":"hypothesis","reference":"<local evidence or explicit assumption>"}
    }
  }]
}
```
Placeholders/zero intentionally invalid. Supply actual addresses and evidence kinds; allowed effective PA bits32/36/40/42/44/48/52 not exceeding actual config. For actual runtime derive from observed MMFR0 PARange and config; for sensitivity label assumed bits. Multiple explicit x0 values require hypothesis. Do not label stock-derived values candidate_capture. Populate two file hashes with sha256sum on owner host. Local references are not emitted. The one command:
```bash
python3 -B "$PACK_TREE/scripts/replay_oneli_rng512_placement.py" --producer "$RNG_ZIP" --led-producer "$LED_ZIP" --fdt "$FDT" --bootargs "$BOOTARGS_RAW" --context "$PLACEMENT_JSON" --kernel-tree "$KERNEL_TREE" --dtc-tree "$DTC_TREE" > "$PRIVATE_RUN/placement-result.json"
```
Optional add --image "$EXPERIMENTAL_IMAGE" --vendor-boot "$VENDOR_BOOT" and, only if genuinely captured for that image, --loaded-initrd "$LOADED_INITRD". Exit0 means old site11 and corrected SELECTED in every supplied scenario (still model only), 3 means at least one other result (inspect saved JSON), 2 HOLD input error. With set -e use command inside if/else to retain and inspect status3. Share only sanitized JSON with Advisor (physical addresses/status and evidence kinds; no raw FDT/args/seeds). Actual local replay remains OPEN: private stock-derived bytes, evidenced experimental x0/initrd and candidate args not available here. If addresses genuinely unavailable, run bounded hypotheses and report unresolved rather than claiming complete placement validation. No phone capture requested now.

## Grouped profile packaging preparation

[Packager](https://github.com/Drzet/razr2022_nuc/blob/891893f63a7757bde523c5a194f556f7373a43a0/scripts/package_oneli_rng512_status_timing.py) and [producer pin helper](https://github.com/Drzet/razr2022_nuc/blob/891893f63a7757bde523c5a194f556f7373a43a0/scripts/oneli_rng512_producer.py) tested above. Only profile entry, N1_CHOSEN_DISCARD_PROFILE_V1. No controls or site-only marker, stale LED release or experimental activation. Prior immutable wrapper e8763e9d15a0d032984a6372d5156c6af11edf06 checked; exact stock partner and init-only method retained. Userspace branch razr/userspace-rng512-status-timing source756ced92c1601f63fb26173222d64eaf7730d894 read; report schema, four pins and149 named tests per mode match exactly. Actual qualification output and approved binding still pending at Boot verification. No guessed ELF hash.

Binding schema oneli-rng512-status-timing-binding-v1 with exact fields:
- kernel25d4c756069c175c5bb37905d8a713cb826f741d, release7.3.0-rc6-g25d4c756069c, producer16931975840, producer_sha256 above.
- base_source25719f5ed5a4299f24e22ede512649ed2cb8aa76, base_handoff0e4513f4e180c2b28913d2f0bdc1350110bbfcbd (historical grouped logic pins retained deliberately; immediate prior release qualification6c27b01d referenced separately).
- entry profile; source_commit, qualification_handoff, qualification_report_sha256, init_bytes, init_sha256 from accepted actual Userspace result.
Report schema oneli-rng512-status-timing-qualification-v1: status PASS, entry/kernel/release/source_commit/init_bytes/init_sha256 match binding, source_pins profile.h aca433077050436655a1a87422a2f9a494361ebc7c3396c8073906e1f4ec426e; init.c 3e87919522b1785efd0d70c5409698f3f6cc3ffd651d3f134cf7b764bd0cb580; control41.c adb3183a1f3f761f4a07ba0c9d92db33be8dff63008302c46bbb89ca95d4c71d (source only); kernel.release36325ed7912c74d8b0a4f13bdf37c6e4cd06627e8545894ca264a2f15ec58ad8. release_header_sha256547e5e586d25b85681e00ff0c2eba1c8c30493120172b98e6fc7ac106d1d39f4. repeat_builds2, static_elf/strict_imports/negative_symbols/stack_guards/exclusive_markers PASS, wrapped_cases host149/sanitizer149/arm64149, standalone_executed/led_activation/gadget_activation false. Exact key set in wrapper. Advisor must approve binding SHA separately. Retain actual ordinary ELF/report from Userspace CI; no local compile.

After approved actual binding and local replay review, existing INPUTS/STOCK_ZIP/AOSP and exact downloaded INIT_PROFILE/QUALIFICATION_REPORT/BINDING with reviewed APPROVED_BINDING_SHA256, fresh PRIVATE_RUN0700. chmod600 binding/report, independently hash ZIP and members against Userspace handoff. Use exact tested checkout:
```bash
cd "$PACK_TREE"
test "$(git rev-parse HEAD)" = 891893f63a7757bde523c5a194f556f7373a43a0
git diff --quiet
git diff --cached --quiet
OUT="$PRIVATE_RUN/oneli-rng512-status-timing-profile"
python3 -B scripts/package_oneli_rng512_status_timing.py pack --entry profile --inputs "$INPUTS" --stock-archive "$STOCK_ZIP" --producer "$RNG_ZIP" --init "$INIT_PROFILE" --aosp "$AOSP" --out "$OUT" --binding "$BINDING" --binding-sha256 "$APPROVED_BINDING_SHA256" --qualification "$QUALIFICATION_REPORT" | tee "$PRIVATE_RUN/rng512-pack.json"
python3 -B scripts/package_oneli_rng512_status_timing.py verify --entry profile --inputs "$INPUTS" --stock-archive "$STOCK_ZIP" --producer "$RNG_ZIP" --init "$INIT_PROFILE" --aosp "$AOSP" --out "$OUT" --binding "$BINDING" --binding-sha256 "$APPROVED_BINDING_SHA256" --qualification "$QUALIFICATION_REPORT" | tee "$PRIVATE_RUN/rng512-verify.json"
cmp "$PRIVATE_RUN/rng512-pack.json" "$PRIVATE_RUN/rng512-verify.json"
sha256sum "$OUT/oneli-v4.PRIVATE.UNSIGNED.img"
```
Both exit0, same PASS image bytes/hash/sections; exact actual saved hash;20 unchanged records/0 additions, three independent verification gates pass, runtime_validated and experimental_activation false. No overwrite. Once new image assembled, optional layout audit on that exact image rather than old image and re-evaluate any range hypothesis changed by its size. No live boot until Advisor accepts replay and saved image verification.

## Passive single-run plan (not authorization)

Retain prior grouped map D=15+26*slot seconds. SELECTED slot1 delay41; PLACEMENT slot9 delay249; CHOSEN structure slot6 delay171, keys slot7 delay197, other CHOSEN slot8 delay223; full mapping unchanged in prior handoff. Historical overhead22.515s illustrative only; e.g. SELECTED63.515s, PLACEMENT271.515s. Recent old LED grouped245.692s gives conditional22.692 only if slot8 and normal restart, not calibration of corrected kernel. Nominal retry centre +15s, ±5s illustrative windows; no nearest slot, retry/no-match/ambiguity inconclusive, no formal branch claim without matched-path calibration and independent reset exclusions. Use existing passive monotonic journal same physical port, Fastboot departure to first fresh stock Android USB arrival, verify stock A separately; missing/extra/gapped events or manual recovery invalidate timing. No experimental LED/gadget worker; built-in native probe behavior remains. No extra control, no monitor change, no auto retry.

**STOP.** Accepted kernel finalized; read-only dual-producer verification and focused synthetic replay/packaging PASS. Actual private placement replay and approved Userspace binding/local saved-image assembly remain OPEN. No handset action.
