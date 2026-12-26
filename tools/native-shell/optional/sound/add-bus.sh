# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# The loudspeakers' bus, for the kernel after the margay2 of 26 December (image 3492aa87). Source it after ../margay2/options.sh, which has add.sh. No new setting, no new module.
[[ $EXTRA_PATCHES == *sound/0004-oneli-loudspeakers-and-microphones.patch* && $EXTRA_PATCHES != *sound/0005-* ]] || { echo "STOP: this base does not go with the bus patches" >&2; exit 1; }
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/sound/0005-soundwire-qcom-no-clock-stop.patch ../optional/sound/0006-wsa883x-init-on-runtime-resume.patch ../optional/sound/0007-oneli-loudspeaker-bus-no-clock-stop.patch"
