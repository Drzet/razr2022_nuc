# margay5: which patch went into which commit

Made by `make-series COPY_OF_LINUX --table` from [`series-margay5`](series-margay5). Branch `oneli/margay5`, base `6ae44419`, 118 commits, tip `b375c39501bf`. Paths without `tools/native-shell/`.

| Patch | File | Commit |
|---|---|---|
| 1 | `patches/0010-ucsi-connect-without-change.patch` | 32. usb: typec: ucsi: handle connect without CONNECT_CHANGE; keep role while partner type unknown |
| 2 | `patches/0011-gpu1-a730v3-gmu.patch` | 36. drm/msm/adreno: recognize oneli A730v3 on DP integration base |
| 3 | `patches/0012-oneli-gpu-enable.patch` | 96. arm64: dts: qcom: oneli: graphics, with its memory bandwidth |
| 4 | `patches/0013-oneli-cdsp-slpi.patch` | 97. arm64: dts: qcom: oneli: enable CDSP and SLPI remoteprocs (stock split firmware) |
| 5 | `patches/0005-sm8475-pcie0-phy.patch` | 94. arm64: dts: qcom: sm8475: use the SM8475 PCIe0 PHY compatible |
| 6 | `patches/0008-oneli-wlan-en-hog.patch` | 98. arm64: dts: qcom: oneli: Wi-Fi power and PCIe0 interrupts |
| 7 | `patches/0014-oneli-pcie0-dwc-msi.patch` | 98. arm64: dts: qcom: oneli: Wi-Fi power and PCIe0 interrupts |
| 8 | `patches/0018-ath11k-nm-modem-param.patch` | 29. wifi: ath11k: nm_modem host-cap override module parameter (oneli) |
| 9 | `patches/0020-oneli-bt-bdaddr.patch` | 100. arm64: dts: qcom: oneli: Bluetooth address and pins |
| 10 | `patches/0021-oneli-pwrkey-resin.patch` | 101. arm64: dts: qcom: oneli: power and volume keys |
| 11 | `patches/0019-oneli-usb3-ss.patch` | 102. arm64: dts: qcom: oneli: USB 3 through the dock (DWC3 SS PHY + graph back; DP stays on 2 lanes, pin assignment D) |
| 12 | `patches/0022-msm-dp-replug-link-status-bad.patch` | 35. drm/msm/dp: mark link-status BAD on replug with an active stream |
| 13 | `patches/0023-oneli-bt-uart-pins.patch` | 100. arm64: dts: qcom: oneli: Bluetooth address and pins |
| 14 | `patches/0024-oneli-raw-bootconfig-proc.patch` | 22. init: keep raw bootconfig as /proc/bootconfig without CONFIG_BOOT_CONFIG (oneli) |
| 15 | `patches/0026-ucsi-defer-host-until-altmode.patch` | 33. usb: typec: ucsi: defer the host role until the partner's alt mode is up (oneli) |
| 16 | `patches/0027-usb-hub-debounce-retry.patch` | 34. usb: hub: retry the connect debounce once after a timeout (oneli) |
| 17 | `patches/0028-pm8941-pwrkey-boot-lone-release.patch` | 28. Input: pm8941-pwrkey: drop a lone release shortly after probe (oneli) |
| 18 | `patches/0030-dwc3-connect-mutex-core-init.patch` | 1. usb: dwc3: init connect_mutex in core probe (backport of upstream b2fdb6d0) |
| 19 | `patches/iris/0001-iris-timestamp-metadata.patch` | 72. media: iris: Fix out-of-bounds timestamp metadata read |
| 20 | `patches/iris/0002-iris-optional-encoder-exclusion.patch` | 73. media: iris: add optional encoder registration exclusion |
| 21 | `patches/iris/0003-oneli-iris2-decode.patch` | 74. media: iris: Add the oneli Iris2 decoder<br>103. arm64: dts: qcom: oneli: video decoder |
| 22 | `patches/iris/0004-iris-session-and-power.patch` | 75. media: iris: handle session limits, empty buffers and power-off |
| 23 | `patches/iris/0005-iris-decode-order-output.patch` | 76. media: iris: support decode order output (display delay controls) |
| 24 | `optional/thermal/patches/0001-oneli-board-thermistors.patch` | 104. arm64: dts: qcom: sm8475-motorola-oneli: describe the board thermistors |
| 25 | `optional/thermal/patches/0002-adc7-report-timeout.patch` | 24. iio: adc: qcom-spmi-adc5: report an ADC7 conversion timeout |
| 26 | `optional/pack-telemetry/patches/0001-oneli-flip-i2c-bus.patch` | 115. arm64: dts: qcom: sm8475-motorola-oneli: enable the flip battery's I2C bus |
| 27 | `optional/cover-display/0001-oneli-cover-display.patch` | 47. drm/msm: DSI command mode on SM8475 for the oneli cover panel<br>49. drm/panel: oneli-cover: BOE 2.69", 800x600, DSI1<br>105. arm64: dts: qcom: oneli: outer screen |
| 28 | `optional/cover-display/0002-dpu-cmd-encoder-ctl-cleanup.patch` | 43. drm/msm/dpu: clean up the CTL when a command mode encoder is disabled |
| 29 | `patches/camera/0001-clk-qcom-camcc-sm8450-park-the-RCGs-on-XO-when-disab.patch` | 2. clk: qcom: camcc-sm8450: park the RCGs on XO when disabled (shared RCG ops) |
| 30 | `patches/camera/0002-clk-qcom-camcc-sm8450-set-RETAIN_FF_ENABLE-on-the-ca.patch` | 3. clk: qcom: camcc-sm8450: set RETAIN_FF_ENABLE on the camera GDSCs |
| 31 | `patches/camera/0003-media-qcom-camss-add-SM8450-support-Tab-S8-camera-st.patch` | 55. dt-bindings: media: qcom,sm8450-camss: Add SM8450<br>56. media: qcom: camss: Add SM8450 support (Tab S8+ camera stack)<br>92. arm64: dts: qcom: sm8450: Add the cameras |
| 32 | `patches/camera/0004-regulator-Add-Willsemi-WL2864C-camera-LDO-driver.patch` | 60. dt-bindings: regulator: Add Willsemi WL2864C<br>61. regulator: Add Willsemi WL2864C camera LDO driver |
| 33 | `patches/camera/0005-media-i2c-Add-SK-Hynix-Hi1336-image-sensor-driver.patch` | 62. dt-bindings: media: Add SK Hynix Hi1336<br>63. media: i2c: Add SK Hynix Hi1336 image sensor driver |
| 34 | `patches/camera/0006-media-i2c-Add-OmniVision-OV32C4C-image-sensor-driver.patch` | 64. dt-bindings: media: Add OmniVision OV32C4C<br>65. media: i2c: Add OmniVision OV32C4C image sensor driver |
| 35 | `patches/camera/0007-media-i2c-dw9719-I-O-supply-runtime-PM-fix-tolerate-.patch` | 68. dt-bindings: media: dongwoon,dw9719: Add the I/O supply<br>69. media: i2c: dw9719: I/O supply, runtime PM, power only in use |
| 36 | `patches/camera/0008-arm64-dts-qcom-sm8475-motorola-oneli-Add-the-rear-ul.patch` | 110. arm64: dts: qcom: oneli: rear cameras |
| 37 | `patches/camera/0009-arm64-dts-qcom-sm8475-motorola-oneli-Add-the-inner-c.patch` | 109. arm64: dts: qcom: oneli: inner camera, described but not used<br>110. arm64: dts: qcom: oneli: rear cameras |
| 38 | `patches/camera/0010-media-qcom-camss-add-C-PHY-support.patch` | 57. media: qcom: camss: Add C-PHY support, with SM8450 and SM8475 |
| 39 | `patches/camera/0011-media-qcom-camss-correct-the-C-PHY-configuration-aga.patch` | 57. media: qcom: camss: Add C-PHY support, with SM8450 and SM8475 |
| 40 | `patches/camera/0012-media-qcom-camss-rate-C-PHY-settings-per-trio-not-pe.patch` | 57. media: qcom: camss: Add C-PHY support, with SM8450 and SM8475 |
| 41 | `patches/camera/0013-media-qcom-camss-C-PHY-on-SM8450-SM8475-CSIPHY-v2.1..patch` | 57. media: qcom: camss: Add C-PHY support, with SM8450 and SM8475 |
| 42 | `patches/camera/0014-media-qcom-camss-SM8450-C-PHY-add-the-4560-rate-step.patch` | 58. media: qcom: camss: SM8450 C-PHY: add the 4560 rate step |
| 43 | `patches/camera/0015-media-qcom-camss-allow-to-leave-sensors-out.patch` | 59. media: qcom: camss: allow to leave sensors out |
| 44 | `patches/camera/0016-media-i2c-Add-OmniVision-OV50A-image-sensor-driver.patch` | 66. dt-bindings: media: Add OmniVision OV50A<br>67. media: i2c: Add OmniVision OV50A image sensor driver |
| 45 | `patches/camera/0017-media-i2c-ak7375-Add-AK7377.patch` | 70. dt-bindings: media: asahi-kasei,ak7375: Add AK7377<br>71. media: i2c: ak7375: Add AK7377, power only in use |
| 46 | `patches/camera/0018-arm64-dts-qcom-sm8475-motorola-oneli-Add-the-rear-ma.patch` | 109. arm64: dts: qcom: oneli: inner camera, described but not used<br>110. arm64: dts: qcom: oneli: rear cameras |
| 47 | `optional/cover-touch/0001-oneli-cover-touch.patch` | 51. dt-bindings: input: cypress,tt21000: Add the Parade TMA525B<br>52. Input: cyttsp5: Parade TMA525B, the cover touch of oneli<br>106. arm64: dts: qcom: oneli: outer touch |
| 48 | `optional/cover-touch/0002-dma-gpi-retire-read-commands.patch` | 4. dmaengine: qcom: gpi: Set IEOB on linked I2C GO TRE to retire TX descriptor |
| 49 | `optional/camera-touch/0001-ak7375-wait-after-waking.patch` | 71. media: i2c: ak7375: Add AK7377, power only in use |
| 50 | `optional/camera-touch/0002-hi1336-power-off-after-stream.patch` | 63. media: i2c: Add SK Hynix Hi1336 image sensor driver |
| 51 | `optional/camera-touch/0003-ov50a-mode-change-while-powered.patch` | 67. media: i2c: Add OmniVision OV50A image sensor driver |
| 52 | `optional/camera-desktop/0001-rear-cameras-only.patch` | 110. arm64: dts: qcom: oneli: rear cameras |
| 53 | `optional/camera-desktop/0002-lens-power-only-in-use.patch` | 69. media: i2c: dw9719: I/O supply, runtime PM, power only in use<br>71. media: i2c: ak7375: Add AK7377, power only in use |
| 54 | `../fingerprint/patches/0001-tee-qseecom-import.patch` | 78. tee: qseecom: import the QSEECOM TEE driver series |
| 55 | `../fingerprint/patches/0002-mdt-loader-elf64-qsee.patch` | 79. soc: qcom: mdt_loader: accept ELF64 QSEE images |
| 56 | `../fingerprint/patches/0003-misc-fpc-tee-control.patch` | 81. dt-bindings: input: Add FPC sensors owned by a TEE<br>82. misc: fpc1264_tee: power, reset and IRQ control for a TEE-owned FPC sensor |
| 57 | `../fingerprint/patches/0004-oneli-dt-fingerprint.patch` | 111. arm64: dts: qcom: oneli: fingerprint sensor |
| 58 | `../fingerprint/patches/0005-tee-qseecom-reuse-device-pool.patch` | 80. tee: qseecom: reuse the device pool for invoke staging and wipe it |
| 59 | `../fingerprint/patches/0006-misc-fpc-tee-line-level-and-count.patch` | 83. dt-bindings: input: fpc1264-tee: Describe level and reset<br>84. misc: fpc1264_tee: reset pulse, interrupt level and event count<br>111. arm64: dts: qcom: oneli: fingerprint sensor |
| 60 | `optional/inner-display/0001-dpu-single-dsc-encoder-for-one-slice.patch` | 5. drm/msm/dpu: use a single DSC encoder when slice_count is 1 |
| 61 | `optional/inner-display/0002-dpu-dsc-on-odd-pingpong.patch` | 44. drm/msm/dpu: find a DSC encoder for an odd pingpong block |
| 62 | `optional/inner-display/0003-dpu-core-clock-for-command-mode.patch` | 45. drm/msm/dpu: leave time in the core clock for command mode |
| 63 | `optional/inner-display/0004-oneli-inner-display.patch` | 50. drm/panel: oneli-inner: CSOT NT37701A, 1080x2400, DSI0<br>107. arm64: dts: qcom: oneli: inner screen |
| 64 | `optional/inner-display/0005-mdss-power-cycle-once.patch` | 46. drm/msm/mdss: power-cycle the MDSS once on SM8475 |
| 65 | `optional/inner-touch/0001-oneli-inner-touch.patch` | 53. dt-bindings: input: goodix,gt9916: Add the oneli inner touch<br>54. Input: goodix-berlin: GT9916 as on oneli<br>108. arm64: dts: qcom: oneli: inner touch |
| 66 | `optional/inner-touch/0002-oneli-cover-touch-size.patch` | 49. drm/panel: oneli-cover: BOE 2.69", 800x600, DSI1<br>52. Input: cyttsp5: Parade TMA525B, the cover touch of oneli<br>106. arm64: dts: qcom: oneli: outer touch |
| 67 | `optional/rtc/0001-oneli-rtc.patch` | 112. arm64: dts: qcom: sm8475-motorola-oneli: enable the PMIC clock |
| 68 | `optional/in2/0001-oneli-free-the-fold-line.patch` | 110. arm64: dts: qcom: oneli: rear cameras |
| 69 | `optional/gmu/g01-hfi-irq-keep-answers.patch` | 37. drm/msm/a6xx: the HFI IRQ clears only the CM3 fault bit |
| 70 | `optional/gmu/g02-mask-hfi-before-boot.patch` | 38. drm/msm/a6xx: mask the HFI interrupt before booting the GMU |
| 71 | `optional/audio/0001-asoc-topology-and-compress-selectable.patch` | 85. ASoC: let topology and compressed streams be switched on by themselves |
| 72 | `optional/audio/0002-oneli-dp-sound-card.patch` | 113. arm64: dts: qcom: oneli: sound: DisplayPort, loudspeakers, microphones |
| 73 | `optional/margay1/0001-drm-msm-reset-after-a-failed-preemption.patch` | 41. drm/msm: Reset the GPU when a preemption never completed |
| 74 | `optional/margay1/0002-panel-oneli-inner-report-brightness.patch` | 50. drm/panel: oneli-inner: CSOT NT37701A, 1080x2400, DSI0 |
| 75 | `optional/margay1/0003-sm8450-cpu-capacities.patch` | 91. arm64: dts: qcom: sm8450: Describe the CPU capacities |
| 76 | `optional/margay1/0004-pcie0-without-l0s.patch` | 30. dt-bindings: PCI: qcom,pcie-sm8450: Add SM8475 PCIe0<br>31. PCI: qcom: Disable ASPM L0s for SM8475 PCIe0<br>99. arm64: dts: qcom: oneli: Disable ASPM L0s on PCIe0 |
| 77 | `optional/margay1/0005-rear-cameras-rotation-270.patch` | 110. arm64: dts: qcom: oneli: rear cameras |
| 78 | `optional/margay2/0001-clk-qcom-dispcc-sm8450-Fix-disp_cc_mdss_mdp_clk_src-.patch` | 6. clk: qcom: dispcc-sm8450: Fix disp_cc_mdss_mdp_clk_src ops |
| 79 | `optional/margay2/0002-clk-qcom-alpha-pll-Check-Lucid-Ole-PLL-status-before.patch` | 7. clk: qcom: alpha-pll: Check Lucid Ole PLL status before configuring |
| 80 | `optional/margay2/0003-panel-oneli-inner-power-off-before-the-first-start.patch` | 50. drm/panel: oneli-inner: CSOT NT37701A, 1080x2400, DSI0 |
| 81 | `optional/margay2/0004-panels-oneli-brightness-only-while-on.patch` | 49. drm/panel: oneli-cover: BOE 2.69", 800x600, DSI1<br>50. drm/panel: oneli-inner: CSOT NT37701A, 1080x2400, DSI0 |
| 82 | `optional/margay2/0005-drm-msm-a6xx-cold-boot-after-a-hang.patch` | 39. drm/adreno/a6xx: force cold boot on hang recovery |
| 83 | `optional/margay2/0006-drm-msm-a6xx-bound-coredump-wait.patch` | 40. drm/msm/a6xx: Bound the wait for a fault coredump in GMU transactions |
| 84 | `optional/margay2/0007-media-iris-keep-the-error-state.patch` | 77. media: iris: leave the core in the error state when its init is refused |
| 85 | `optional/margay2/0008-media-iris-reset-AHB-bridge.patch` | 8. media: iris: reset AHB bridge before enabling HW mode |
| 86 | `optional/margay2/0009-thermal-qcom-spmi-temp-alarm-map-indexing.patch` | 9. thermal/drivers/qcom-spmi-temp-alarm: Fix temperature map indexing |
| 87 | `optional/margay2/0010-rpmsg-glink-hold-early-messages.patch` | 25. rpmsg: glink: hold messages that arrive before the endpoint can take them |
| 88 | `optional/margay2/0011-drm-msm-dsi-propagate-clock-failures.patch` | 48. drm/msm/dsi: propagate clock failures and balance runtime PM references |
| 89 | `optional/margay2/0012-ufs-qcom-850-MHz-is-the-top-gear.patch` | 26. scsi: ufs: qcom: 850 MHz is the top gear |
| 90 | `optional/margay2/0013-sm8475-ufs-core-voltage.patch` | 95. arm64: dts: qcom: sm8475: core voltage for the storage clock |
| 91 | `patches/0031-q6apm-q6prm-guard-callbacks-before-drvdata.patch` | 10. ASoC: qcom: q6apm: Guard callbacks until probe data is ready |
| 92 | `patches/0032-q6apm-clear-g_apm-on-remove.patch` | 11. ASoC: qcom: q6apm: clear g_apm on driver removal |
| 93 | `patches/0033-q6dsp-lpass-clocks-drvdata-before-register.patch` | 12. ASoC: qcom: q6dsp-lpass-clocks: Set driver data before registering clocks |
| 94 | `optional/dp-sound/0034-upstream-publish-gpr-callback-before-client-probe.patch` | 17. FROMLIST: soc: qcom: apr: Publish GPR callback before client probe |
| 95 | `patches/optional/0035-apr-clean-up-failed-service-registrations.patch` | 13. soc: qcom: apr: clean up failed service registrations |
| 96 | `optional/sound/0001-pm-clk-report-clock-enable-failures.patch` | 14. PM: clk: Report clock enable failures from pm_clk_resume() |
| 97 | `optional/sound/0002-q6apm-dai-report-periods-outside-the-answer-thread.patch` | 86. ASoC: qcom: q6apm-dai: report periods outside the thread that reads answers |
| 98 | `optional/sound/0003-q6apm-dai-report-the-whole-position.patch` | 15. ASoC: qcom: q6apm-dai: report the whole position |
| 99 | `optional/sound/0004-oneli-loudspeakers-and-microphones.patch` | 113. arm64: dts: qcom: oneli: sound: DisplayPort, loudspeakers, microphones |
| 100 | `optional/sound/0005-soundwire-qcom-no-clock-stop.patch` | 87. soundwire: qcom: Keep a bus out of clock stop when the board says so |
| 101 | `optional/sound/0006-wsa883x-init-on-runtime-resume.patch` | 88. ASoC: codecs: wsa883x: Initialise the amplifier on runtime resume |
| 102 | `optional/sound/0007-oneli-loudspeaker-bus-no-clock-stop.patch` | 113. arm64: dts: qcom: oneli: sound: DisplayPort, loudspeakers, microphones |
| 103 | `optional/inner-lines/0001-inner-panel-own-ranges.patch` | 50. drm/panel: oneli-inner: CSOT NT37701A, 1080x2400, DSI0 |
| 104 | `optional/keys-torch/0001-oneli-volume-up.patch` | 101. arm64: dts: qcom: oneli: power and volume keys |
| 105 | `optional/keys-torch/0002-leds-qcom-flash-torch-with-an-end.patch` | 90. leds: qcom-flash: torch on oneli, steps of 12.5 mA and an end |
| 106 | `optional/keys-torch/0003-oneli-torch-500-mA.patch` | 114. arm64: dts: qcom: sm8475-motorola-oneli: torch up to 500 mA |
| 107 | `optional/keys-torch/0004-leds-qcom-flash-oneli-torch-steps.patch` | 90. leds: qcom-flash: torch on oneli, steps of 12.5 mA and an end |
| 108 | `optional/flip-battery/0001-oneli-flip.patch` | 89. power: supply: Add the oneli flip battery driver |
| 109 | `optional/flip-battery/0002-oneli-flip-dt.patch` | 116. arm64: dts: qcom: oneli: flip battery |
| 110 | `optional/flip-battery/review/0003-oneli-control.patch` | 89. power: supply: Add the oneli flip battery driver |
| 111 | `optional/flip-battery/review/0004-oneli-thermal.patch` | 116. arm64: dts: qcom: oneli: flip battery |
| 112 | `optional/flip-battery/trial/0005-drivers.patch` | 89. power: supply: Add the oneli flip battery driver |
| 113 | `optional/flip-battery/trial/0006-arch.patch` | 116. arm64: dts: qcom: oneli: flip battery |
| 114 | `optional/flip-battery/trial/0007-deficit.patch` | 89. power: supply: Add the oneli flip battery driver |
| 115 | `optional/margay4-flip/0008-session.patch` | 89. power: supply: Add the oneli flip battery driver<br>116. arm64: dts: qcom: oneli: flip battery |
| 116 | `optional/margay4-flip2/0009-reasons.patch` | 89. power: supply: Add the oneli flip battery driver |
| 117 | `optional/margay4-flip3/0010-use.patch` | 89. power: supply: Add the oneli flip battery driver |
| 118 | `optional/margay4-paired/0011-normal.patch` | 89. power: supply: Add the oneli flip battery driver |
| 119 | `optional/margay4-paired/0012-private.patch` | 89. power: supply: Add the oneli flip battery driver |
| 120 | `optional/margay4-gauges/0013-main.patch` | 18. power: supply: qcom_battmgr: set mAh unit for SM8350 and SM8550 |
| 121 | `optional/margay4-gauges/0014-flip.patch` | 89. power: supply: Add the oneli flip battery driver |
| 122 | `optional/margay5/0015-full.patch` | 89. power: supply: Add the oneli flip battery driver |
| 123 | `optional/margay5/0016-daily.patch` | 89. power: supply: Add the oneli flip battery driver |
| 124 | `optional/cellular/ipa/0001-dt-bindings-net-qcom-ipa-Add-SM8450-compatible.patch` | 19. dt-bindings: net: qcom,ipa: Add SM8450 compatible |
| 125 | `optional/cellular/ipa/0002-net-ipa-Add-IPA-v5.1-configuration-data.patch` | 20. net: ipa: Add IPA v5.1 configuration data |
| 126 | `optional/cellular/ipa/0003-arm64-dts-qcom-sm8450-Add-IPA-node.patch` | 21. arm64: dts: qcom: sm8450: Add IPA node |
| 127 | `optional/cellular/0001-oneli-modem.patch` | 117. arm64: dts: qcom: oneli: enable the modem and its data path |
| 128 | `optional/cellular/0003-oneli-why-no-storage.patch` | 23. arm64: oneli: say on the screen why there is no storage |
| 129 | `optional/cellular/0004-net-qrtr-announce-services-after-hello.patch` | 16. net: qrtr: announce local services again once our HELLO is sent |
| 130 | `optional/margay5/0017-cpufreq-sm8475-own-driver.patch` | 27. cpufreq: dt-platdev: leave SM8475 to qcom-cpufreq-hw |
| 131 | `optional/margay5/0018-arm64-sm8450-cdsp-memory-path.patch` | 93. arm64: dts: qcom: sm8450: describe the CDSP path to memory |
| 132 | `optional/margay5/0019-oneli-memory-on-demand.patch` | 118. arm64: dts: qcom: oneli: memory, system cache and L3 on demand |
| 133 | `optional/margay5/0020-a730-gmu-bandwidth.patch` | 42. drm/msm/adreno: let the GMU vote DDR bandwidth on A730 |
| 134 | `optional/margay5/0021-oneli-gpu-bandwidth.patch` | 96. arm64: dts: qcom: oneli: graphics, with its memory bandwidth |
