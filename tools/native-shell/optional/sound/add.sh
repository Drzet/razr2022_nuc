# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# Built-in sound for margay2. Source it after ../margay1/options.sh. ../audio/0002 (card and DisplayPort link) must be in the list already, it is since in3.
[[ $EXTRA_PATCHES == *audio/0002-oneli-dp-sound-card.patch* && $EXTRA_CONFIG != *CONFIG_QCOM_APR=* ]] || { echo "STOP: this base does not go with the sound" >&2; exit 1; }
export EXTRA_PATCHES="$EXTRA_PATCHES 0031-q6apm-q6prm-guard-callbacks-before-drvdata.patch 0032-q6apm-clear-g_apm-on-remove.patch 0033-q6dsp-lpass-clocks-drvdata-before-register.patch ../optional/dp-sound/0034-upstream-publish-gpr-callback-before-client-probe.patch optional/0035-apr-clean-up-failed-service-registrations.patch ../optional/sound/0001-pm-clk-report-clock-enable-failures.patch ../optional/sound/0002-q6apm-dai-report-periods-outside-the-answer-thread.patch ../optional/sound/0003-q6apm-dai-report-the-whole-position.patch ../optional/sound/0004-oneli-loudspeakers-and-microphones.patch"
export EXTRA_CONFIG="$EXTRA_CONFIG CONFIG_QCOM_APR=m CONFIG_SND_SOC_QDSP6=m CONFIG_SND_SOC_SC8280XP=m CONFIG_SOUNDWIRE_QCOM=m"
