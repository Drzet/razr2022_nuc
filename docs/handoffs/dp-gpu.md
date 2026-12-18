# GPU1: isolated A730v3 acceleration variant on working CPU DisplayPort base

**Queue:** Drzet/razr2022_nuc main `d37fbcba`, 18 December 2026, `docs/NEXT_TASKS.md`. **Owner:** GPU1. **CPU display reference:** [Drzet/linux ace8dc04c05158935aa8ee2071760acdface9289](https://github.com/Drzet/linux/commit/ace8dc04c05158935aa8ee2071760acdface9289), Boot [run 50183692555](https://github.com/Drzet/razr2022_nuc/actions/runs/50183692555). **GPU kernel branch:** [razr/oneli-dp-gpu@09e6b526cda4e79ebdaf9dac7b2acded9eab841f](https://github.com/Drzet/linux/commit/09e6b526cda4e79ebdaf9dac7b2acded9eab841f), direct descendent of the integrated base. **GPU project branch:** `razr/oneli-dp-gpu`, never merged into main. The original 17 December source-only audit is preserved in project commit [56b4737](https://github.com/Drzet/razr2022_nuc/commit/56b4737ab9affe757624f2d83e6226a50a1be1ba).

## Hardware findings and scope

[Coordinator review](https://github.com/Drzet/razr2022_nuc/blob/d37fbcba/docs/DP_REVIEW_2026-12-18.md) accepts **reported physical 1280×720 colour bars** over USB-C DisplayPort using the same dock with two HDMI monitors. The ASUS PG278QR yielded HBR2 x2 and a 256-byte EDID. A new detect recovered advertised 1080p/1440p entries; there is **no observed higher-mode visible picture**. Reported USB2 host/Ethernet worked only after UCSI reload. These are Claude's handset observations, **not** GPU test outcomes, and the tested 720p kernel used a dirty image with a manually substituted SM8475 UBWC module. GPU enablement was not part of those results. CPU output remains the recovery reference.

## Kernel changes and boundaries

Exactly two previously validated minimal GPU changes replayed onto **this precise integrated display base**:

1. [3cbda955](https://github.com/Drzet/linux/commit/3cbda9555cd9e1707b4023887dd0f75facabe922): recognise A730v3 chip ID `0x07030002` with A730v2 `0x07030001` in the common A730 Adreno catalog. Provenance: accepted original `4955f07a94ea3c51e423e34d819ac3f76f1c9d37`.
2. [2ab9ac80](https://github.com/Drzet/linux/commit/2ab9ac80432f2aa146618db873f27018c391f6d7): propagate `a6xx_gmu_pwrlevels_probe` errors and add matching runtime-PM failure unwind. Provenance: accepted original `3baaec593ae7c701e95e0c3df2d56c33d3aed4f3`.
3. [09e6b526](https://github.com/Drzet/linux/commit/09e6b526cda4e79ebdaf9dac7b2acded9eab841f): isolated scoped kernel workflow; no additional production driver edits.

No DT/SOC/USB/display/KMS changes in that kernel series. **The built-in source `sm8475.dtsi` keeps the GPU disabled by default**, so the proven CPU-only candidate is not altered by integrating the GPU source fixes alone. No blind GMU frequency scaling, guessed CX-floor RPMh votes or unreviewed HFI bandwidth mapping. The old crosswalk already exactly verifies 12 stock HFI DDR values but not an OPP-to-bus-index contract, and six CX floors differ from GX. Previous firmware result requires signed `a730_zap.mdt` and `a730_zap.b01` with secure acceptance untested.

Boot-consumable **opt-in only** DTS fragment: [tools/dp-gpu/oneli-gpu-enable.dtsi](../../tools/dp-gpu/oneli-gpu-enable.dtsi). It turns `&gpu` on and sets `&gpu_zap_shader` firmware-name to `qcom/oneli/a730_zap.mdt`. All original SoC clocks, stream IDs, GX OPPs, SMMU and GMU definitions are untouched. Boot alone owns inclusion in a separately named experimental board DTB, not the known-working release. No Motorola firmware blobs redistributed.

## SMMU, power, firmware and failure isolation

Exact `sm8450.dtsi` node `adreno_smmu: iommu@3da0000`: MMIO 0x03da0000 length 0x40000; clocks `gmu` (GPU_CC_CX_GMU_CLK), `hub` (GPU_CC_HUB_CX_INT_CLK), `hlos` (GPU_CC_HLOS1_VOTE_GPU_SMMU_CLK), `bus` (GCC_GPU_MEMNOC_GFX_CLK), `iface` (GCC_GPU_SNOC_DVM_GFX_CLK), `ahb` (GPU_CC_AHB_CLK); domain GPU_CX_GDSC. GMU consumes GX/CX domains and SMMU stream 5; GPU consumes streams 0 and 1. Probe-time `-110` was reported in an external SM8475 diting project, **not established as an oneli GPU hardware result**. It cannot distinguish a missing CX provider/clock from inaccessible registers without complete timestamped logs.

On a separately authorised test, collect GPUCC/CX and clock enable/probe logs, `devices_deferred`, SMMU MMIO and context/fault records, GMU boot/HFI timeouts, shader/ZAP SCM errors and exact `/dev/dri/renderD*` ownership. Do not disable IOMMU, force VBUS/rails/clocks or mask timeouts. Shader firmware presence != secure authentication. Match all firmware paths and modules to exact kernel release. CPU DP pattern remains available if GPU fails.

## Mesa EGL/GLES2 workload

[tools/dp-gpu/gpu-egl-smoke.py](../../tools/dp-gpu/gpu-egl-smoke.py) uses Python3 stdlib ctypes to load Mesa `libEGL.so.1` and `libGLESv2.so.2` dynamically. It lists actual character render nodes, creates a surfaceless EGL ES2 pbuffer, checks GL vendor/version/renderer and executes alternating red/green GPU `glClear` and `glReadPixels` comparisons over 600 frames by default (configurable `--frames`). It emits one machine-readable JSON record. **Not included in the current BusyBox RAM toolkit:** consumers must supply Python3 plus ARM64 Mesa EGL/GLES runtime libraries and relevant DRI driver/firmware. Run `python3 gpu-egl-smoke.py --selftest` without a device first; then `python3 gpu-egl-smoke.py --frames 600` on a release-matched kernel.

Exit 0 = readback passed with a non-software renderer string **(hardware candidate, still requiring correlated DRM driver proof)**; 2 = GL readback works but renderer explicitly identifies llvmpipe/softpipe/swrast/lavapipe/etc **(software fallback, not GPU success)**; 3 = EGL/GL failure; 4 = no render device; 5 = pixel mismatch. A GPU render node by itself is not evidence of hardware rendering; the visible DP screen and crash recovery are separate evidence. Deferred Vulkan and VPU as assigned.

## Qualification and packaging

[GitHub Actions run 50221726178](https://github.com/Drzet/razr2022_nuc/actions/runs/50221726178), kernel **09e6b526**, project workflow `.github/workflows/dp-gpu.yml`, based on the accepted Boot producer archive **17178034145** with ZIP SHA256 `4ae367677196b6c374745fbf090b5b6769e6cd33c9bb448fd0f25f525416cb01`. Gates: source ancestry, scoped diff, Python parse and mocked classifier/selftest; actual pinned config, AArch64 catalog/GMU objects; opt-in fragment compiled into a disposable DTS copy, keeping source DTS unchanged and asserting signed ZAP path; then full ARM64 Image/modules/ordinary modpost/module installation and retained artefact hashes. **Run in progress at handoff drafting; final CI state and artifact identities must be appended following job completion.** All real hardware GPU operations are excluded from this offline assignment.

## Boot integration order

1. Keep the existing CPU display release and its complete package unchanged, including corrected UBWC, AXI and dependent modules.
2. Review the exact two GPU changes against Boot's next corrected reference and copy/cherry-pick only if absent. Use the standalone DTS fragment to construct a distinct acceleration-variant DTB, never silently replace the CPU image.
3. Supply reviewed signed A730 SQE/GMU/ZAP firmware in the release's explicit `/lib/firmware` search path; verify exact file digest, `a730_zap.mdt` plus `a730_zap.b01`, and release-specific module closure. No unverified file-path aliases.
4. CPU display link first; then GPU SMMU/provider and native render-node; then signed shader/GMU/HFI; then run Mesa EGL smoke. Require actual GL driver identification, sustained visible output and recovery to the CPU pattern. No USB3, VPU, Vulkan or internal-panel dependency.
