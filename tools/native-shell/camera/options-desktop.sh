# SPDX-License-Identifier: GPL-2.0-only
# The installed Iris3-cover2 desktop plus all three cameras. Source in a subshell
# before build-combined.sh; tools/oneli-camera/build-set does that.
# The desktop's own list is taken from its file, so both cannot drift apart.
# options.sh (camera2, without decoder, cover and flip bus) stays the fallback.
_n="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$_n/optional/monitoring/options.sh"
[ "$(wc -w <<< "$EXTRA_PATCHES")" = 9 ] && [[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-dpdiag-iris3-cover2"'* ]] || { echo "STOP: this base is not Iris3-cover2" >&2; exit 1; }
# 0019 is not needed here: Iris3-cover2 already switches DMABUF_DEBUG off.
export EXTRA_PATCHES="$EXTRA_PATCHES $(cd "$_n/patches" && ls camera/*.patch | grep -v /0019- | tr '\n' ' ')"
# "-dpdiag-iris3-" stays in the name because the decoder check asks for it.
export EXTRA_CONFIG="${EXTRA_CONFIG/-iris3-cover2/-iris3-cover2-camera3} CONFIG_VIDEO_QCOM_CAMSS=m CONFIG_I2C_QCOM_CCI=m CONFIG_SM_CAMCC_8450=m CONFIG_VIDEO_HI1336=m CONFIG_VIDEO_OV32C4C=m CONFIG_VIDEO_OV50A=m CONFIG_VIDEO_DW9719=m CONFIG_VIDEO_AK7375=m CONFIG_REGULATOR_WL2864C=m CONFIG_UDMABUF=y"
unset _n
