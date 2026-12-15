# Boot 7 · Private descriptor-image selector runner · offline synthetic PASS

15 December 2026. Sol direct assignment, pinned main 1e42c0bca5cdaa0c6565356c4ff892c8ff634239; AGENTS and NEXT_TASKS read. Queue still describes prior Userspace work. Isolated branch from [accepted descriptor packaging handoff ed809689](https://github.com/Drzet/razr2022_nuc/blob/ed809689ef7336ef8e9d425b586ecc4cd8c67f92/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). No cat5 access, private input access, handset/USB, monitor edits or physical boot. **Runner ready for local AUDIT; full-context replay HOLD absent actual capture.**

## Runnable delivery

Tested commit 63c88e1e7cca188eade1ef78b23a66b7d5588a84. [Python runner](https://github.com/Drzet/razr2022_nuc/blob/63c88e1e7cca188eade1ef78b23a66b7d5588a84/scripts/run_oneli_descriptor_selector.py) blob4171b1af98cc3b7e6acce74d8c5eeedda67286a4; [host C probe](https://github.com/Drzet/razr2022_nuc/blob/63c88e1e7cca188eade1ef78b23a66b7d5588a84/tests/boot-single/descriptor_selector_probe.c); [synthetic tests](https://github.com/Drzet/razr2022_nuc/blob/63c88e1e7cca188eade1ef78b23a66b7d5588a84/tests/boot-single/descriptor_selector_test.py). Reuses prior host site_probe.c and actual production header, not a reimplemented selector. Exact kernel 781ee925acaecb234447a2cf9dbe676c7a460f1f, release 7.3.0-rc6-g781ee925acae, header blob418e263cca5ea7a771d9460019ed345f00bcb422, status blobda76e43dd7ae4ba3f929ccd76fbada47a1bcb23d; libfdt from same commit and fdt_check.c from dtc2d10aa2afe35527728db30b35ec491ecb6959e5c, same established CI recipe. Reads local Git objects with replacements/lazy fetch/network disabled. Compile host only, no kernel rebuild. Front-end model explicitly mirrors production oneli-fdt-test.c and map_kernel.c; exact adapt/valid_tree/retire_seeds executed on local memory only. No output FDT persisted; source re-read unchanged; private ephemeral copies deleted on normal exit. Sanitized diagnostics only. Host replay is not execution of ARM64 PI wrapper or proof of real physical memory backing.

From exact tested checkout root on cat5, set owner-local variables FDT (saved fdt.dtb), FDT_SHA256 (expected digest from saved capture record; if unavailable calculate locally, which identifies bytes but does not establish original provenance), DISCARD_ZIP (retained producer16839196024 ZIP), VENDOR_BOOT (exact pinned stock vendor_boot.img), KERNEL_TREE (local Git tree containing kernel commit), DTC_TREE (local Git tree containing dtc commit). No actual paths inferred. Existing Python3, GCC, Git, liblz4.so.1 and libarchive.so.13 required; local sources and retained ZIP must already be available. The script does not fetch. IMAGE is the exact owner-provided file; sibling manifest.json default, override --manifest only with actual sibling-equivalent saved manifest.

```sh
IMAGE=/home/zet/oneli/Razr-2022-20261213/descriptor-trial-private-k7v8pu1m/oneli-chosen-discard-descriptor/oneli-v4.PRIVATE.UNSIGNED.img
python3 -B scripts/run_oneli_descriptor_selector.py audit --fdt "$FDT" --fdt-sha256 "$FDT_SHA256" --image "$IMAGE" --producer "$DISCARD_ZIP" --vendor-boot "$VENDOR_BOOT" --kernel-tree "$KERNEL_TREE" --dtc-tree "$DTC_TREE"
```

Audit extracts actual header cmdline (raw field checked, bytes/length only in output), exact generic compressed bytes/length and expanded archive, native template and fixed linked layout. Verifies supplied 37527552 byte image hash 57ce10b1616585bceece69ea57177cb381e1c1e61bada2418d3b53cc3e66fe21, full manifest output and accepted inputs, kernel/producer/config/DTB, actual init and three exact modules, 25 archive records, independent libarchive, unchanged pinned vendor PLATFORM fragment. Exact saved FDT structure, digest, native identity, chosen metadata shape/keys and bootargs grammar checked using production source, saved initrd length derived only from its own property. Compares raw header cmdline with saved bootargs without disclosing either. Audit returns AUDIT_ONLY, selector null. Private actual lengths/header contents not observed here; no inference from padded file length.

## Required capture, not fabricated placement

Image fixes kernel bytes, embedded template, generic initrd, fixed header args; producer System.map and config fix linked _end-_text 37748736, output capacity262128, scratch262144, 4 KiB source rounding, CMA alignment2097152 and configured PA bits52. Production effective PA limit comes from min(CPU MMFR0 PARange, configured bits), not host CPU. At selector entry physical _text, x0 and loaded initrd interval and actual /chosen/bootargs are not fixed by v4 layout. Mapped end is derived by exact map_fdt formula from those captured inputs. Stock saved FDT alone cannot supply exact descriptor context. No reuse of stock initrd addresses, no placement guesses and no edits to saved FDT. Actual late kernel cmdline/firmware effects not established by pre-selector replay; pinned empty CONFIG_CMDLINE, no FORCE and disabled BOOT_CONFIG verified.

Replay requires genuine pre-selector entry capture for THIS image and complete actual loaded initrd byte dump from same context; if saved FDT is stock, pass a separate captured --entry-fdt (saved original still audited; result explicitly identifies if entry differs). No evidence that such capture exists; do not obtain it through unapproved live work. Context JSON exact keys, strings for digests and hex 64-bit fields, no extra/duplicate keys. Placeholder schema below is NOT a valid capture and must never be populated by estimates:

```json
{
  "schema": "oneli-descriptor-entry-capture-v1",
  "capture_kind": "actual-pre-selector-entry",
  "capture_reference": "local reference to genuine same-image bootloader/entry trace",
  "image_sha256": "<exact descriptor image SHA256>",
  "entry_fdt_sha256": "<SHA256 of actual x0 FDT bytes>",
  "loaded_kernel_sha256": "<measured original loaded Image SHA256>",
  "loaded_initrd_sha256": "<SHA256 of full captured initrd>",
  "selector_bootargs_sha256": "<SHA256 of raw chosen bootargs property including NUL>",
  "kernel_text_pa": "<0x hex physical _text>",
  "fdt_x0_pa": "<0x hex entry x0>",
  "id_aa64mmfr0_el1": "<0x hex actual CPU register>",
  "initrd_start_pa": "<0x hex captured start>",
  "initrd_end_pa": "<0x hex captured exclusive end>"
}
```

```sh
python3 -B scripts/run_oneli_descriptor_selector.py replay --fdt "$FDT" --fdt-sha256 "$FDT_SHA256" --image "$IMAGE" --producer "$DISCARD_ZIP" --vendor-boot "$VENDOR_BOOT" --kernel-tree "$KERNEL_TREE" --dtc-tree "$DTC_TREE" --context "$ENTRY_CAPTURE_JSON" --loaded-initrd "$LOADED_INITRD"
```

If needed append --entry-fdt "$ENTRY_FDT" to that command. Validates capture identity, raw FDT property hash, actual captured initrd length==exclusive end-start==chosen span, exact vendor then generic bytes once each, zero inter-fragment padding, optional zero tail or checksum-valid Linux bootconfig trailer; otherwise HOLD. This restrictive composition gate is a deliberate fail-closed check, not a claim about actual Motorola loader layout. Capture provenance is owner-attested, consistency checked but not cryptographically authenticated; no guessed trace or substituted stock capture. Output status/valid/reason/site numeric and names, selected length only. Exit0 audit or SELECTED replay; exit2 input/context/compile HOLD; exit3 complete nonselected host replay. Even SELECTED does not validate physical boot, USB, mapping backing, reset or final live args.

## Evidence

[Run49529594090](https://github.com/Drzet/razr2022_nuc/actions/runs/49529594090), job152490165376 SUCCESS, independently read logs. Text-only artifact [16872543697](https://github.com/Drzet/razr2022_nuc/actions/runs/49529594090/artifacts/16872543697), API digest b884f65cd19dc527bf90b9a88a89520e659f954e6d1e5c7b0aeda6fa9cf725a7, 1896 bytes; artifact bytes not downloaded/rehash. Actual retained producer identity/config/linked geometry PASS; full synthetic image/header/manifest/archive PASS with inert substituted fixture init/modules (production pins tested separately by packaging suite; actual enabled image not read); six manifest/image tamper rejects PASS; 11 selector fixtures each normal and ASan/UBSan agree (22 executions): SELECTED1/1/0/0, identity4/1/0/0, DDR9/1/3/0, unknown key6/1/0/2, forbidden args6/1/0/6, memory5/1/0/0, reservation8/1/0/0, in-image/unaligned/truncated-map BOUNDS2/0/0/0, carveout PLACEMENT7/1/0/0. Source unchanged. Twenty capture/input rejects PASS including wrong image/kernel/FDT/initrd/args, stock extent, fabricated declaration, mismatched fragments, duplicate JSON, FIFO. Initial run49529360697 passed earlier scope; intermediate run49529543217 superseded. No new production kernel build, actual private image assembly or actual FDT access. All synthetic fixture addresses explicitly invented and never used by production CLI. Main and branch rechecked unchanged before delivery. Preserve prior packaging and monitor. STOP. Sol owns capture availability and local execution.
