#!/bin/bash
# Combined oneli kernel + ramdisk: everything that works as of 18 Dec 2026.
#   Boot 8 integrated DP kernel 6ae44419 (UFS, pd-mapper, disp AXI, UFS 850 MHz,
#   UBWC SM8475, DP diag, Display sink refresh)
#   + 0010 UCSI connect without CONNECT_CHANGE (USB 3 stale-state fix)
#   + 0011 GPU1 A730v3 chip id + GMU unwind, 0012 oneli DT GPU enable
#   + 0013 CDSP/SLPI, 0005 SM8475 PCIe0 PHY, 0008 WLAN_EN hog (Wi-Fi work base)
#   + 0014 PCIe0 on the DWC internal MSI (ITS MSIs never arrive)
#   + 0015 ath11k WCN6855 hw2.1 cold boot calibration (experiment; ath11k.cold_boot_cal=0 = off)
#   + 0017 ath11k WCN6855 hw2.1 num_vdevs 3, no dual station (phone fw asserts after vdev create)
# oneli-up then loads the whole stack at boot (gpucc, UFS, DSPs, battery, DP,
# USB-C, GPU, dock NIC, BT); "oneli.manual" on the cmdline stops after DSPs.
# Needs ART=~/oneli/dp-art2 (producer 17211909316), ~/oneli/gpufw, ~/oneli/btfw.
set -euo pipefail
export KCOMMIT=6ae444199945eae07c5e3dccec9b9e6ed33e8dd1
export PATCHES="0010-ucsi-connect-without-change.patch 0011-gpu1-a730v3-gmu.patch 0012-oneli-gpu-enable.patch 0013-oneli-cdsp-slpi.patch 0005-sm8475-pcie0-phy.patch 0008-oneli-wlan-en-hog.patch 0014-oneli-pcie0-dwc-msi.patch 0015-ath11k-wcn6855-coldboot-cal.patch 0017-ath11k-wcn6855-phone-vdevs.patch"
export ART=${ART:-~/oneli/dp-art2}
exec bash "$(dirname "$0")/build-lynx.sh" "$@"
