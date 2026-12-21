#!/bin/bash
# Combined oneli kernel + ramdisk: everything that works as of 18 Dec 2026.
#   Boot 8 integrated DP kernel 6ae44419 (UFS, pd-mapper, disp AXI, UFS 850 MHz,
#   UBWC SM8475, DP diag, Display sink refresh)
#   + 0010 UCSI connect without CONNECT_CHANGE (USB 3 stale-state fix)
#   + 0011 GPU1 A730v3 chip id + GMU unwind, 0012 oneli DT GPU enable
#   + 0013 CDSP/SLPI, 0005 SM8475 PCIe0 PHY, 0008 WLAN_EN hog (Wi-Fi work base)
#   + 0014 PCIe0 on the DWC internal MSI (ITS MSIs never arrive)
#   + 0018 ath11k.nm_modem host-cap override parameter (default: unchanged)
# oneli-up then loads the whole stack at boot (gpucc, UFS, DSPs, battery, DP,
# USB-C, GPU, dock NIC, BT); "oneli.manual" on the cmdline stops after DSPs.
# 0019 (USB 3 via the dock), 0020 (BT address), 0021 (power key) verified on hardware 19 Dec.
# 0022 v2 (DP re-plug: link-status BAD from a work item -> compositor retrains), 0023 (BT UART20 per-pin
#   bias + max-speed, as on X13s WCN6855) and the config below are the 19 Dec batch.
# Not CONFIG_BOOT_CONFIG: the oneli FDT adapter (ARM64_ONELI_FDT_TEST) depends on !BOOT_CONFIG.
#   0024 keeps the raw bootconfig as /proc/bootconfig instead (charger mode -> oneli-charger).
# CONFIG_NETCONSOLE=m: kernel log over the dock NIC, to catch the traceless resets.
# 0026/0027 (19 Dec, lab): USB host starts after the dock enters DP alt mode (the dock
#   restarts its hub then); hub retries a timed-out connect debounce once.
# 0028 (lab): power key ignores a lone release in the first 30 s after probe (phantom press).
# 0029 (UCSI unknown-partner reset) dropped 19 Dec: the PPM ignores the reset; the in-place
#   start from charging mode avoids the stuck state. Kept in patches/ for reference.
# EXTRA_PATCHES="..." adds experiments on top; EXTRA_CONFIG="..." adds config lines.
# Needs ART=~/oneli/dp-art2 (producer 17211909316), ~/oneli/gpufw, ~/oneli/btfw.
set -euo pipefail
export KCOMMIT=6ae444199945eae07c5e3dccec9b9e6ed33e8dd1
export PATCHES="0010-ucsi-connect-without-change.patch 0011-gpu1-a730v3-gmu.patch 0012-oneli-gpu-enable.patch 0013-oneli-cdsp-slpi.patch 0005-sm8475-pcie0-phy.patch 0008-oneli-wlan-en-hog.patch 0014-oneli-pcie0-dwc-msi.patch 0018-ath11k-nm-modem-param.patch 0020-oneli-bt-bdaddr.patch 0021-oneli-pwrkey-resin.patch 0019-oneli-usb3-ss.patch 0022-msm-dp-replug-link-status-bad.patch 0023-oneli-bt-uart-pins.patch 0024-oneli-raw-bootconfig-proc.patch 0026-ucsi-defer-host-until-altmode.patch 0027-usb-hub-debounce-retry.patch 0028-pm8941-pwrkey-boot-lone-release.patch 0030-dwc3-connect-mutex-core-init.patch ${EXTRA_PATCHES:-}"
export ART=${ART:-~/oneli/dp-art2}
# Full config (19 Dec): arm64 defconfig + desktop fragment + the producer's settings.
export BASE=${BASE:-union}
# RELEASE=1 for releases: no root shell on USB serial, no ramdisk SSH, root locked.
export RELEASE=${RELEASE:-0}
export EXTRA_CONFIG="CONFIG_NETCONSOLE=m CONFIG_NETCONSOLE_DYNAMIC=y ${EXTRA_CONFIG:-}"
exec bash "$(dirname "$0")/build-lynx.sh" "$@"
