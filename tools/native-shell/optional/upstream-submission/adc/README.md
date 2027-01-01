# ADC7 conversion timeout (separate IIO review draft)

Source-only draft at Linus 4282ca8931bb8199f569bb2bb46752b22b6b31f4, current master at the time checked. Not selected, not a phone recipe. The old project patch was written with Claude (see [58e4bb2](https://github.com/Drzet/razr2022_nuc/commit/58e4bb2fdeb2024ba3bfe96f70610716ff995a60)). The exact introduction of the unchecked wait was [082111e55905](https://github.com/torvalds/linux/commit/082111e559055de66da41303b15958c494c1b984) by Jishnu Prakash; the verified Fixes tag names it.

Review exposed a regression risk in the old patch: the original unchecked timeout is 10 ms but [the upstream driver](https://github.com/torvalds/linux/blob/4282ca8931bb8199f569bb2bb46752b22b6b31f4/drivers/iio/adc/qcom-spmi-adc5.c) and [binding](https://github.com/torvalds/linux/blob/4282ca8931bb8199f569bb2bb46752b22b6b31f4/Documentation/devicetree/bindings/iio/adc/qcom,spmi-vadc.yaml) permit settling delays through 128000 microseconds. The public downstream fix [614a7289926c](https://github.com/MotorolaMobilityLLC/kernel-msm/commit/614a7289926cb19ea7dfd8dec64498778bc19a04), "iio: qcom-spmi-adc5: Handle EOC properly", by Subbaraman Narayanamurthy, documents queued arbiter requests and the 500 ms PBS failure interval. This is the origin of the 501 ms deadline and EOC check. It is an adaptation with the source credited, not a novel timing calculation. The independently upstream ADC5 Gen3 driver also uses 501 ms.

The patch keeps conversion-fault priority, returns -ETIMEDOUT on no completion and -EIO on missing EOC, skips the data read and scaling on error, and preserves successful conversion. It does not claim to resolve every possible late-interrupt race. Actual Oneli missing IRQs causing the abnormal thermistor reading are **not recorded**; the patch is a generic correctness fix, not a proven thermal fix. A worst-case failed read now holds the ADC mutex longer. Live affected-device regression testing and maintainer feedback remain useful before selecting it for stable or the phone.

## Independent host checks

Use a fresh scratch Linux checkout of the pin. Save the original C file, apply the patch, run the source-level fault injector, then cross-compile only the changed object:
```sh
cp drivers/iio/adc/qcom-spmi-adc5.c /tmp/adc-baseline.c
git apply "$PATCHDIR/0001-adc7-conversion-timeout.patch"
python3 "$PATCHDIR/test-conversion.py" --baseline /tmp/adc-baseline.c --candidate drivers/iio/adc/qcom-spmi-adc5.c
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- drivers/iio/adc/qcom-spmi-adc5.o
```

Actual tests passed on the pinned checkout. The host test extracts the real adc7_do_conversion(), adc_read_raw_common(), and adc7_read_raw() definitions and substitutes register access, conversion configuration, completion, mutex and scaling functions. Baseline reproduces stale sample on missing completion and EOC clear. Candidate returns errors rather than reading or scaling stale data; modeled completion at 16, 128 and 500 ms succeeds, and 502 ms/no completion fails. Six other success/error cases retain their prior return and unlock behavior. The modeled times are not physical timing measurements. The final ARM64 driver object compiled successfully. The earlier project [KUnit register model](../../thermal/adc7-timeout-test.c) remains available but was not run here (would build a UML kernel). No complete kernel build or board test. Checkpatch reported 0 errors; its only warning with --no-signoff was the missing historical Fixes commit from the shallow clone. The commit was independently checked by full SHA.

Current Linus source still ignores the timeout; indexed lore searches did not find an equivalent submitted correction. Patchwork access was blocked, so no exhaustive pending-patch claim. Recheck IIO maintainer tree/patchwork before actual posting, and add stable Cc only if human review supports it.

Recipients from pinned scripts/get_maintainer.pl (no git history): Jonathan Cameron <jic23@kernel.org>; David Lechner <dlechner@baylibre.com>; Nuno Sá <nuno.sa@analog.com>; Andy Shevchenko <andy@kernel.org>; linux-iio@vger.kernel.org; linux-arm-msm@vger.kernel.org. Include linux-kernel@vger.kernel.org and consult original contributors as appropriate. Recompute from the final signed patch.

Human review gate: the From identity is intentionally a non-deliverable placeholder, not a claimed human author. Do not copy the old AI sign-off, the downstream author's DCO or any test tag. Human submitter verifies provenance, DCO and actual test claims, then signs in their own identity if justified. AI-assisted original and adaptation disclosed in the changelog; no mail was sent. GPL-2.0 driver patch (file SPDX; GPL-2.0-only), GPL-2.0-or-later host test and this README.
