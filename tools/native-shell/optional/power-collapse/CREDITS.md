# Optional interconnect correction

[0001](0001-propagate-bcm-errors.patch) carries Lee Youngjoon's [upstream Linux change](https://github.com/torvalds/linux/commit/29087cfa60d2ecb03d52d82f007ab4e675797007) to drivers/interconnect/qcom/icc-rpmh.c, GPL-2.0-only. Reviewed by Konrad Dybcio, applied upstream by Georgi Djakov. The hunk is unchanged. The local description covers the backport only.

[Evidence and trial gate](../../../../docs/evidence/power-collapse-audit.md) · #137

## Cape retained-window decoder

Original offline decoder, GPL-2.0-only. Layout and DRV order from [Motorola kernel-msm](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/a509c5f71831/drivers/soc/qcom/sys_pm_vx.c) and 9511d6b2dc46, The Linux Foundation and Qualcomm Innovation Center, Inc. No vendor driver or firmware bundled.
