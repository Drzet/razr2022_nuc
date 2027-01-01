# DPU: keep looking for a DSC with matching pingpong parity

Independent upstream source-review candidate for #177, audit row 61 (not PR #61). Current Linus master verified at 4282ca8931bb8199f569bb2bb46752b22b6b31f4. No selected recipe, handset image or upstream posting.

The resource manager checks matching even/odd indices. On a mismatch the non-paired helper aborts, even if a later suitable DSC is free. The minimal one-line change keeps the same pingpong cursor while moving to the next DSC. Count and cursor advance only when allocated; exhaustion retains -ENAVAIL. It does not change the separate paired helper, allocation ordering, or atomic state lifetime. A greedy ascending search is not a general non-monotone assignment solver; that is outside this fix. Existing partial allocation on failed atomic checks is unchanged.

## Provenance and evidence

- The defect entered with [858ddb64f1ff](https://github.com/torvalds/linux/commit/858ddb64f1fffb95c411564bc10f79be5e8cc30d), "drm/msm/dpu: improve DSC allocation" by Kuogee Hsieh ([original list submission](https://lore.kernel.org/r/1702580172-30606-1-git-send-email-quic_khsieh@quicinc.com)). The pinned current driver still returns at the mismatch. Fixes tag verified independently by the full commit SHA.
- Original project change [ca15f18d023c](https://github.com/Drzet/razr2022_nuc/commit/ca15f18d023c70f783defef51b000ab2702d9653), written with Claude (24 Dec), says from reading code, not seen on hardware. Original comment about odd pingpong removed because the issue is symmetric. Underlying `dpu_rm.c` SPDX GPL-2.0-only.
- [24 December combined display trial](https://github.com/Drzet/razr2022_nuc/commit/015e1669e4b30b101da76b3e75f1f063db321f9c) showed both the cover and inner screens lighting in both orders; [combined acceptance](https://github.com/Drzet/razr2022_nuc/commit/d6d916c7084d8b310646c5d0c5b9d5fdffa73295). Actual PP/DSC index pairs and isolated before/after failure of this patch are **not recorded**. Do not attribute the entire display recovery to this change.
- Public indexed lore searches for the allocator symbols and odd pingpong found no duplicate correction. This is not exhaustive evidence of all pending work; check current DRM/MSM maintainer tree and list before posting.

## Verification

Run in a separate clean checkout at the pin, with this folder as PATCHDIR:
```sh
cp drivers/gpu/drm/msm/disp/dpu1/dpu_rm.c /tmp/dpu-rm-baseline.c
git apply "$PATCHDIR/0001-dsc-pingpong-parity.patch"
python3 "$PATCHDIR/test-dsc.py" --baseline /tmp/dpu-rm-baseline.c --candidate drivers/gpu/drm/msm/disp/dpu1/dpu_rm.c
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- W=1 KCFLAGS=-Werror drivers/gpu/drm/msm/disp/dpu1/dpu_rm.o
```

Actual test passed: six real functions extracted from each source (reservation ownership, pingpong search, parity check, non-paired and paired allocators, dispatcher). Host C fixture populates a four-PP/four-DSC subset within the pinned enum-sized arrays. Every 16 PP ownership × 16 DSC availability × 1/2/4 requested masks, repeated for absent and foreign-owned unavailable DSCs: 1536 non-paired scenarios, 342 baseline successes and 498 candidate successes. All 342 prior successful allocations identical, 156 additional valid ordered assignments, no wrong parity or foreign ownership changed. Explicit odd initial PP, even PP with DSC0 unavailable, no-match exhaustion and missing PP. A further 1024 paired cases have identical complete outcomes. This exercises the extracted code, not a Linux DRM atomic commit, hardware, DSC programming or physical screen; no claim of runtime proof. GCC 14.2 ARM64 targeted object compiled with W=1 and KCFLAGS=-Werror. Git apply reverse check and diff --check pass. Checkpatch --no-signoff: 0 errors; only shallow checkout unknown historical Fixes commit warning, full SHA independently verified.

## Routing and review gates

Pinned scripts/get_maintainer.pl --no-git --no-git-fallback: Rob Clark <robin.clark@oss.qualcomm.com>, Dmitry Baryshkov <lumag@kernel.org>; reviewers Abhinav Kumar <abhinav.kumar@linux.dev>, Jessica Zhang <jesszhan0024@gmail.com>, Sean Paul <sean@poorly.run>, Marijn Suijten <marijn.suijten@somainline.org>; DRM maintainers David Airlie <airlied@gmail.com>, Simona Vetter <simona@ffwll.ch>; linux-arm-msm@vger.kernel.org, dri-devel@lists.freedesktop.org, freedreno@lists.freedesktop.org. Courtesy original author Kuogee Hsieh. Recompute from the final signed patch.

Human submitter must replace the deliberately invalid placeholder From, review changes and test claims, and provide their own DCO if justified. Preserve AI-assisted origin and current adaptation/test disclosure. No fictional Tested-by, Reviewed-by or Signed-off-by. No hardware run for this review. Way back: discard the isolated checkout. No release, CI, posting or handset operation. Host test and README GPL-2.0-or-later.
