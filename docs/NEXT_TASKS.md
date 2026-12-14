# Boot · Synthetic packaging identity binding for the loader-fixup candidate

Sol coordinates. Boot6 owns a separate offline binding on `razr/boot` from `4270961e963f82f2c89f2d2526900b7181cc316d`. Pin issuing main. Reuse the [accepted N1 immutable wrapper](https://github.com/Drzet/razr2022_nuc/blob/6bc50990b5804f735cb4bba60331dfd58d206b86/scripts/package_oneli_n1.py), [calibration binding](https://github.com/Drzet/razr2022_nuc/blob/d7eb27ac51adfda74eac7a166304c1fd1a31070f/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md), [producer](https://github.com/Drzet/razr2022_nuc/blob/4270961e963f82f2c89f2d2526900b7181cc316d/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) and [Userspace binding](https://github.com/Drzet/razr2022_nuc/blob/f5803dcd1f757af45fa8ebcf7c232cd3c729e23a/docs/handoffs/2026-10-11-userspace-debian.md). Keep original N1 pins and verified images intact.

Producer is `f7de4e49f6918286f511c3d980f74737b8cc349c`, release `7.3.0-rc6-gf7de4e49f691`, [artifact 16805312634](https://github.com/Drzet/razr2022_nuc/actions/runs/49376733639/artifacts/16805312634) SHA-256 `105c76155d0220c5beb76bf00110dec07ca91a205fcdebf29312a8930f35d2f5`. Bind its exact Image, config, DTB and release manifest per the accepted producer. Bind each separately to the coordinator-qualified Debian ARM64 init identity below.

| Entry | Bytes | SHA-256 |
| --- | ---: | --- |
| Diagnostic | 712616 | `d479b2193f22eca876bba19de4e8867d2ae0f34a31d87bd93c83483e23adb634` |
| 41 s | 712632 | `e70807474fdd5cd5d6a254dc7588f2c3148bc40a349152bfc75974c21301290d` |
| 379 s | 712640 | `cde825399fc3c5645150de50d484587065034578995b85c0e17a613e4b510acd` |

Reuse separate saved-file verification and strict retained archive, unchanged non-init content, identity and format checks. Exercise synthetic cross-entry, stale-N1/Ubuntu-CI mismatch, corrupt/malformed input and tampered saved-output cases. Preserve the exact accepted template and private-input restrictions. Separately review whether the prior pre-init storage/restart/loader-argument and archive audits transfer to the new source/config/DTB delta, identifying concrete unresolved issues before private assembly. Deliver immutable source and tool pins, reproduction instructions and text CI evidence in the canonical Boot handoff.

Synthetic-only agent work. No private input or executable transfer, production image assembly, kernel rebuild, splash, handset operation, merge or promotion. Other agents remain paused. Leave B untouched.