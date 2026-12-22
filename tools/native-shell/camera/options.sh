# SPDX-License-Identifier: GPL-2.0-only
# Source in a subshell before build-combined.sh. Do not mix other experiments.
# CAMERA_FRONT=1 adds the inner camera. Its link (D-PHY, 4 lanes, 0x10) is
# confirmed by the stock file, but test the ultrawide alone first: one sensor
# that does not answer hides every camera (docs/handoffs/oneli-camera.md).
export EXTRA_PATCHES="$(cd "$(dirname "${BASH_SOURCE[0]}")/../patches" && ls camera/*.patch | grep -v inner-c | tr '\n' ' ')"
if [ "${CAMERA_FRONT:-0}" = 1 ]; then
  EXTRA_PATCHES="$EXTRA_PATCHES $(cd "$(dirname "${BASH_SOURCE[0]}")/../patches" && ls camera/*inner-c*.patch)"
  _v=camera1f
else
  _v=camera1
fi
export EXTRA_CONFIG="CONFIG_VIDEO_QCOM_CAMSS=m CONFIG_I2C_QCOM_CCI=m CONFIG_SM_CAMCC_8450=m CONFIG_VIDEO_HI1336=m CONFIG_VIDEO_OV32C4C=m CONFIG_VIDEO_DW9719=m CONFIG_REGULATOR_WL2864C=m CONFIG_UDMABUF=y CONFIG_LOCALVERSION=\"-dpdiag-$_v\""
unset _v
