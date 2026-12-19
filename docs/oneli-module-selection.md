# oneli kernel module selection (19 Dec 2026)

Starting point: the BASE=union config (arm64 defconfig limited to ARCH_QCOM + desktop fragment +
producer settings), 1214 modules. `tools/native-shell/configs/oneli-trim.config` disables the
options below; it is applied after every other layer, so it also overrides producer settings.
Options that also build a kept module are never disabled (e.g. PHY_QCOM_QMP_COMBO also builds
phy-qcom-qmp-usbc). Result checked with olddefconfig against the 19 Dec build config:
1067 → 420 module options; every kept module stays enabled.

Rule of thumb: keep what this phone has, what its DSPs/firmware talk to, and what can be
plugged into a USB-C dock (USB network, storage, audio, serial, HID, video class, Bluetooth
dongles), common file systems and networking. Drop chips of other SoCs and boards, PCIe/SoC
controllers without a slot, TV/IR/industrial hardware, servers and laptops' embedded controllers.

## Dropped groups

### Other vendors' crypto engines, crypto test (9)

Amlogic, ARM CCREE, HiSilicon; tcrypt is a benchmark.

<details><summary>modules</summary>

tcrypt, hisi-trng-v2, amlogic-gxl-crypto, ccree, hisi_qm, hisi_hpre, hisi_sec2, hisi_zip, uacce

</details>

### Other SoCs' PHYs, PCIe, USB, UFS, SPI, I2C, DMA, watchdogs (97)

Cadence, Xilinx, Meson, Broadcom, IPQ/older Qualcomm.

<details><summary>modules</summary>

ahci_dwc, counter, cppc_cpufreq, bcm-sba-raid, dw-edma, xilinx_dma, xilinx_dpdma, zynqmp_dma, altera-cvp, altera-freeze-bridge, fpga-bridge, fpga-region, of-fpga-region, xilinx-pr-decoupler, gnss-mtk, gnss-serial, gnss, gb-beagleplay, greybus, coresight-catu, coresight-cpu-debug, coresight-cti, coresight-etb10, coresight-funnel, coresight-replicator, coresight-stm, coresight-tmc, coresight-tpiu, coresight, stm_core, stm_p_basic, stm_p_sys-t, i2c-cadence, i2c-xiic, i2c-mux-pinctrl, qnoc-msm8916, qnoc-qcs404, qcom-cpucp-mbox, pci_endpoint_test, xilinx_sdfec, hyperbus-core, bcmbca_nand, brcmnand, brcmstb_nand, iproc_nand, spinand, ubi, mux-gpio, nvme-core, nvme, pci-meson, pci-epf-test, pci-pwrctrl-tc9563, cdns-dphy-rx, cdns-dphy, phy-cadence-salvo, phy-cadence-sierra, phy-cadence-torrent, phy-qcom-edp, phy-qcom-eusb2-repeater, phy-qcom-m31-eusb2, phy-qcom-m31, phy-qcom-pcie2, phy-qcom-qmp-pcie-msm8996, phy-qcom-qmp-usb, phy-qcom-qmp-usbc, phy-qcom-qusb2, phy-qcom-sgmii-eth, phy-qcom-usb-hs-28nm, phy-qcom-usb-hs, phy-qcom-usb-ss, pinctrl-milos-lpass-lpi, pinctrl-sc7280-lpass-lpi, pinctrl-sc8280xp-lpass-lpi, pinctrl-sm6115-lpass-lpi, pinctrl-sm6350-lpass-lpi, pinctrl-sm8250-lpass-lpi, pinctrl-sm8550-lpass-lpi, pinctrl-sm8650-lpass-lpi, qcom_wcnss_pil, mpt3sas, raid_class, ocmem, wcnss_ctrl, spi-bitbang, spi-dw-mmio, spi-dw, spi-xilinx, spi-zynqmp-gqspi, cdns-pltfrm, cdns, cdns3-pci-wrap, cdnsp-pci, xhci-pci-renesas, of_xilinx_wdt, pm8916_wdt, xilinx_wwdt

</details>

### Sensors / touch / input chips of other devices (46)

oneli's sensors sit behind the SLPI DSP; touch has no driver yet.

<details><summary>modules</summary>

line-display, seg-led-gpio, i2c-hid-acpi-prp0001, i2c-hid-acpi, amc6821, gpio-fan, ina2xx, ina3221, jc42, lm75, lm90, pwm-fan, sht4x, tmp102, cros-ec-sensors-core, cros_ec_sensors, st_sensors, st_sensors_i2c, st_sensors_spi, st_lsm6dsx, st_lsm6dsx_i2c, st_lsm6dsx_spi, cros_ec_light_prox, isl29018, vcnl4000, st_magn, st_magn_i2c, st_magn_spi, cros_ec_baro, mpl3115, aw86927, pwm-beeper, pwm-vibra, elan_i2c, atmel_mxt_ts, edt-ft5x06, elants_i2c, goodix_berlin_core, goodix_berlin_spi, goodix_ts, himax_hx83112b, ili210x, leds-cros_ec, leds-lm3692x, leds-pca9532, lp855x_bl

</details>

### Other Bluetooth chips (UART/SDIO) (5)

USB dongle support (btusb + btintel/btrtl/btbcm/btmtk) kept.

<details><summary>modules</summary>

btmrvl, btmrvl_sdio, btnxpuart, btqcomsmd, btrsi

</details>

### PCIe/other-SoC modem links (4)

PCIe modems (MHI WWAN), MSM8916 BAM-DMUX.

<details><summary>modules</summary>

mhi_pci_generic, mhi_wwan_ctrl, mhi_wwan_mbim, qcom_bam_dmux

</details>

### Server/firmware interfaces (18)

IPMI, TPM, coreboot, ARM server PMUs, Xen.

<details><summary>modules</summary>

ipmi_devintf, ipmi_msghandler, ipmi_si, tpm_tis, tpm_tis_core, tpm_tis_i2c_cr50, tpm_tis_spi, cbmem, coreboot_table, arm-cci, arm-ccn, arm-cmn, arm_cspmu_module, nvidia_cspmu, arm_dmc620_pmu, arm_smmuv3_pmu, arm_spe_pmu, xen-pciback

</details>

### Other SoC / board clocks (4)

Rohm, RPi RP1, Xilinx.

<details><summary>modules</summary>

clk-bd718x7, clk-rp1, clk-xlnx-clock-wizard, xlnx_vcu

</details>

### Other Qualcomm SoCs' clock controllers (107)

only *-sm8450 apply to SM8475.

<details><summary>modules</summary>

audiocorecc-shikra, cambistmclkcc-kaanapali, cambistmclkcc-sm8750, camcc-glymur, camcc-kaanapali, camcc-milos, camcc-qcs615, camcc-sa8775p, camcc-sc7180, camcc-sc7280, camcc-sc8180x, camcc-sc8280xp, camcc-sdm845, camcc-sm4450, camcc-sm6350, camcc-sm7150, camcc-sm8150, camcc-sm8250, camcc-sm8550, camcc-sm8650, camcc-sm8750, camcc-x1e80100, camcc-x1p42100, dispcc-eliza, dispcc-glymur, dispcc-kaanapali, dispcc-milos, dispcc-qcm2290, dispcc-qcs615, dispcc-sc7180, dispcc-sc7280, dispcc-sc8280xp, dispcc-sm4450, dispcc-sm6115, dispcc-sm6125, dispcc-sm6350, dispcc-sm6375, dispcc-sm7150, dispcc-sm8550, dispcc-sm8750, dispcc-x1e80100, dispcc0-nord, dispcc0-sa8775p, dispcc1-nord, dispcc1-sa8775p, ecpricc-qdu1000, evacc-glymur, gpu2cc-nord, gpucc-kaanapali, gpucc-milos, gpucc-msm8998, gpucc-nord, gpucc-qcm2290, gpucc-qcs615, gpucc-sa8775p, gpucc-sc7180, gpucc-sc7280, gpucc-sc8280xp, gpucc-sdm660, gpucc-sm4450, gpucc-sm6115, gpucc-sm6125, gpucc-sm6350, gpucc-sm6375, gpucc-sm8350, gpucc-sm8550, gpucc-sm8650, gpucc-sm8750, gpucc-x1e80100, gpucc-x1p42100, gxclkctl-kaanapali, ipq-cmn-pll, lpass-gfm-sm8250, lpassaudiocc-sc7280, lpasscc-sc7280, lpasscc-sc8280xp, lpasscc-sdm845, lpasscc-sm6115, lpasscorecc-sc7280, mmcc-msm8994, mmcc-msm8996, mmcc-msm8998, mmcc-sdm660, nsscc-ipq5424, nsscc-ipq9574, tcsrcc-eliza, tcsrcc-glymur, tcsrcc-hawi, tcsrcc-kaanapali, tcsrcc-nord, tcsrcc-sm8750, videocc-glymur, videocc-hawi, videocc-kaanapali, videocc-maili, videocc-milos, videocc-qcs615, videocc-sa8775p, videocc-sc7180, videocc-sc7280, videocc-sm6350, videocc-sm7150, videocc-sm8150, videocc-sm8350, videocc-sm8550, videocc-sm8750, videocc-x1p42100

</details>

### USB-C chips of other boards (17)

oneli: ADSP UCSI + PS5169 + GPIO SBU mux kept.

<details><summary>modules</summary>

extcon-ptn5150, hd3ss3220, fsa4480, it5205, nb7vpq904m, ps883x, ptn36502, wcd939x-usbss, fusb302, qcom_pmic_tcpm, tcpci, tcpci_maxim, tcpci_mt6360, tcpci_rt1711h, tcpm, tps6598x, ucsi_ccg

</details>

### Other PMICs, chargers, regulators, RTCs, power buttons (77)

Dialog, TI, Rohm, Maxim, MediaTek, Rockchip; Qualcomm ones kept.

<details><summary>modules</summary>

gpio-adp5585, gpio-altera, gpio-bd9571mwv, gpio-cadence, gpio-max77759, gpio-pcf857x, gpio-tpic2810, gpio-wcd934x, gpio-xilinx, max9611, mt6359-auxadc, ti-ads1015, xilinx-xadc, mtk-pmic-keys, da9063_onkey, rk805-pwrkey, tps65219-pwrbutton, tps6594-pwrbutton, adp5585, da9062-core, lp873x, max77759, tps6594-core, tps6594-i2c, wcd934x, wm8994, rp1_pci, tps6594-esm, tps6594-pfsm, at24, at25, sl28vpd, nvmem-max77759, pinctrl-da9062, pinctrl-mcp23s08, pinctrl-mcp23s08_i2c, pinctrl-mcp23s08_spi, pinctrl-rk805, pinctrl-rp1, pinctrl-sx150x, pinctrl-tps6594, pwrseq-pcie-m2, bq25890_charger, bq25980_charger, max17042_battery, max77759_charger, mt6360_charger, rk817_charger, sbs-battery, pwm-adp5585, pwm-cros-ec, pwm-xilinx, da9211-regulator, lp873x-regulator, max20411-regulator, mt6315-regulator, mt6316-regulator, tps65132-regulator, tps6594-regulator, vctrl-regulator, rtc-bq32k, rtc-da9063, rtc-ds1307, rtc-hym8563, rtc-isl1208, rtc-m41t80, rtc-mt6397, rtc-pcf2127, rtc-pcf85063, rtc-pcf85363, rtc-pcf8563, rtc-rk808, rtc-rv3028, rtc-rv8803, rtc-rx8581, rtc-tps6594, rtc-zynqmp

</details>

### Other GPU/display drivers (16)

ARM Mali/Komeda/HDLCD, Vivante, HiSilicon, PowerVR, Lima, Panfrost, Panthor, PL111, TI, Nouveau.

<details><summary>modules</summary>

komeda, hdlcd, mali-dp, etnaviv, hibmc-drm, dw_drm_dsi, kirin-drm, powervr, lima, ch7006, nouveau, sil164, panfrost, panthor, pl111_drm, tidss

</details>

### Display bridge chips of other boards (21)

not on oneli or behind a DP dock.

<details><summary>modules</summary>

adv7511, anx7625, cdns-dsi, cdns-mhdp8546, ite-it6263, ite-it66121, lontium-lt8713sx, lontium-lt8912b, lontium-lt9611, lontium-lt9611uxc, nwl-dsi, parade-ps8640, samsung-dsim, sii902x, tc358767, tc358768, tda998x, thc63lvd1024, ti-sn65dsi83, ti-sn65dsi86, ti-tfp410

</details>

### Other phones' / boards' panels (19)

oneli's own panel has no driver yet; generic panel-simple/panel-edp kept.

<details><summary>modules</summary>

panel-boe-tv101wum-nl6, panel-himax-hx8279, panel-himax-hx83112a, panel-himax-hx83112b, panel-ilitek-ili9882t, panel-khadas-ts050, panel-lvds, panel-mantix-mlaf057we51, panel-novatek-nt36672a, panel-novatek-nt36672e, panel-novatek-nt37801, panel-raydium-rm67191, panel-raydium-rm692e5, panel-samsung-atna33xc20, panel-sitronix-st7703, panel-startek-kd070fhfid015, panel-summit, panel-truly-nt35597, panel-visionox-vtdr6130

</details>

### Camera sensors / bridges of other boards (8)

oneli's cameras are not supported yet; Qualcomm CAMSS kept.

<details><summary>modules</summary>

tda9950, imx219, imx412, ov5640, ov5645, s5kjn1, cdns-csi2rx, max96712

</details>

### Remote-control keymaps, IR receivers, TV tuners, DVB (153)

TV cards and IR remotes.

<details><summary>modules</summary>

dvb-core, ir-kbd-i2c, gpio-ir-recv, rc-adstech-dvb-t-pci, rc-alink-dtu-m, rc-anysee, rc-apac-viewcomp, rc-astrometa-t2hybrid, rc-asus-pc39, rc-asus-ps3-100, rc-ati-tv-wonder-hd-600, rc-ati-x10, rc-avermedia-a16d, rc-avermedia-cardbus, rc-avermedia-dvbt, rc-avermedia-m135a, rc-avermedia-m733a-rm-k6, rc-avermedia-rm-ks, rc-avermedia, rc-avertv-303, rc-azurewave-ad-tu700, rc-beelink-gs1, rc-beelink-mxiii, rc-behold-columbus, rc-behold, rc-budget-ci-old, rc-cinergy-1400, rc-cinergy, rc-ct-90405, rc-d680-dmb, rc-delock-61959, rc-dib0700-nec, rc-dib0700-rc5, rc-digitalnow-tinytwin, rc-digittrade, rc-dm1105-nec, rc-dntv-live-dvb-t, rc-dntv-live-dvbt-pro, rc-dreambox, rc-dtt200u, rc-dvbsky, rc-dvico-mce, rc-dvico-portable, rc-em-terratec, rc-encore-enltv-fm53, rc-encore-enltv, rc-encore-enltv2, rc-evga-indtube, rc-eztv, rc-flydvb, rc-flyvideo, rc-fusionhdtv-mce, rc-gadmei-rm008z, rc-geekbox, rc-genius-tvgo-a11mce, rc-gotview7135, rc-hauppauge, rc-hisi-poplar, rc-hisi-tv-demo, rc-imon-mce, rc-imon-pad, rc-imon-rsc, rc-iodata-bctv7e, rc-it913x-v1, rc-it913x-v2, rc-kaiomy, rc-khadas, rc-khamsin, rc-kworld-315u, rc-kworld-pc150u, rc-kworld-plus-tv-analog, rc-leadtek-y04g0051, rc-lme2510, rc-manli, rc-mecool-kii-pro, rc-mecool-kiii-pro, rc-medion-x10-digitainer, rc-medion-x10-or2x, rc-medion-x10, rc-minix-neo, rc-msi-digivox-ii, rc-msi-digivox-iii, rc-msi-tvanywhere-plus, rc-msi-tvanywhere, rc-mygica-utv3, rc-nebula, rc-nec-terratec-cinergy-xs, rc-norwood, rc-npgtech, rc-odroid, rc-pctv-sedna, rc-pine64, rc-pinnacle-color, rc-pinnacle-grey, rc-pinnacle-pctv-hd, rc-pixelview-002t, rc-pixelview-mk12, rc-pixelview-new, rc-pixelview, rc-powercolor-real-angel, rc-proteus-2309, rc-purpletv, rc-pv951, rc-rc6-mce, rc-real-audio-220-32-keys, rc-reddo, rc-siemens-gigaset-rc20, rc-snapstream-firefly, rc-streamzap, rc-su3000, rc-tanix-tx3mini, rc-tanix-tx5max, rc-tbs-nec, rc-technisat-ts35, rc-technisat-usb2, rc-terratec-cinergy-c-pci, rc-terratec-cinergy-s2-hd, rc-terratec-cinergy-xs, rc-terratec-slim-2, rc-terratec-slim, rc-tevii-nec, rc-tivo, rc-total-media-in-hand-02, rc-total-media-in-hand, rc-trekstor, rc-tt-1500, rc-twinhan-dtv-cab-ci, rc-twinhan1027, rc-vega-s9x, rc-videomate-k100, rc-videomate-s350, rc-videomate-tv-pvr, rc-videostrong-kii-pro, rc-wetek-hub, rc-wetek-play2, rc-winfast-usbii-deluxe, rc-winfast, rc-x96max, rc-xbox-360, rc-xbox-dvd, rc-zx-irdec, rc-core, mc44s803, mt20xx, tda18271, tda827x, tda8290, tda9887, tuner-simple, tuner-types, xc2028, xc4000, xc5000

</details>

### Switch chips (DSA), CAN bus (19)

industrial/router hardware.

<details><summary>modules</summary>

can-dev, flexcan, m_can, m_can_platform, mcp251xfd, xilinx_can, b53_common, b53_srab, bcm-sf2, phy-can-transceiver, can-bcm, can-gw, can-raw, can, dsa_core, tag_brcm, tag_none, tag_ocelot, tag_ocelot_8021q

</details>

### PCIe/SoC Ethernet controllers (38)

no PCIe slot, no SoC MAC; all USB Ethernet adapters kept.

<details><summary>modules</summary>

ena, amd-xgbe, atl1c, bcmsysport, bnx2x, genet, macb, nicpf, thunder_bgx, thunder_xcv, hix5hd2_gmac, hnae, hns_dsaf, hns_enet_drv, hclge-common, hclge, hnae3, hns3, hns_mdio, e1000, e1000e, igb, igbvf, mvmdio, sky2, mlx4_core, mlx4_en, mlx5_core, qcom-emac, r8169, smc91x, smsc911x, dwmac-generic, dwmac-ipq806x, dwmac-qcom-ethqos, stmmac-platform, stmmac, xilinx_emac

</details>

### Ethernet PHY/MDIO for SoC MACs (16)

PHYs used inside USB adapters (ax88796b, microchip, smsc) and phylink kept.

<details><summary>modules</summary>

mdio-bcm-unimac, mdio-bitbang, mdio-cavium, mdio-gpio, mdio-thunder, pcs_xpcs, bcm-phy-lib, bcm54140, bcm7xxx, broadcom, dp83822, dp83869, dp83tg720, marvell, qca808x, xilinx_gmii2rgmii

</details>

### Wi-Fi chips other than the built-in WCN6855 (30)

PCIe/SDIO cards of other devices; ath11k kept.

<details><summary>modules</summary>

ath10k_core, ath10k_pci, ath10k_sdio, ath10k_snoc, ath12k, ath12k_wifi7, wcn36xx, brcmfmac-bca, brcmfmac, brcmfmac-cyw, brcmfmac-wcc, brcmutil, iwldvm, iwlwifi, iwlmvm, mwifiex, mwifiex_pcie, mwifiex_sdio, mwifiex_usb, mt76-connac-lib, mt76, mt7921-common, mt7921e, mt792x-lib, rsi_91x, rsi_sdio, rsi_usb, wl18xx, wlcore, wlcore_sdio

</details>

### NFC (6)

no NFC driver for oneli yet.

<details><summary>modules</summary>

nxp-nci, nxp-nci_i2c, s3fwrn5, s3fwrn5_i2c, nci, nfc

</details>

### Laptop ECs, ChromeOS (11)

Acer, Huawei, Lenovo, Qualcomm Hamoa laptops; Chromebooks.

<details><summary>modules</summary>

acer-aspire1-ec, huawei-gaokun-ec, lenovo-thinkpad-t14s, lenovo-yoga-c630, qcom-hamoa-ec, cros-ec-typec, cros_ec_chardev, cros_ec_rpmsg, cros_kbd_led_backlight, cros_typec_switch, cros_ec_ucsi

</details>

### Exotic file systems / network storage (6)

9P (VMs), UBIFS (raw flash), pNFS block layout.

<details><summary>modules</summary>

9p, blocklayoutdriver, ubifs, 9pnet, 9pnet_fd, 9pnet_virtio

</details>

### Niche network features (9)

IPVS load balancer, HSR rings, TSN schedulers.

<details><summary>modules</summary>

hsr, ip_vs, xt_ipvs, act_gate, sch_cbs, sch_etf, sch_mqprio, sch_mqprio_lib, sch_taprio

</details>

### Codecs and machine drivers of other boards (81)

SM8450-class audio (LPASS macros, WCD938x/939x, WSA883x/884x, q6apm, sm8250 card) kept.

<details><summary>modules</summary>

snd-soc-adau7002, snd-soc-ak4613, snd-soc-ak4619, snd-soc-cros-ec-codec, snd-soc-da7213, snd-soc-es7134, snd-soc-es7241, snd-soc-es8316, snd-soc-es8326, snd-soc-es8328-i2c, snd-soc-es8328, snd-soc-gtm601, snd-soc-max98090, snd-soc-max98357a, snd-soc-max98390, snd-soc-max98927, snd-soc-msm8916-analog, snd-soc-msm8916-digital, snd-soc-mt6357, snd-soc-mt6358, snd-soc-nau8315, snd-soc-nau8822, snd-soc-pcm3168a-i2c, snd-soc-pcm3168a, snd-soc-rk817, snd-soc-rl6231, snd-soc-rt5640, snd-soc-rt5645, snd-soc-rt5659, snd-soc-rt5663, snd-soc-rt5682-i2c, snd-soc-rt5682, snd-soc-rt5682s, snd-soc-sgtl5000, snd-soc-spdif-rx, snd-soc-spdif-tx, snd-soc-tas2552, snd-soc-tas571x, snd-soc-tlv320aic31xx, snd-soc-tlv320aic32x4-i2c, snd-soc-tlv320aic32x4, snd-soc-tlv320aic3x-i2c, snd-soc-tlv320aic3x, snd-soc-ts3a227e, snd-soc-wcd9335, snd-soc-wcd934x, snd-soc-wcd937x-sdw, snd-soc-wcd937x, snd-soc-wm8524, snd-soc-wm8904, snd-soc-wm8960, snd-soc-wm8962, snd-soc-wm8978, snd-soc-wsa881x, snd-soc-fsl-asrc, snd-soc-fsl-audmix, snd-soc-fsl-easrc, snd-soc-fsl-esai, snd-soc-fsl-micfil, snd-soc-fsl-sai, snd-soc-fsl-spdif, snd-soc-fsl-ssi, snd-soc-fsl-utils, snd-soc-imx-audmux, snd-soc-apq8016-sbc, snd-soc-apq8096, snd-soc-lpass-apq8016, snd-soc-lpass-cdc-dma, snd-soc-lpass-cpu, snd-soc-lpass-hdmi, snd-soc-lpass-platform, snd-soc-lpass-sc7180, snd-soc-lpass-sc7280, snd-soc-sc7180, snd-soc-sc7280, snd-soc-sc8280xp, snd-soc-sdm845, snd-soc-x1e80100, snd-soc-xlnx-formatter-pcm, snd-soc-xlnx-i2s, snd-soc-xlnx-spdif

</details>

## Kept (397)

aes-neon-blk, aes-neon-bs, af_alg, algif_rng, ccm, chacha, crypto_engine, ctr, deflate, des_generic, dh_generic, ecc, ecdh_generic, gcm, kpp, md5, sha3, sm3, sm4, sm4_generic, xts, zstd, regmap-sdw, regmap-slimbus, nbd, zram, btbcm, btintel, btmtk, btqca, btrtl, btusb, hci_uart, mhi, qcom-rng, camcc-sm8450, dispcc-sm8450, gpucc-sm8450, videocc-sm8450, cpufreq_conservative, cpufreq_powersave, governor_passive, cma_heap, system_heap, qcom_pas_tee, gpio-aggregator, gpio-regmap, gpio-shared-proxy, aux-bridge, aux-hpd-bridge, display-connector, simple-bridge, drm_client_lib, drm_display_helper, drm_dp_aux_bus, drm_dma_helper, drm_exec, drm_gpuvm, drm_kms_helper, drm_shmem_helper, drm_ttm_helper, msm, panel-edp, panel-simple, gpu-sched, ttm, hid-apple, hid-lg-g15, hid-logitech-dj, hid-logitech-hidpp, hid-logitech, hid-microsoft, hid-multitouch, i2c-hid-of-elan, i2c-hid-of, i2c-hid, uhid, i2c-algo-bit, i2c-gpio, i2c-qcom-cci, qcom-spmi-adc5, qcom-spmi-vadc, qcom-vadc-common, industrialio-triggered-buffer, kfifo_buf, ff-memless, adc-keys, gpio_keys_polled, pm8xxx-vibrator, uinput, sparse-keymap, icc-osm-l3, led-class-multicolor, leds-pwm-multicolor, leds-qcom-lpg, dm-log, dm-mirror, dm-mod, dm-region-hash, dm-zero, md-mod, cec, uvc, videobuf2-common, videobuf2-dma-contig, videobuf2-dma-sg, videobuf2-memops, videobuf2-v4l2, videobuf2-vmalloc, mc, qcom-camss, qcom-iris, venus-core, venus-dec, venus-enc, uvcvideo, v4l2-async, v4l2-cci, v4l2-dv-timings, v4l2-fwnode, v4l2-mem2mem, videodev, qcom-pm8008, fastrpc, qcom-coincell, rmnet, ipa, macvlan, macvtap, mdio, mhi_net, mii, netconsole, ax88796b, microchip, phylink, smsc, tap, asix, ax88179_178a, cdc_ether, cdc_ncm, cdc_subset, dm9601, lan78xx, mcs7830, net1080, pegasus, plusb, r8152, r8153_ecm, rtl8150, smsc75xx, smsc95xx, sr9800, usbnet, zaurus, veth, wireguard, ath, ath11k, ath11k_ahb, ath11k_pci, wwan, nvmem-rmem, nvmem_qcom-spmi-sdam, nvmem_sec_qfprom, pci-pwrctrl-pwrseq, arm_dsu_pmu, phy-qcom-qmp-combo, phy-qcom-qmp-pcie, phy-qcom-qmp-ufs, phy-qcom-snps-femto-v2, pinctrl-lpass-lpi, pinctrl-sm8450-lpass-lpi, nvmem-reboot-mode, qcom-pon, qcom_battmgr, qcom-pm8008-regulator, qcom-refgen-regulator, qcom_usb_vbus-regulator, qcom_common, qcom_pil_info, qcom_q6v5, qcom_q6v5_adsp, qcom_q6v5_mss, qcom_q6v5_pas, qcom_sysmon, reset-gpio, reset-qcom-pdc, qcom_glink_smem, rpmsg_char, rpmsg_ctrl, rtc-pm8xxx, slim-qcom-ngd-ctrl, slimbus, apr, icc-bwmon, llcc-qcom, mdt_loader, pdr_interface, pmic_glink, pmic_glink_altmode, qcom-pbs, qcom_ice, qcom_pd_mapper, qcom_pdr_msg, qcom_stats, qmi_helpers, rmtfs_mem, socinfo, spm, ubwc_config, soundwire-bus, soundwire-qcom, spi-geni-qcom, spi-qcom-qspi, spidev, qcomtee, lmh, qcom-spmi-adc-tm5, qcom-spmi-temp-alarm, thermal-generic-adc, ufs-qcom, cdc-acm, usblp, u_ether, u_serial, usb_f_acm, usb_f_ecm, usb_f_ecm_subset, usb_f_eem, usb_f_fs, usb_f_mass_storage, usb_f_ncm, usb_f_obex, usb_f_rndis, usb_f_serial, g_mass_storage, libcomposite, onboard_usb_dev, qcom_eud, ch341, cp210x, ftdi_sio, option, pl2303, usb_wwan, usbserial, uas, typec_displayport, gpio-sbu-mux, ps5169, typec_ucsi, ucsi_glink, backlight, gpio_backlight, pwm_bl, qcom-wled, qcom-wdt, btrfs, exfat, cuse, fuse, isofs, netfs, ntfs3, overlay, udf, crc-ccitt, libarc4, libblake2b, libchacha, libchacha20poly1305, libcurve25519, libdes, libmd5, libpoly1305, libsha3, libsm3, raid6_pq, xor, zstd_compress, zsmalloc, garp, mrp, psnap, stp, 8021q, bluetooth, bnep, hidp, rfcomm, br_netfilter, bridge, ip_tunnel, nf_defrag_ipv4, nf_reject_ipv4, nft_fib_ipv4, nft_reject_ipv4, tunnel4, udp_tunnel, ip6_udp_tunnel, nf_defrag_ipv6, nf_reject_ipv6, nft_fib_ipv6, nft_reject_ipv6, sit, llc, mac80211, nf_conntrack, nf_log_syslog, nf_nat, nf_tables, nft_chain_nat, nft_ct, nft_fib, nft_fib_inet, nft_masq, nft_nat, nft_reject, nft_reject_inet, x_tables, xt_LOG, xt_addrtype, xt_conntrack, xt_mark, xt_tcpudp, qrtr-mhi, qrtr-smd, qrtr-tun, qrtr, rfkill-gpio, rfkill, act_gact, act_mirred, cls_basic, cls_flower, sch_ingress, cfg80211, snd-compress, snd-ctl-led, snd-hwdep, snd-pcm-dmaengine, snd-pcm, snd-rawmidi, snd-timer, snd, snd-aloop, snd-soc-bt-sco, snd-soc-dmic, snd-soc-hdmi-codec, snd-soc-lpass-macro-common, snd-soc-lpass-rx-macro, snd-soc-lpass-tx-macro, snd-soc-lpass-va-macro, snd-soc-lpass-wsa-macro, snd-soc-simple-amplifier, snd-soc-simple-mux, snd-soc-wcd-classh, snd-soc-wcd-common, snd-soc-wcd-mbhc, snd-soc-wcd938x-sdw, snd-soc-wcd938x, snd-soc-wcd939x-sdw, snd-soc-wcd939x, snd-soc-wsa883x, snd-soc-wsa884x, snd-soc-audio-graph-card, snd-soc-audio-graph-card2, snd-soc-simple-card-utils, snd-soc-simple-card, q6adm, q6afe-clocks, q6afe-dai, q6afe, q6apm-dai, q6apm-lpass-dais, q6asm-dai, q6asm, q6core, q6prm-clocks, q6prm, q6routing, q6usb, snd-q6apm, snd-q6dsp-common, snd-soc-qcom-common, snd-soc-qcom-offload-utils, snd-soc-qcom-sdw, snd-soc-sm8250, snd-soc-core, soc-usb, soundcore, snd-usb-audio-qmi, snd-usb-audio, snd-usbmidi-lib
