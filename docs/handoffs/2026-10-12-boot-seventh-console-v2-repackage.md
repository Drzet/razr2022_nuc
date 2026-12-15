# Boot 7 · LED-kernel CHOSEN site-only packaging · synthetic PASS; qualified ELF available

15 December 2026. Pinned main ee8c75ea1883e3dc2ff3515b5458cd79d277e21d; AGENTS/NEXT_TASKS read; main and isolated branch rechecked unchanged. [Prior grouped timing handoff997968b6](https://github.com/Drzet/razr2022_nuc/blob/997968b60a88c265495058944b9e908d4fd90793/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) preserved. Scope offline preparation only; no private inputs, local Codex, kernel build, extra control, monitor changes, USB or handset operations.

## Deliverables and independent evidence

Branch razr/boot-led-chosen-site, tested [c660448a71f783a687175369e2189c78bd53281e](https://github.com/Drzet/razr2022_nuc/commit/c660448a71f783a687175369e2189c78bd53281e). Four new files only: [packager](https://github.com/Drzet/razr2022_nuc/blob/c660448a71f783a687175369e2189c78bd53281e/scripts/package_oneli_led_chosen_site.py) blob7ad7ae7a24d15faeff8f123da926fc7038327706, [offline comparison](https://github.com/Drzet/razr2022_nuc/blob/c660448a71f783a687175369e2189c78bd53281e/scripts/oneli_led_chosen_site_timing.py) blob0a3be26671e8fd91c5da2d16f36e3c2cf455d4a6, synthetic suite bloba75ce00f8f44e16f449a5f3318d5c85ff3f0ed7a, workflow blob585210c71bc8ecac86a4e5d5adf5148d04509b41. Prior timing/combined wrappers unchanged and blob-checked. [CI49639037404](https://github.com/Drzet/razr2022_nuc/actions/runs/49639037404), job152880546211 SUCCESS; independent log review: deterministic init-only pack/repeat/independent saved verify, 20 unchanged non-init records, zero additions, AOSP/libarchive/record checks, 22 rejection controls and 900002 decoder comparisons across two explicitly provisional offsets. Prior grouped36, combined64, descriptor76, discard103 and historical regressions PASS. [Text artifact16927165892](https://github.com/Drzet/razr2022_nuc/actions/runs/49639037404/artifacts/16927165892), API11105 bytes SHA256 e7a0c2b22898bdb5da983a64b434f51bba16c8296dcd7e6360e3b42b7393335a; metadata/log checked, not archive rehash. Initial run49638676013 rejected a stale schema in test fixture; fixed without weakening wrapper; intermediate49638811337 PASS. Final tightens exact121 cases to match Userspace's new verifier. Synthetic files only.

Unchanged kernel026dc9430077222e734a0edc551b72a85c892fc4, release7.3.0-rc6-g026dc9430077, [producer16903051178](https://github.com/Drzet/razr2022_nuc/actions/runs/49582395464/artifacts/16903051178), ZIP84888420 SHA256 a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d, Image37095936 SHA256 d49b4e4c956acc8ddea0bfca776eea068588537f88719821c6e6917e91aa3acb. Reuse previous exact producer and QEMU verification, no new kernel build. Directly checked [ABI header](https://github.com/Drzet/linux/blob/026dc9430077222e734a0edc551b72a85c892fc4/arch/arm64/kernel/pi/oneli-fdt-status.h) blobda76e43dd7ae4ba3f929ccd76fbada47a1bcb23d and actual predicates in oneli-fdt-test.h blob418e263cca5ea7a771d9460019ed345f00bcb422. All14 IDs preserved from reporting release; shape/keys predicates evolved in discard kernel, not byte-identical to original reporting selector. Positive site only coherent fallback CHOSEN6/V1/R0/F1..14. Native selected and non-CHOSEN map slot0, site1 is not SELECTED.

## Actual qualified consumer and schema

[Userspace5 handoff611273f8f1e9ca27118216822f8da6c4b1e45b6f](https://github.com/Drzet/razr2022_nuc/blob/611273f8f1e9ca27118216822f8da6c4b1e45b6f/docs/handoffs/2026-10-11-userspace-debian.md), tested source5cc4ee40ad7a7194a3e8156db58ccb910df40258. Independently read CI49638533226 job152878737802 SUCCESS and actual QUALIFICATION_REPORT log: exact schema/fields/source pins,121 cases each mode, repeat2, 33 imports, static/negative/guard/marker gates PASS, standalone/LED/gadget false. Ordinary retained [artifact16925857035](https://github.com/Drzet/razr2022_nuc/actions/runs/49638533226/artifacts/16925857035), ZIP296028 bytes SHA256 553554ec14545839c93ca1854005944a631dff671d2ec497a2ae6f5d18fcd4d0. profile.elf701808 bytes SHA256 6c0db838bacd8a3c3a8e989edb57b60759b866721888c9f8db37772b11a157fd; qualification-report.json1161 bytes SHA256 f5f63d2fccc56acf50674b87c7b7ef3872a5bddac297922bcac585788502d353. CI log/metadata independently checked, actual retained ZIP/ELF not downloaded here. Owner must hash downloaded bytes. No recompile.

Exact binding schema below (candidate fields from actual qualification, not approval; use Userspace's forthcoming binding revision and Sol-approved SHA256, not a digest generated from arbitrary data). Only entry profile permitted; no control option. Report schema oneli-led-chosen-site-qualification-v1; exact REPORT_FIELDS, SOURCE_PINS and HEADER in tested wrapper. Report must match actual source/ELF,121/121/121, all PASS gates and false activation; old grouped/combined/control/stale markers and hashes rejected. Pin approved binding digest separately. Binding:
```json
{
  "schema": "oneli-led-chosen-site-binding-v1",
  "kernel": "026dc9430077222e734a0edc551b72a85c892fc4",
  "release": "7.3.0-rc6-g026dc9430077",
  "producer": 16903051178,
  "producer_sha256": "a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d",
  "base_source": "f9015aac954ee1fbc63bbcffc342f5250960561a",
  "base_handoff": "daf96a00b2e5418d22c42ffa687e612da2a4af3a",
  "entry": "profile",
  "source_commit": "5cc4ee40ad7a7194a3e8156db58ccb910df40258",
  "qualification_handoff": "611273f8f1e9ca27118216822f8da6c4b1e45b6f",
  "qualification_report_sha256": "f5f63d2fccc56acf50674b87c7b7ef3872a5bddac297922bcac585788502d353",
  "init_bytes": 701808,
  "init_sha256": "6c0db838bacd8a3c3a8e989edb57b60759b866721888c9f8db37772b11a157fd"
}
```

Only init size/body changes; exact stock/Test5, vendor_boot and dtbo partner pins unchanged; independent raw record and LZ4/libarchive/AOSP checks, zero new paths/modules, no LED or gadget in PID1. Native kernel still probes built-in drivers; no physical cutoff, timing or no-hardware-operation claim. No existing image overwritten.

## Owner commands after Sol accepts exact binding and Boot handoff

Existing owner-defined PROJECT_REPO, PACK_TREE (fresh path), PRIVATE_RUN (fresh private0700 dir), INPUTS, STOCK_ZIP, AOSP, LED_ZIP from grouped preparation; use absolute paths. BINDING is Sol-approved exact local JSON (0600), APPROVED_BINDING_SHA256 independently supplied by Sol. Do not guess paths or approval. Bash:
```bash
set -euo pipefail
umask 077
git -C "$PROJECT_REPO" fetch origin razr/boot-led-chosen-site
git -C "$PROJECT_REPO" worktree add --detach "$PACK_TREE" c660448a71f783a687175369e2189c78bd53281e
gh api repos/Drzet/razr2022_nuc/actions/artifacts/16925857035/zip > "$PRIVATE_RUN/site-elf.zip"
printf '%s  %s\n' 553554ec14545839c93ca1854005944a631dff671d2ec497a2ae6f5d18fcd4d0 "$PRIVATE_RUN/site-elf.zip" | sha256sum -c -
mkdir -m 700 "$PRIVATE_RUN/site-elf"
unzip -q "$PRIVATE_RUN/site-elf.zip" -d "$PRIVATE_RUN/site-elf"
INIT_SITE="$PRIVATE_RUN/site-elf/profile.elf"
QUALIFICATION_REPORT="$PRIVATE_RUN/site-elf/qualification-report.json"
chmod 600 "$BINDING" "$QUALIFICATION_REPORT"
printf '%s  %s\n' 6c0db838bacd8a3c3a8e989edb57b60759b866721888c9f8db37772b11a157fd "$INIT_SITE" | sha256sum -c -
printf '%s  %s\n' f5f63d2fccc56acf50674b87c7b7ef3872a5bddac297922bcac585788502d353 "$QUALIFICATION_REPORT" | sha256sum -c -
printf '%s  %s\n' "$APPROVED_BINDING_SHA256" "$BINDING" | sha256sum -c -
printf '%s  %s\n' a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d "$LED_ZIP" | sha256sum -c -
cd "$PACK_TREE"
test "$(git rev-parse HEAD)" = c660448a71f783a687175369e2189c78bd53281e
git diff --quiet
git diff --cached --quiet
OUT="$PRIVATE_RUN/oneli-led-chosen-site-profile"
python3 -B scripts/package_oneli_led_chosen_site.py pack --entry profile --inputs "$INPUTS" --stock-archive "$STOCK_ZIP" --producer "$LED_ZIP" --init "$INIT_SITE" --aosp "$AOSP" --out "$OUT" --binding "$BINDING" --binding-sha256 "$APPROVED_BINDING_SHA256" --qualification "$QUALIFICATION_REPORT" | tee "$PRIVATE_RUN/site-pack.json"
python3 -B scripts/package_oneli_led_chosen_site.py verify --entry profile --inputs "$INPUTS" --stock-archive "$STOCK_ZIP" --producer "$LED_ZIP" --init "$INIT_SITE" --aosp "$AOSP" --out "$OUT" --binding "$BINDING" --binding-sha256 "$APPROVED_BINDING_SHA256" --qualification "$QUALIFICATION_REPORT" | tee "$PRIVATE_RUN/site-verify.json"
cmp "$PRIVATE_RUN/site-pack.json" "$PRIVATE_RUN/site-verify.json"
sha256sum "$OUT/oneli-v4.PRIVATE.UNSIGNED.img"
```
If PACK_TREE already exists, use a fresh worktree or clean detached checkout of exact SHA. If LED_ZIP missing fetch artifact16903051178 via gh api and hash before use. Both PASS identical reports,20 unchanged/0 additions, independent_unpack/independent_record_validation/independent_libarchive pass, experimental_activation/runtime_validated false. Verify saved actual size/hash against report. Retain tested output and SHA256 durably. Any failure HOLD; no relaxation/overwrite. Actual private assembly and independent local verification not performed here.

## One-run passive timing plan (not live authorization)

D=15+26*site seconds. Historical reporting control O=22.515s is provisional for this kernel. Recent grouped same-kernel return245.692s, conditional on slot8 (223s), normal first ordinary restart and comparable path, gives apparent offset22.692s; **not measured overhead**. Grouped slot8 encompasses sites3..14 and cannot identify site8. Reconstructed bootargs PASS is not live evidence; exclude no site. Illustrative normal centres below, retry centres +15s; both inclusive ±5s:
| Site | Meaning | D s | Historical normal s | Conditional normal s |
|---:|---|---:|---:|---:|
|1|Structure|41|63.515|63.692|
|2|Property whitelist|67|89.515|89.692|
|3|mmi,bootconfig|93|115.515|115.692|
|4|Bootargs string shape|119|141.515|141.692|
|5|Bootargs token syntax|145|167.515|167.692|
|6|Forbidden bootargs prefix|171|193.515|193.692|
|7|linux,stdout-path present|197|219.515|219.692|
|8|Stock console|223|245.515|245.692|
|9|Template console|249|271.515|271.692|
|10|KASLR width|275|297.515|297.692|
|11|RNG length|301|323.515|323.692|
|12|Initrd endpoint shape|327|349.515|349.692|
|13|Initrd range/order|353|375.515|375.692|
|14|Kernel/initrd placement window|379|401.515|401.692|

Slot0=15s (non-CHOSEN incl SELECTED or observation failure), slot15=405s (release/uname failure), neither a site. Root contradiction/unknown/unsafe time may hold. No extra control. For one later coordinator-authorized run: preflight exact saved image, stock A, unchanged partners, recovery readiness and operator cue. Preserve host boot, physical port and endpoint convention; existing passive monotonic host journal, one actual Fastboot departure t0 and first fresh matching stock Android USB arrival t1. Verify completed stock A separately. No strict experimental descriptor observer, no new active probing/monitor change. Elapsed t1-t0, not command-to-ADB. Flag missing event/gap/duplicate/extra generation/unexpected identity/manual recovery: invalid observation. No auto-repeat. Prior60s transfer/450s observation/480s escalation only on Sol-confirmed matching recovery conditions. Absence of gadget/LED expected, not branch evidence.

Offline interpreter (after later valid observation; supply actual integer elapsed ms and explicit endpoint attestation):
```bash
python3 -B scripts/oneli_led_chosen_site_timing.py --elapsed-ms "$ELAPSED_MS" --verified-clean-endpoints
```
Omit flag if observation not clean. Provisional normal site window -> candidate only; retry window -> inconclusive (never report positive site), no-match -> inconclusive; 0/15 non-site; disagreement between hypotheses -> inconclusive. Never nearest-slot or direct site claim. At fixed O minimum normal/retry centre spacing11s, nominal windows disjoint, but unknown branch overhead, syscall latency and watchdog can mimic a normal/retry result. Even if both offsets agree there is no certified calibration or independent reset cause; report [INFERRED] conditional candidate only. No formal site claim without independently justified timing bounds/restart assumptions.

**STOP.** Boot synthetic PASS, actual qualified ordinary ELF retained and schema compatible. Sol approval of binding, local assembly/independent verification and readiness still required. No live trial, extra control, private inputs, kernel build or other agent action.
