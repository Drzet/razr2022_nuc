# USB PTN3222 reset and GPIO7 validation · 13 December 2026

## Inputs and decision

Coordinator f9431096a69879d28a6f4453c5702e28d054dd95: AGENTS, NEXT_TASKS, STATUS (GPIO7 decision), WORKFLOW. USB starting head b83b075a433d418da282d5085a0919a541df25e1. R50 review 9186798746d5cc8c895fca7280a26dd2ee4af20e lines 1–49. R49 producer e9a7ffd3b1218411c50aba01c00b3a393a56c25c:tests/boot-single/round49-summary.json SHA256 2a0ba9558018ec4ca96f73e8780b095c271d95b109a433bba7030c11f2ba0767; reused without editing or rerunning the producer. R48 checker at assigned USB head, parser c35c4249bdd6b6353446f12505a4d2c7e693a5a8:tests/scripts/check-oneli-dtb.py, verified prefix SHA256 26b45adbd1b65c97447b91d02366fdfe4dd1c389ae916bd7b99784eb720b942c. No frozen markers changed.

Kernel comparison 87a3382fb72119e68536469e615ea9bc8d94f3e0. Isolated branch razr/usb-ptn3222-reset commit 145af22a10b050f163cd941d600a2d8e6e294e07, only drivers/phy/phy-nxp-ptn3222.c (41 additions, 16 deletions); blob a9083753756e8c0404ab2881098767fdcff4cc4f, source SHA256 776df3e6b1314e405486f06c29b2c25bbf212cf3c8ad6170c6c6dc4655e2d731. No shared DTS edits in git.

Upstream delta: torvalds/linux e1a93c1918306748a44cba93fdb3acc0cbfc2c68 same driver blob b4ed99d957e87b5e650700cdec29881767306c18, GPL-2.0, generic bulk enable/disable still ignores setter results. Original introduction c9be539e11f0bf1665c03108d3b7881a5d67ae48. Focused upstream commit search “PTN3222 reset” and lore searches for PTN3222 reset/setter errors returned no reusable correction to the Oneli-specific error path; bounded search, not exhaustive. K gpiolib returns int (R50 pins); SPMI setter propagates pinconf write errors. PHY core preserves init_count on failed exit. Existing K SNPS repeater cleanup retains its reference on failed exit, retries before init; no change needed for this software contract. No consumer execution on target.

Vendor pins unchanged: MotorolaMobilityLLC/kernel-devicetree 90fa7be1db5bd47202673d4431408659149a7359 cape-pmic-overlay.dtsi blob 9e01402de38f7d68e4646b4111baf1e8020d567c (no explicit file license header in inspected file), cape-moto-common-overlay-base.dtsi eb038066e6e3196361547c6b44947528775bab85 GPL-2.0-only notice. MotorolaMobilityLLC/kernel-msm 0450c5076a8ec9415a10888c8c183ef6ff5f91b8 repeater-i2c-eusb2.c 08dc35f0eac2d597a402ee25bfc37035035ac638 GPL-2.0-only; vendor setter also ignores errors. No vendor C copied. Diting main unchanged at e6dca265ed0dc253b1ff2880064ba22cd1194d77, patch 0004 blob c8138a6dbcfb0e171a9321115b4615a64b2a081f, board DTS BSD-3-Clause. Comparable active-low default state, not an Oneli hardware validation. Reproduce existing R49 semantic fields, not vendor active-high descriptor. Oneli DTS BSD-3-Clause, SPMI source GPL-2.0-only, PTN source GPL-2.0. Existing schematic transcription and R50 retained. [INFERRED] Owner assumes comparable BUK RST_N protection; simultaneous-off tolerance, actual voltage/rail state and initial pad waveform remain unknown. No new BUK measurement or datasheet required for offline milestone.

## Lifecycle correction

Oneli release error returns primary GPIO errno before delay, ID or tuning access. Abort and exit use a common shutdown: mark not initialized, request assertion, retain existing voltage and enable ownership if it fails, set faulted and log failure. Successful assertion removes 3 V then 1.8 V votes using existing state tracking. Failed cleanup returns its errno on exit/retry; primary init/mode error remains unchanged. Retry first reasserts and completes cleanup before enabling anything again. Failed mode rollback remains faulted. Generic optional GPIO and bulk policy unchanged, including historical ignored setter errors. Acquisition checked as before. No tuning, voltages, timings, ID policy or polarity changes.

Decision within scope: on final devres teardown (handles will be released, no retryable consumer lifetime), log failed shutdown and attempt original ordered rail cleanup even if reset assertion was unsuccessful. Persistent regulator failure can still prevent complete release; log it rather than claim success. This is resource cleanup, not electrical validation or an assurance of safe reset with rails off. Retryable operations deliberately retain votes on assertion failure. The test suite models errors both before and after a possible raw level change.

## Reproduce and validate

Use project commit 63600802027065daad0e9d4a980acb68b30907c5 for corrected workflow and tests, Drzet/linux commit above for an isolated disposable checkout. The full exact checkout, dependency installation, commands, config, filters, schema negative mutations and paths are in [.github/workflows/usb-ptn3222-reset.yml](https://github.com/Drzet/razr2022_nuc/blob/63600802027065daad0e9d4a980acb68b30907c5/.github/workflows/usb-ptn3222-reset.yml). Normal pushes run cheap then arm64; one exact predecessor guarded replay avoids duplicate builds for the diagnostic checker-only fix. GitHub checkout and upload/download actions pinned. Ubuntu 24.04; host GCC 13.3.0; AArch64 GCC 13.3.0; DTC 1.7.0; dtschema 2026.9, jsonschema 4.26.0, pylibfdt 1.7.2.post2, ruamel.yaml 0.19.1 (full pip freeze in artifact). From project root with kernel, parser and producer checked out to their exact refs:
```sh
python3 -m py_compile tests/usb/ptn3222/*.py
python3 tests/usb/ptn3222/test_driver.py kernel evidence/ptn
python3 tests/usb/ptn3222/test_spmi.py kernel evidence/spmi
python3 tests/usb/ptn3222/gpio7_candidate.py prepare kernel evidence
git -C kernel diff --check
```
Prepare checks original DTS Git blob ec18c56899f5a95394b2e9e839b0b2c24314dd14 and the exact unique reset line. It appends the state and inserts two links only. Original DTS SHA256 51ecc5ca232e9487736205d26958a60e713c9264995f0a2c4d2f79c552a45b76; candidate b1fa8f956052cd8f80f039ee59df4f0332c9201095d193baf57a6554c3aa0402; gpio7-candidate.patch db1e3519ac0fd28efb94e2e4922658e40eb047f55bf59996aeec70aa319df415. Boot can run prepare on disposable pinned DTS, inspect patch, apply to its own reviewed integration tree (do not overwrite newer shared DTS blindly), and cherry-pick isolated driver commit. No merge or promotion here.

```sh
cd kernel
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
make O=out defconfig
scripts/config --file out/.config -e I2C -e PHY_NXP_PTN3222
make O=out olddefconfig
grep -Fx CONFIG_PHY_NXP_PTN3222=y out/.config
make O=out -j4 drivers/phy/phy-nxp-ptn3222.o
aarch64-linux-gnu-readelf -h out/drivers/phy/phy-nxp-ptn3222.o
make O=out -j4 CHECK_DTBS=y qcom/sm8475-motorola-oneli.dtb
cd ..
python3 tests/usb/ptn3222/gpio7_candidate.py verify kernel/out/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dtb evidence --parser parser/tests/scripts/check-oneli-dtb.py --summary producer/tests/boot-single/round49-summary.json
```
Follow workflow for dt-doc-validate, dt-validate -m and four focused -l checks against processed-schema.json, and negative DTB copies via fdtput. Corrected checker: python3 tests/usb/ptn3222/check_schema_logs.py evidence. No full Image or modules/modpost; object-only validation as assigned.

## Executed results

[Run 49160803879](https://github.com/Drzet/razr2022_nuc/actions/runs/49160803879), head 7a407f343571248edf77487b8fd9ab5f1a4a375c, kernel above. Cheap job 151228985644 success: 57 production-driver scenarios and 132 SPMI scenarios with ASan/UBSan, original C bodies, mocked GPIO translation, register writes, regulator votes and I²C. SPMI source SHA256 0fd04210ede47db1650c5531b0f287b7f388769eb61a0a238d073e90859a21e9; PTN test SHA256 575b970034ae6982c4bd081d0ff81b1fe1b9ffec2077c9d605b467f75969388b. Both inherited levels, both SPMI subtype layouts, invalid VIN, each mux/config/direction/set write failure; raw logical assertion->0/release->1; acquisition/rail/I²C faults, partial-write errors, primary errno, retry and generic controls. Not actual kernel execution or electricity. Host artifact 16696340448 ZIP SHA256 d3603e7d05c2e89682af9055230a5e6c4ad969715e68a1e7428ea018eafe9226 independently downloaded, SHA256 and ZIP CRC verified.

ARM64 job 151229184815: binding docs pass (empty log), compile object+DTB success, readelf ELF64 AArch64 REL, graph PASS five expected rejections. Build hashes CI-produced:
- object 36829ca3e24ffa6cca29f33a8114c18fa397626b7880abb77524d6658ef7671e
- DTB 4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065
- resolved config 3468ed52d0daad3f77daef305f56cd661e25dbb05da83b4a3c0f6e9fbd4a8d1e (downloaded config also independently hashed).
- readback JSON 9658cfdd0995af6dc9c5f0df4a40acf99181552dfabb37ad438a37aa1d8975fc independently hashed.

Compiled instance: reset-gpios [124,7,1] resolves PM8350C /soc@0/spmi@c400000/pmic@2/gpio@8800; pinctrl-0 [125] resolves its eusb2-reset-n-state; gpio7 normal, power-source=1, drive=2, bias-disable, input-enable, output-enable, no fixed level. Numeric state phandle differs from R49 synthetic 296, exact semantic properties preserved. Repeater /soc@0/geniqup@9c0000/i2c@994000/phy@4f, vdd1v8 /soc@0/rsc@17a00000/regulators-0/smps10 (oneli-s10b-radio-io-usb-dp), vdd3v3 regulators-0/ldo2 (oneli-l2b-usb-dp); HS /soc@0/phy@88e3000 linked to repeater, vdd regulators-0/ldo5 (oneli-l5b-ufs-phy), vdda12 regulators-1/ldo10 (oneli-l10c-ufs-pll). Controller /soc@0/usb@a600000, qcom,sm8450-dwc3 + qcom,snps-dwc3, fixed peripheral/high-speed, usb2-phy only; no role switch. Graph rejects missing link, wrong polarity, forced level, wrong power source, wrong PHY link. No markers added, no ownership conflict. Schema logs for nxp,ptn3222, qcom,pmic-gpio, qcom,snps-eusb2-phy and qcom,snps-dwc3 all empty; all-schema.log also empty (zero emitted diagnostics on this compiled input, not a claim of absence of unrelated defects).

Schema negatives: bad PTN #phy-cells=1 produced “phy@4f (nxp,ptn3222): #phy-cells: 0 was expected”; bad GPIO drive=99 produced PM8350C eusb2-reset-n-state oneOf failure with “99 is not one of [0, 1, 2, 3]”, relevant schema ID present. Initial CI job failure exit 1 was my grep requiring state name and property on one line, while actual diagnostic spans lines. Artifact 16695593502 ZIP SHA256 d85a2363e050c4b64eab62fb32cd943acac9dc4b503c79c340d3afbac4923a29 independently downloaded, SHA256 and ZIP CRC verified; contains logs, config, patch, readback, not object/DTB bytes. Binary object/DTB hashes therefore CI-reported only. Corrected checker SHA256 ec4cc9b8f530deb8fac2eca7428429e3cc904fe7dd9895b26182e0ae87e913f9 passed local replay of archived logs and rejected four diagnostic mutations (missing range rejection, wrong node, empty negative PTN, positive error). Corrected commit 63600802027065daad0e9d4a980acb68b30907c5 changes only workflow and checker.

[Run 49161360976](https://github.com/Drzet/razr2022_nuc/actions/runs/49161360976) success, job 151230782429, exact predecessor and unchanged build inputs verified; artifact downloaded from prior run, 13 evidence hashes matched, checker hash matched, “USB_RESET_ARM64_INSTANCE_PASS: four positive schemas, two expected rejections”; all-schema diagnostics 0. Cheap/arm64 skipped intentionally on this one replay, no duplicate build. The original compile and host evidence remains at first run. No false claim that failed original workflow succeeded.

## Remaining scope

Offline milestone complete. Boot owns DTS application and combined validation; no approval to alter shared DTS directly, firmware retrieval, actual device or packaged image. No BUK electrical qualification, waveform, reset success on hardware, binding or enumeration proved. The owner's GPIO7 assumption does not clear native boot/recovery hold. Stop at coordinator review.
