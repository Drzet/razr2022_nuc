# SPDX-License-Identifier: GPL-2.0-only
# Source in a subshell before build-combined.sh. Do not mix other experiments.
# camera2, the fallback without decoder, cover and flip battery bus. The desktop
# version is options-desktop.sh. All three cameras. A sensor that does not answer is left out at run time
# (qcom_camss csiphy_ports=, done by tools/oneli-camera/oneli-camera up).
export EXTRA_PATCHES="$(cd "$(dirname "${BASH_SOURCE[0]}")/../patches" && ls camera/*.patch | tr '\n' ' ')"
export EXTRA_CONFIG="CONFIG_VIDEO_QCOM_CAMSS=m CONFIG_I2C_QCOM_CCI=m CONFIG_SM_CAMCC_8450=m CONFIG_VIDEO_HI1336=m CONFIG_VIDEO_OV32C4C=m CONFIG_VIDEO_OV50A=m CONFIG_VIDEO_DW9719=m CONFIG_VIDEO_AK7375=m CONFIG_REGULATOR_WL2864C=m CONFIG_UDMABUF=y CONFIG_LOCALVERSION=\"-dpdiag-camera2\""
