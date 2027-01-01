# Xi Zhang's CTL cleanup: apply-only check (1 January 2027)

Issue [#177, coordinator decision](https://github.com/Drzet/razr2022_nuc/issues/177#issuecomment-8280528001). This is a source review only, not a patch delivery, selection, kernel build, or permission to test on the phone.

## Exact inputs and outcome

Public Xi Zhang v2 series, 26 October 2026: [thread](https://lore-kernel.gnuweeb.org/dri-devel/20261208183645.15030-1-zhongyuan026%40gmail.com/T/). The four messages remain Xi's work, not new project patches. Received their raw public messages and extracted the patch parts with git mailinfo; the Git patch IDs below identify the actual diffs, independently of mail headers. Tested in a disposable checkout of Drzet/linux `oneli/margay5` commit `b375c39501bfea8bb2bd30c37b9336eb9291a0f4`, tree `e9734067f7b1fe86c27b2997c4a239bb9d1f8353`.

Reversed the exact existing [Oneli master-only CTL adaptation](../cover-display/0002-dpu-cmd-encoder-ctl-cleanup.patch) first; reverse check and apply passed without changing other work. Then checked and applied the four public patches consecutively:

| Patch | Purpose | Stable patch ID | Result |
|---|---|---|---|
| [2/6](https://lore.kernel.org/dri-devel/20261026-msm-dpu-res-clean-v2-2-3d864435186e@gmail.com/) | cache old layer mixers for cleanup | `ca5ae95f5f6d4f9637ddb64ab58e9c5b649d910a` | exact apply |
| [3/6](https://lore.kernel.org/dri-devel/20261026-msm-dpu-res-clean-v2-3-3d864435186e@gmail.com/) | shared command-mode cleanup | `5a572909d496019b838e7274083da67bfa4cc401` | exact apply |
| [4/6](https://lore.kernel.org/dri-devel/20261026-msm-dpu-res-clean-v2-4-3d864435186e@gmail.com/) | dither cleanup across pingpongs | `dd1da32d45a831f803106b82b642dec5f45f554f` | exact apply |
| [6/6](https://lore.kernel.org/dri-devel/20261026-msm-dpu-res-clean-v2-6-3d864435186e@gmail.com/) | reset common DSC setting on disable | `779623dfe1d1f9c2576e712b55935ea5512d0866` | exact apply |

All four passed forward checks and application in this order; Git diff --check clean. The final source differs from the original Margay5 in three expected files: dpu_encoder.c (+/-), dpu_encoder_phys_cmd.c (replacement of local adaptation), dpu_hw_dsc_1_2.c (+1); 41 insertions, 38 deletions. No mechanical rebase or manual edits required. Reverse order 6,4,3,2 and reapply the exact local adaptation: all checks passed and Git diff/status returned clean on the original pin.

## Omitted patches and boundaries

1 and 5 were checked but not applied before the selected series. Both still apply forward to the tested Margay5 (reverse checks fail). They are not already present byte-for-byte; omission is an explicit scope choice, **not** a claim that the bugs are fixed in the current kernel. Xi 1 clears stale CWB/DSC slots when topology shrinks; Xi 5 forces modeset when color management changes. Dmitry Baryshkov's [SMMU fault dumps v5 series](https://lkml.iu.edu/hypermail/linux/kernel/2610.2/19682.html), patches 5, 8 and 9, covers overlapping lifetime and resource reassignment issues; do not stack the two solutions blindly. Current Margay6 also still shows the old CWB/DSC loops and CTM-only condition. A future selection must decide and test the SMMU fixes separately; 2,3,4,6 have no textual dependency on 1,5, but a successful apply is not proof of runtime independence.

The Xi series has reported SM8550 hardware evidence ([December test in thread](https://lore-kernel.gnuweeb.org/dri-devel/20261208183645.15030-1-zhongyuan026%40gmail.com/T/)); it is not an Oneli result. The important behavior is old-versus-new resource ownership during atomic disable. Patch 2 must accompany 3. Shared CTL and dual physical encoder teardown, repeated reset/flush ordering, resource shrink and DSC/dither lifetimes remain gates for later hardware work. No build of Xi's series, no compile, no real atomic/DRM test, no handset. Question to Veera remains unsent. Row 12 remains held for dock reset #44.

## Reproduction (scratch only)

Fetch those four archived `/raw` messages into local files 2.eml, 3.eml, 4.eml, 6.eml (not into the project). Use a new disposable Linux checkout at the exact pin. Set ADAPT to the absolute path of the currently attributed local CTL adaptation, MAILDIR to the absolute mail folder. First verify `git rev-parse HEAD HEAD^{tree}` and clean status. Then run:

```sh
git apply -R --check "$ADAPT"
git apply -R "$ADAPT"
for i in 2 3 4 6; do git mailinfo "$MAILDIR/$i.msg" "$MAILDIR/$i.patch" < "$MAILDIR/$i.eml" && git apply --check "$MAILDIR/$i.patch" && git apply "$MAILDIR/$i.patch" || break; done
git diff --check
```

Check each extracted patch ID against the table. Way back: reverse the four applied patches and reapply ADAPT, or discard the scratch checkout. On a future approved trial use a separately selected and built kernel; only the owner may report observed results to the existing series. No mail or contact was performed. No external patch content, logs, binaries or firmware added to this repository. Attribution unchanged: Xi Zhang, GPL-2.0-only DPU source. This note GPL-2.0-or-later.
