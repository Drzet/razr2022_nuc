# SPDX-License-Identifier: GPL-2.0-only
# iris3 (Iris2 + thermal + flip battery) plus the cover display. Source in a subshell before
# build-combined.sh. This is the complete list: do not source the options.sh of
# Iris, thermal or pack-telemetry as well, each of them replaces both variables.
# Left out on purpose: pack-telemetry 0002 and CONFIG_DEBUG_FS, the event tracer.
export EXTRA_PATCHES="iris/0001-iris-timestamp-metadata.patch iris/0002-iris-optional-encoder-exclusion.patch iris/0003-oneli-iris2-decode.patch iris/0004-iris-session-and-power.patch iris/0005-iris-decode-order-output.patch ../optional/thermal/patches/0001-oneli-board-thermistors.patch ../optional/thermal/patches/0002-adc7-report-timeout.patch ../optional/pack-telemetry/patches/0001-oneli-flip-i2c-bus.patch ../optional/cover-display/0001-oneli-cover-display.patch ../optional/cover-display/0002-dpu-cmd-encoder-ctl-cleanup.patch"
# A release name of its own: modules are installed by name, a reused one would
# replace the working iris2 set on the phone. Plain iris3 stays free for its own branch.
export EXTRA_CONFIG='CONFIG_VIDEO_QCOM_IRIS=m CONFIG_SM_VIDEOCC_8450=m CONFIG_DEBUG_KERNEL=y CONFIG_DMABUF_DEBUG=n CONFIG_QCOM_SPMI_ADC5=m CONFIG_ARM64_AMU_EXTN=y CONFIG_I2C_CHARDEV=y CONFIG_BACKLIGHT_CLASS_DEVICE=m CONFIG_DRM_PANEL_ONELI_COVER=m CONFIG_LOCALVERSION="-dpdiag-iris3-cover3"'
