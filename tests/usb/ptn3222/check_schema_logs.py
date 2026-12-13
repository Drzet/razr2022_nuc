#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check actual dt-validate diagnostics, including multiline negative cases."""
import argparse
from pathlib import Path

IDS = ('nxp,ptn3222', 'qcom,pmic-gpio', 'qcom,snps-eusb2-phy', 'qcom,snps-dwc3')

def check(evidence):
    for schema in IDS:
        assert not (evidence / ('schema-' + schema + '.log')).read_text().strip(), schema
    ptn = (evidence / 'negative-ptn.log').read_text()
    assert 'phy@4f (nxp,ptn3222): #phy-cells: 0 was expected' in ptn, ptn
    assert 'http://devicetree.org/schemas/phy/nxp,ptn3222.yaml' in ptn, ptn
    gpio = (evidence / 'negative-gpio.log').read_text()
    for expected in ('gpio@8800 (qcom,pm8350c-gpio): eusb2-reset-n-state:',
                     'qcom,drive-strength', '99 is not one of [0, 1, 2, 3]',
                     'http://devicetree.org/schemas/pinctrl/qcom,pmic-gpio.yaml'):
        assert expected in gpio, gpio
    print('USB_RESET_ARM64_INSTANCE_PASS: four positive schemas, two expected rejections')
    all_diagnostics = (evidence / 'all-schema.log').read_text()
    print('All-schema diagnostics:', len(all_diagnostics.splitlines()), 'lines (reported separately)')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    check(parser.parse_args().evidence)
