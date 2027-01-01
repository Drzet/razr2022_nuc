# Motorola razr 2022 initial board support (three RFC patches)

These are mail-format drafts of the three #181 patches, with full changelogs and a cover letter. The code changes are unchanged from the reviewed RFC; no driver/binding rival, UFS follow-up, or loader is included. Linus master verified at the same pin 4282ca8931bb8199f569bb2bb46752b22b6b31f4. No existing SM8475 base, Motorola board compatible, or Oneli DTS there. Indexed lore searches for the board and base did not find an existing submission. This cannot exclude unindexed or pending work.

The unresolved TLMM compatible is intentionally preserved from the tested downstream pair. The existing [v2 thread](https://lore.kernel.org/r/20260802-sm8475-tlmm-v2-0-a93e1d1cb53b@proton.me) proposes single compatibles, not this fallback. The [August 19–20 discussion](https://lore-kernel.gnuweeb.org/linux-arm-msm/CAMRc=McCz40maTP_MqWEdXS8OMJCM1vJrGSpa9mB5htJhcqQqw@mail.gmail.com/T/) rejects duplicating the driver just for one GPIO98 debug mux difference; it does not approve the fallback binding. Ask the maintainers in that existing context before any merge-ready series. A binding fix must not pretend to be accepted or be submitted as a competing driver. No new schema exceptions are proposed here.

## Checks

Apply the three numbered .patch files (not the cover letter) to an isolated Linux checkout at the pin:
```sh
git apply "$PATCHDIR"/000[123]-*.patch
make ARCH=arm64 DT_SCHEMA_FILES=arm/qcom.yaml dt_binding_check
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- CHECK_DTBS=y qcom/sm8475-motorola-oneli.dtb qcom/sm8450-qrd.dtb
```

Actual checks on the final files: cross GCC 14.2, kernel DTC 1.7.2, dtschema 2026.12, YAMLlint 1.38. The binding document/lint/style check returned 0 without diagnostics; both DTBs compiled and checked. Also ran literal dtbs_check with a temporary qcom Makefile filter selecting only these two DTBs; removed their two scratch build outputs first to force fresh checks, restored the Makefile afterward. Same output and exit 0. QRD clean. Oneli: expected qcom,sm8450-tlmm at compatible[0], the two-string pair too long, and no matching schema for that pair. Kbuild returns success despite warnings; **not a clean schema pass**, therefore RFC only. Checkpatch --no-signoff: 0 errors; generic new-file MAINTAINERS warnings on 2 and 3. Existing ARM/Qualcomm glob covers both files. Reverse apply and diff --check passed. No device boot or full kernel.

## Intended routing

Verified with the pinned kernel scripts/get_maintainer.pl --no-git --no-git-fallback: Bjorn Andersson <andersson@kernel.org>, Konrad Dybcio <konradybcio@kernel.org>, Abel Vesa <abelvesa@kernel.org>, Rob Herring <robh@kernel.org>, Krzysztof Kozlowski <krzk+dt@kernel.org>, Conor Dooley <conor+dt@kernel.org>, linux-arm-msm@vger.kernel.org, devicetree@vger.kernel.org, linux-kernel@vger.kernel.org. Courtesy original contributors Danila Tikhonov and Esteban Urrutia; recheck current recipient list and their preferred addresses before actual approved communication.

## Credits and human gates

The sources and licences are unchanged from [the reviewed upstream RFC](../../upstream-dt-rfc/README.md). GPIO exclusions and reserved-memory changes checked against public Motorola source, but actual runtime backing and real-board boot remain unverified. Danila's copyright and BSD-3-Clause retained; the native board reduction is BSD-3-Clause; Linux binding/Makefile follow their existing licence. Neither the Motorola DT sources nor firmware or private data are reproduced here. No fabricated authors, Signed-off-by, Tested-by or Reviewed-by. The placeholder From line must be replaced with actual human ownership after review. Cover letter and individual changelogs disclose OpenAI assistance; follow [kernel tool-generated content guidance](https://github.com/torvalds/linux/blob/4282ca8931bb8199f569bb2bb46752b22b6b31f4/Documentation/process/generated-content.rst) and [coding assistant roles](https://github.com/torvalds/linux/blob/4282ca8931bb8199f569bb2bb46752b22b6b31f4/Documentation/process/coding-assistants.rst).

No mail, no integration, no handset, no selection. Way back: discard the isolated checkout. No active recipe is changed.
