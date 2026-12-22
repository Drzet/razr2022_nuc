# SPDX-License-Identifier: GPL-2.0-only
# Source in a subshell before build-combined.sh. Do not mix other experiments.
export EXTRA_PATCHES="iris/0001-iris-timestamp-metadata.patch iris/0002-iris-optional-encoder-exclusion.patch iris/0003-oneli-iris2-decode.patch iris/0004-iris-session-and-power.patch iris/0005-iris-decode-order-output.patch"
# DMABUF_DEBUG (default y with DEBUG_KERNEL) hands importers a page list without
# lengths; drm/msm then maps nothing and the GPU reads empty decoder buffers.
# iris2: own release name, so the working iris1 modules stay on the phone.
export EXTRA_CONFIG='CONFIG_VIDEO_QCOM_IRIS=m CONFIG_SM_VIDEOCC_8450=m CONFIG_DEBUG_KERNEL=y CONFIG_DMABUF_DEBUG=n CONFIG_LOCALVERSION="-dpdiag-iris2"'
