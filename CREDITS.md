# Where things come from

Every patch names its origin in its own head. Authors stay as they were. This list is the overview.

**This repository has no licence of its own yet, the owner has to choose one.** Files with an `SPDX-License-Identifier` line carry that licence: kernel work GPL-2.0-only, some parts GPL-3.0-or-later, BSD or LGPL. Patches keep the licence of the code they change.

## Kernel patches in the installed kernel

| From | Authors | What |
|---|---|---|
| [royka1/linux-diting](https://github.com/royka1/linux-diting), [diting-ubuntu](https://github.com/royka1/diting-ubuntu), also by way of [n3o4po11o/diting-debian](https://github.com/n3o4po11o/diting-debian) | royka1, and the authors named in each patch: yzddmr6, "yp", "f" | decoder, C-PHY cameras, CPU speeds, PCIe, graphics recovery, temperature alarm, early DSP messages |
| [denialwm/linux-perpetua](https://github.com/denialwm/linux-perpetua) | Simayon, Martin Farias | parts of the outer and inner display, loudspeakers' bus |
| [aaronsb/sm-x800-linux](https://github.com/aaronsb/sm-x800-linux) | Aaron Bockelie | camera clocks and camera support |
| [armada-os/armada](https://github.com/armada-os/armada) | gennro, "Armada" | graphics controller's lost answers |
| [wrobelda/linux](https://github.com/wrobelda/linux) | Dawid Wróbel | QSEECOM |
| [yzddmr6/linux-sm8450-liuqin](https://github.com/yzddmr6/linux-sm8450-liuqin) | yzddmr6, reisa | loader for the secure application, fingerprint control |
| [samcday/linux](https://github.com/samcday/linux) | Sam Day | QSEECOM memory |
| Linux mailing lists | Esteban Urrutia, Vikash Garodia, Mohit Sharma, Ajay Kumar Nandam, yzddMr6, Hongyan Xu, Abel Vesa, Marek Szyprowski, Vsevolod Nevorotov | clocks, decoder, DSP sound, DMA |
| Motorola: [kernel-devicetree](https://github.com/MotorolaMobilityLLC/kernel-devicetree), [kernel-display-devicetree](https://github.com/MotorolaMobilityLLC/kernel-display-devicetree), [motorola-kernel-modules](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules) | Motorola Mobility | facts about the board, panel start sequences |

All others are written for this phone, by Claude and Drzet.

**Without an author line in the file:** `iris/0002` to `0005` (after royka1), `cover-display/0001` (part by Simayon), `cover-touch/0001` and `0002`, `inner-display/0001` to `0005` (`0005` after Simayon), `inner-touch/0001` and `0002`, `audio/0001` and `0002`, `sound/0002` to `0004` and `0007`. Their text says what is taken from where. The clean kernel branch names royka1 for `iris/0002` and `0005` Simayon for `inner-display/0005`, and Vsevolod Nevorotov for `cover-touch/0002`, which is the same as upstream `f7d9c8c1bd77`.

## CTL cleanup provenance review

The installed command-mode cleanup adaptation written with Claude follows [030e3f15a7d6](https://github.com/nexphone-qcm6490/android_kernel_qcom_sm8350-modules/commit/030e3f15a7d6fbeeef9c7dabd1ceec3d5459011f), Veera Sundaram Sankaran's GPL-2.0-only downstream change I7f21ef46178ce3943ee85abdf29f7cdef93d7c52. [Xi Zhang's v2 series](https://lore.kernel.org/dri-devel/20261026-msm-dpu-res-clean-v2-3-3d864435186e@gmail.com/) already proposes overlapping cleanup; it is not ours to resubmit. The source review and host test in `tools/native-shell/optional/upstream-ctl-review` are by upstream with OpenAI assistance, GPL-2.0-or-later. No copied external patch or correspondence.

## Optional flip battery driver

`flip` wrote the GPL-2.0-only implementation in `tools/native-shell/optional/flip-battery`. Policy and wiring references are [Motorola’s power drivers](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/tree/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power) and [Oneli overlay](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-common-overlay.dtsi). Register and timing references are SG Micro SGM41516D Rev A.2 and Texas Instruments BQ27426 SLUUBB0. No vendor code or firmware bundled.

## Optional Oneli watchdog

`flip` adapted [Hrishabh Rajput’s upstream driver](https://lkml.iu.edu/2511.1/10792.html) from [gunyah_wdt.c at margay3](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/watchdog/gunyah_wdt.c) for the [Oneli-only external trial](tools/native-shell/optional/flip-watchdog/README.md). Copyright Qualcomm Technologies, Inc. and/or its subsidiaries. GPL-2.0-only.

## Kernel base, `6ae44419` in Drzet/linux

All 100 commits carry the name Drzet. These are by others:

| Commits | Author |
|---|---|
| `c2e4e1dc` | Sushmit Singh Rathore |
| `541a69a0` | Esteban Urrutia, PS5169 driver |
| `b3052e29` | Joonhoe Kim |
| `e228cf4b`, `cd1fcd6c`, `70e6574a`, `d502fef8` | Simayon, linux-perpetua |

## Optional upstream FDT loader (emulator only)

`tools/native-shell/optional/upstream-fdt-loader` is `upstream`'s GPL-2.0-or-later standalone ARM64 QEMU proof. It retains unchanged [Drzet/linux's adapter headers](https://github.com/Drzet/linux/tree/oneli/margay3/arch/arm64/kernel/pi) (GPL-2.0-or-later) and public [dtc v1.7.2 libfdt](https://github.com/dgibson/dtc/tree/2d10aa2afe35527728db30b35ec491ecb6959e5c/libfdt) (GPL-2.0-or-later OR BSD-2-Clause), with original notices. Independent source harness and synthetic test fixture only. No Motorola files, firmware or binaries included.

## Programs

| Part | From | Licence |
|---|---|---|
| Decoder bridge, `tools/oneli-video` | [sky1-linux/libva-v4l2-stateful](https://github.com/sky1-linux/libva-v4l2-stateful), patches 0001 and 0002 by royka1 | MIT |
| Camera package, `tools/oneli-camera` | [libcamera](https://libcamera.org) from Debian, patch 0002 by Robert Mader | LGPL-2.1-or-later |
| KWin package, `tools/kwin` | [KWin](https://github.com/KDE/kwin) from Debian, patch by Sebastian Müller | GPL-2.0-or-later |
| Fingerprint, `tools/fingerprint` | [Andy1210/OpenDuo](https://github.com/Andy1210/OpenDuo) | GPL-3.0-or-later |
| Fingerprint, connection to the secure side | [quic/quic-teec](https://github.com/quic/quic-teec) | BSD-3-Clause |
| Fingerprint test | [yzddmr6/xiaomipad-6pro-mainline](https://github.com/yzddmr6/xiaomipad-6pro-mainline) | see there |
| Start image | BusyBox, Dropbear | GPL-2.0, MIT style |

Read but not copied: [fotlim/xiaomi-thor-mainline](https://github.com/fotlim/xiaomi-thor-mainline), it has no licence.

Firmware of Motorola and Qualcomm is not part of this repository.

## Memory speed on demand

`tools/native-shell/optional/margay5` `0017` to `0019` are taken over from [liuqin-nixos](https://github.com/Seeker0472/liuqin-nixos) `ed3f04c` by Seeker0472, compared with Motorola's `cape.dtsi`. Kernel patches, GPL-2.0, the device tree file GPL-2.0 or BSD-2-Clause.

## Optional cellular research

`tools/native-shell/optional/cellular/ipa` holds three patches of version 3 of `b4/sm8450-ipa` from [esteuwu/linux-patches](https://github.com/esteuwu/linux-patches) `1129a02c8209`, unchanged but for the file names, by Esteban Urrutia with Nazar Kompanets. Patches to Linux, GPL-2.0. How the SIM session is activated follows `diting-modem-setup` of [diting-ubuntu](https://github.com/royka1/diting-ubuntu) by royka1, written anew.

`tools/esim-window/window.patch` changes [lpa-gtk](https://codeberg.org/lucaweiss/lpa-gtk) `35e272af3840` by Luca Weiss, GPL-3.0-only, and has the same licence. The installer loads the source from there, no copy is here.

`0004` in that folder is `743b5c86276b` of Linux 7.4-rc2, unchanged, by Joonhoe Kim. GPL-2.0.

## Battery gauges

`margay4-gauges/0013-main.patch` backports [Alexandru Andrieș’s Qualcomm unit fix](https://lore.kernel.org/r/20261119-upstream-qcom-battmgr-fixes-v1-v1-1-ca83700c08c1@gmail.com), GPL-2.0-only. The flip gauge commands follow [TI SLUUBB0](https://www.ti.com/lit/ug/sluubb0/sluubb0.pdf) and the board data already used by `pack-telemetry/oneli-packs`.

## Oneli main charger policy (#217)

`tools/native-shell/optional/upstream-main-charger/oneli_main_chg.c` is a new GPL-2.0-only implementation by `upstream` with OpenAI assistance, adapting the reviewed [read-only GLINK client](https://github.com/Drzet/razr2022_nuc/pull/218) and public Motorola Mobility LLC [qti_glink_charger](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/tree/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/qti_glink_charger) (2021) / [mmi_charger](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/tree/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/power/mmi_charger) (2020) GPL-2.0 sources. Public Oneli DT values, source-equivalence boundaries and firmware/rollback uncertainty are cited in the README. No vendor firmware, binary or private log copied.

## Upstream device-tree RFC

`tools/native-shell/optional/upstream-dt-rfc` is a reduced, offline RFC on Linus 4282ca8931bb by `upstream`. The SM8475 base retains BSD-3-Clause source and copyright from [Danila Tikhonov](https://github.com/sm8450-mainline/linux/blob/bf1d29fced6e156dd6090a9b6600a8c44259c114/arch/arm64/boot/dts/qcom/sm8475.dtsi); board reduced from the [BSD-3-Clause Margay3 tree](https://github.com/Drzet/linux/blob/252b9e4b512f/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts). No rival to [Esteban Urrutia's TLMM series](https://lore.kernel.org/r/20260802-sm8475-tlmm-v2-0-a93e1d1cb53b@proton.me), no copied Motorola files. Details and licences in its README.

## Optional phone FDT loader source

`tools/native-shell/optional/upstream-phone-loader` is new GPL-2.0-or-later source by `upstream`, with harness code and linker layout adapted from [#182](https://github.com/Drzet/razr2022_nuc/pull/182). It uses the exact reviewed Drzet/Linux adapter headers (GPL-2.0-or-later) and [dtc v1.7.2 libfdt](https://github.com/dgibson/dtc/tree/2d10aa2afe35527728db30b35ec491ecb6959e5c/libfdt) (GPL-2.0-or-later OR BSD-2-Clause) from the sibling `upstream-fdt-loader`, with original notices and pinned source hashes. No vendor code, firmware, phone images, or logs included.

## Proposed upstream submissions

`tools/native-shell/optional/upstream-submission/adc` adapts the ADC7 conversion timeout change [614a7289926c](https://github.com/MotorolaMobilityLLC/kernel-msm/commit/614a7289926cb19ea7dfd8dec64498778bc19a04) by Subbaraman Narayanamurthy (GPL-2.0) and the existing [Oneli timeout correction](https://github.com/Drzet/razr2022_nuc/commit/58e4bb2fdeb2024ba3bfe96f70610716ff995a60) written with Claude. The timing and EOC checks follow Qualcomm's public downstream rationale. New host test and drafts by `upstream` with OpenAI assistance; no human sign-offs supplied. `dt` retains the same sources and licences as the earlier upstream device-tree RFC, with new mail-format prose. No private vendor source or firmware included.

## Upstream DSC allocation proposal

`tools/native-shell/optional/upstream-dsc-parity` retains the one-line correction first made with Claude at [ca15f18d023c](https://github.com/Drzet/razr2022_nuc/commit/ca15f18d023c70f783defef51b000ab2702d9653), on Linux GPL-2.0-only DPU code; the introducing [858ddb64f1ff](https://github.com/torvalds/linux/commit/858ddb64f1fffb95c411564bc10f79be5e8cc30d) is Kuogee Hsieh's work. Upstream rebase, changelog and GPL-2.0-or-later source-extraction test prepared with OpenAI assistance; no human sign-off or posting.

- [margay6/0001-l2.patch](tools/native-shell/optional/margay6/0001-l2.patch) takes Fabricio Akio’s [host L2 check](https://github.com/torvalds/linux/commit/b39754cc01e9afb9a1f3725c5e6a455584f35725), non-legacy driver only, GPL-2.0; unchanged from #156 on `power/margay5`.

- [margay6/0001-decision.patch](tools/native-shell/optional/margay6/0001-decision.patch), [event.config](tools/native-shell/optional/margay6/event.config) and [check.py](tools/native-shell/optional/margay6/check.py) are unchanged from [#159](https://github.com/Drzet/razr2022_nuc/pull/159), `power-collapse` with OpenAI assistance, tracing GPL-2.0-only kernel code. The recipe selects only the tracepoint and settings, not the capture tool.

## Optional Oneli Gunyah all-core stop test (#226)

`tools/native-shell/optional/upstream-oneli-stop-watchdog/` adapts the GPL-2.0-only Gunyah SMC ABI and strict split status checks from [`flip`'s module](tools/native-shell/optional/flip-watchdog/watchdog.patch) and [split change](tools/native-shell/optional/flip-watchdog/split/split.patch), preserving Qualcomm Technologies' copyright and original author Hrishabh Rajput. The bounded stop-machine test and review wrapper are new GPL-2.0-only source by `upstream` with OpenAI assistance; no vendor binaries, phone image or logs copied. No replacement/interference with Watchcat or #227.

## Optional shared Oneli Gunyah watchdog (#226)

`tools/native-shell/optional/upstream-shared-gunyah-watchdog/` adapts GPL-2.0-only Gunyah ABI/strict status source from [`flip`'s module](tools/native-shell/optional/flip-watchdog/watchdog.patch), [split](tools/native-shell/optional/flip-watchdog/split/split.patch), [#228](https://github.com/Drzet/razr2022_nuc/pull/228) and reviewed unmerged [#234](https://github.com/Drzet/razr2022_nuc/pull/234). Qualcomm Technologies copyright and Hrishabh Rajput attribution retained. New shared RT/CPU acknowledgement and flip lease design and host checks by `upstream` with OpenAI assistance, with [Motorola's public GPL-2.0-only watchdog core](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/soc/qcom/qcom_wdt_core.c) used as source reference for timings/lifecycle; explicit divergences documented. Existing paired/gauge model reused unmodified. No vendor firmware, binary, phone image or log copied.
