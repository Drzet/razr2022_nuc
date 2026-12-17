# Boot 8 · integrated external DisplayPort kernel — 17 December 2026

**Integrated source committed; qualification CI running. No final bootable producer acceptance yet.** Queue main `f0683bb665ca80787ed3927d25eec48e5e459893`; project and kernel branch `razr/oneli-dp-boot`. This updates the earlier transport-only checkpoint below.

## Integrated source

- [Kernel `ace8dc04c05158935aa8ee2071760acdface9289`](https://github.com/Drzet/linux/commit/ace8dc04c05158935aa8ee2071760acdface9289). Ordered new commits from transport `ffdf9425d3e69655b27301d7c5e36c203c94cc2a`: `ae6a321f2933f8cb3554d64012a7f65d7bce1b29` exact Display fragment; `0b944aa15ab1f94524837cf06452f704002a7cd2` board composition; `ace8dc04c05158935aa8ee2071760acdface9289` combined incremental configuration. Readback verified archived Display original Git blob `2378fc75bfd46fa1ef6fe4cd791e3feb834e643c`, board `1c7b026e1ff6d1406328b7cb4f447987b0ca2ee9` and config `e513419cc74a98b6163a3d73061e118231e56e2a`.
- [Display delivery](https://github.com/Drzet/razr2022_nuc/blob/3a2b3af6baedbe2de2be9bbda54438a4db03fe5d/docs/handoffs/dp-display.md) tested project `30b3d90c801000b49b61f17dc60c430c28f6ffe3`, CI 50069560057, artifact 17122883477. Board includes transport then Display, each once. No new generic driver changes. QMP/display supplies, clocks, MDSS/DPU/DP0 enabled as qualified; display IOMMU retained, GPU/GMU/GPUCC/adreno SMMU and both DSI stacks disabled, two-lane first-video limit, USB2 data and role switch retained.
- [AUX delivery](https://github.com/Drzet/razr2022_nuc/blob/ef28269fa47d0fb795a007361fe62fff2c9a777a/docs/handoffs/dp-aux.md) now qualified through host/schema and ARM64 modpost; follow-up kernel `a8d159a2` is workflow-only. Already imported source bytes remain identical; no duplicate import or build of the isolated producer. USB remains at qualified `3a3ee2b3`.

## Independent pre-CI checks

Downloaded retained producer 17033697085 and independently confirmed ZIP SHA-256 `1a5213640604018e86a851ca18a2ce5a4657320124105ace8e1e6accf9c9ad86` and actual `kernel.config` SHA-256 `f53a66c9e099f74f0286ad875a15fc0863803fe75d0f6a4a3c3a8c5986098710`. Uses exact accepted configuration as baseline, not generic defconfig. The combined profile changes localversion to `-dpdiag` for distinct identity, preserving automatic SCM suffix; actual release not claimed until CI output. USB and Display fragment hashes from handoffs independently matched.

Downloaded Display artifact 17122883477 independently; ZIP SHA-256 `375175be61ae3a625567ba09b5d94470236dbdc89843e9b472371dc393af2426` matched. Re-ran the compiled Display DTB checker: 1 positive + 8 negative passed. New integrated transport checker on that same producer DTB: 1 positive + 6 negative passed (AUX polarity, shared L2B, PTN reset provider, TLMM reservations, PS5169 voltage, default USB role). This is prior-compiled-DTB fixture evidence, not a claim about a new integrated DTB. Both producer checks and new checker run against the actual integrated DTB in CI.

## Combined qualification

[Scoped CI workflow commit `0c6d0fdf6d04c06213d336643e0ed3a7d3f0c0c0`](https://github.com/Drzet/razr2022_nuc/commit/0c6d0fdf6d04c06213d336643e0ed3a7d3f0c0c0). Local YAML and embedded Bash syntax passed before push. [Run 50183692555](https://github.com/Drzet/razr2022_nuc/actions/runs/50183692555), job 154762902163, scheduled and in progress when this snapshot was recorded. Cheap resolved-config, schema, actual graph and AUX host checks gate one full ARM64 Image/modules build and module dependency/vermagic verification. No repository settings change, no speculative retries. Producer/evidence will be retained only after checks; CI outputs not yet available.

Userspace base consumer CI 50006979552 succeeded with retained artifact 17092613725 at `dfb3d469f4194dca5e81a315d6b8bd0641422d72`; provisional interface at [dp-userspace-contract.md](https://github.com/Drzet/razr2022_nuc/blob/dfb3d469f4194dca5e81a315d6b8bd0641422d72/docs/handoffs/dp-userspace-contract.md). Not the final integrated-release contract. Final identity awaits the verified output release and matching module set; existing diagnostics remain untouched. No hardware operation, private input access, new assembled handset image, or main promotion.

---

## Historical staged transport checkpoint (superseded source status)


**PASS — staged source and host checks only. Full external-display candidate remains blocked on absent Display producer and unqualified Userspace contract.** Assignment main `f0683bb665ca80787ed3927d25eec48e5e459893`, unchanged at readback. Both assigned branches `razr/oneli-dp-boot` created from the specified starting points. No main edit, handset operation, image production, or change to previously successful artifacts.

## Executed integration

Kernel branch [ffdf9425d3e69655b27301d7c5e36c203c94cc2a](https://github.com/Drzet/linux/commit/ffdf9425d3e69655b27301d7c5e36c203c94cc2a). Fast-forwarded from c16cf8c8 to USB producer 3a3ee2b3a32417240d3837ad735230c6da3c6f72, preserving all seven original USB commits. The two producer compare results have disjoint functional file paths. Imported the exact AUX binding, driver, and two host/schema tests from fd9985744147631f1d2f12395f4d0e0f1512b645 in four commits: 04f12198cc874b39f67ac6b1ba61f74d09a90e5e, 1082e8861d7d185463b04f9135ffe71b26d76494, dd8ec5ab6568bf5cbb75ab248e3da9bf63b29f13, 0dbc7795a53f9d28ac9136d02436c299287439d9. Omitted the producer-specific CI workflow; its own branch retains that evidence. All six USB functional paths and four copied AUX paths independently read back with identical Git blob IDs. No new driver adaptation.

Staged the Boot-owned [combined USB/AUX transport fragment](https://github.com/Drzet/linux/blob/ffdf9425d3e69655b27301d7c5e36c203c94cc2a/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli-dp-transport.dtsi), exact producer content plus staging header. SHA256 d79ffab01a1ad74e2e3f5aeffa7c43c983ca23b82505b42e6e35fe43dbeabf74; Git blob 0ce4a66ba6a47341bc8183ad7d5c0051c3150591. **Not included in the board DTS** pending Display; frozen board DTS was independently confirmed byte-identical. This avoids activating a partial topology and losing the existing USB path.

## Executed tests

- AUX production-host harness on exact fd998574 driver and test, local Debian GCC 14.2.0, Python 3.12.16, UBSan: `GPIO_SBU_PRODUCTION_HOST_PASS 12 cases, 308 assertions`. Powered flip ordering, property-absent case, detach/removal and eight failure injections passed. Source SHA256 230905e5c8a9a795a1898dfc080c2459584f3f0fa329f7dad1610f7b341bb6f6; test SHA256 acb171a06443beca7e7dacaef6b250395aab422f1c52434b88dadebc838531ec. This closes the AUX delivery's previously missing host execution only, not ARM64 or schema qualification.
- New [source graph checker](../../tests/dp/boot/check_transport_source.py) (project commit fc9d541f2ff26c7e320f24a2e4ea50c1eb56dc9d; SHA256 896982cdba187d992fb173945470ecb3d0472a92bf807e420917b576427e484e) ran against exact frozen board, SM8450, SM8475 includes and staged transport. `TRANSPORT_SOURCE_PASS 1 positive, 6 negative fixtures`; rejected reversed AUX polarity, broken reciprocal link, duplicate orientation owner, USB speed drift, PS5169 VIO mismatch and new VBUS policy. Source-level check, not dtc or schema. Source references, inherited reciprocal DP0/QMP link, GPIOs 2/19/71/91, PM8350C reset pin 7, shared L2B, TLMM reserved ranges, I2C18 pins 68/69 and HS-only DWC3 constraints checked. The real combined graph and pinmux need compiled-DTB validation.
- USB host/object/schema evidence retained unchanged at producer project [887d16d2](https://github.com/Drzet/razr2022_nuc/blob/887d16d241aba1a3ccb386843d910448217cfb8b/docs/handoffs/dp-usb.md) [CI 50007026603](https://github.com/Drzet/razr2022_nuc/actions/runs/50007026603), artifacts 17093971924/17094321079. Prior [AUX handoff](https://github.com/Drzet/razr2022_nuc/blob/42776682c3979d66718be0a5a2b35c629b075cef/docs/handoffs/dp-aux.md) identifies fork-wide CI suspension; no speculative workflow trigger changes. Local dtc and ARM64 GCC are absent.

## Integration inventory and open gates

Connector port 0 is the reciprocal DWC3 HS path; port 1 PS5169 through QMP out; port 2 independent powered SBU mux. No PS5169 AUX or FSA4480. Inherited DP0–QMP reciprocal link already exists, but QMP/DISPCC/MDSS/DP0 require Display's provider/rail and component-binding contract. TLMM91 is GLINK's sole orientation GPIO; L2B keeps its existing PTN vote and supplies AUX; S10B/L8C power PS5169. The actual rail tolerances and installed SBU population remain [INFERRED] and unmeasured.

Kconfig inventory checked against integrated source: GLINK requires RPMSG, TYPEC, DRM, NET, OF and selects PDR helpers/DRM HPD bridge. PD mapper requires NET/QRTR and selects QMI/PDR; ADSP PAS requires SMEM and compatible GLINK/SMEM and remoteproc dependencies. GPIO-SBU and PS5169 must bind before initial Alt Mode callbacks; QMP combo requires compatible TYPEC/DRM settings. DPU selects MDSS/KMS; DP requires DRM_MSM/KMS. Display must resolve actual enablement and module choices, and final config resolution/module dependency evidence remains an integrated-build gate. Preserve hardware-independent CPU scanout; do not require GPU or internal DSI. Actual ADSP firmware availability and runtime probe order unverified. USB HPD IRQ/early replay limitations remain as stated by USB producer.

Archive/replay evidence remains [the native shell readiness handoff](https://github.com/Drzet/razr2022_nuc/blob/481fb733eaebc507cf0762f3e8f196f564f05341/docs/handoffs/2026-12-16-boot-native-shell-readiness.md); prior 4–128 MiB model samples do not establish the new candidate's actual span or loader capacity. No final size, release or artifact identity is assigned without final compiled inputs. Preserve producer 17033697085, consumer 17037911594 and the owner's successful diagnostics and native shell.

## Concrete blockers at readback

1. Display branch `razr/oneli-dp-display` returns GitHub 422 on both repositories (no commit found); no Display fragment, final module/config contract or qualification evidence. It is not appropriate to fabricate QMP/display supplies or claim a complete graph.
2. Userspace branch `dfb3d469f4194dca5e81a315d6b8bd0641422d72` exists but canonical handoff returns 404. No qualified toolkit inventory or actual archive length to bind.
3. Need integrated source build and compiled schema evidence once Display arrives. Existing project-repo USB workflow proves one available CI route, while the kernel fork is suspended; no new full build or workflow was initiated for this partial source checkpoint.

No final candidate, artifact or hardware trial is claimed. Next integration begins from ffdf9425, not the original base, after the two producer contracts are delivered. Existing branch history and tested inputs are preserved.
