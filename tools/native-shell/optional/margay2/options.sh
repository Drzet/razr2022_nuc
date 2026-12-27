# SPDX-License-Identifier: GPL-2.0-only
# margay1, unchanged, plus what the coordinator chose on 26 December 2026: the dark inner screen (0001 to 0004),
# recovery of the graphics chip (0005, 0006), decoder (0007, 0008), temperature alarm (0009), early DSP
# messages (0010), failed display clocks (0011), core voltage for the storage (0012, 0013).
# Then the built-in sound from ../sound/add.sh: nine patches, four settings. Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay1/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-margay1"'* ]] || { echo "STOP: this base is not margay1" >&2; exit 1; }
M=../optional/margay2
for p in 0001-clk-qcom-dispcc-sm8450-Fix-disp_cc_mdss_mdp_clk_src- \
  0002-clk-qcom-alpha-pll-Check-Lucid-Ole-PLL-status-before \
  0003-panel-oneli-inner-power-off-before-the-first-start \
  0004-panels-oneli-brightness-only-while-on \
  0005-drm-msm-a6xx-cold-boot-after-a-hang \
  0006-drm-msm-a6xx-bound-coredump-wait \
  0007-media-iris-keep-the-error-state \
  0008-media-iris-reset-AHB-bridge \
  0009-thermal-qcom-spmi-temp-alarm-map-indexing \
  0010-rpmsg-glink-hold-early-messages \
  0011-drm-msm-dsi-propagate-clock-failures \
  0012-ufs-qcom-850-MHz-is-the-top-gear \
  0013-sm8475-ufs-core-voltage; do EXTRA_PATCHES+=" $M/$p.patch"; done
export EXTRA_PATCHES
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay1/-margay2}"
unset M p
source "$(dirname "${BASH_SOURCE[0]}")/../sound/add.sh"
