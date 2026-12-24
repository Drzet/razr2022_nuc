# Integration ledger · 23 December 2026

Current review: [23 December decisions and all 35 branch tips](INTEGRATION-2026-12-23.md). The earlier 20-tip inventory below is historical. Camera, fingerprint, P, T, G, U, R and Iris now have separate records. No archive or deletion decision follows from reachability alone.

## 22 December review

Scope is Drzet/razr2022_nuc. No kernel refs, tags, private images or branches were deleted. Branch names can move. The links below preserve the **observed tips**. Ahead counts use GitHub commit ancestry, not file similarity. Zero means the tip is reachable. Recheck before deleting.

## Integration path

1. Owner review against main [ffad8f70ee](https://github.com/Drzet/razr2022_nuc/commit/ffad8f70ee368bf021071ad377225b9bd6dd4c69). The preparation tree [3c65e0f8fb](https://github.com/Drzet/razr2022_nuc/commit/3c65e0f8fb5c303c55a6620f29454fe39a1ee3eb) contains 74 commits beyond that main, including the native line, video candidates, ARM64 host changes, PR 21, PR 23 and corrected controls. These commits include executable code and workflows. The coordinator reconciliation on top changes documentation only.
2. The ports review and WireGuard note were each added by a separate merge retaining the original parent. Their historical proposals are superseded where [STATUS](STATUS.md), [queue](NEXT_TASKS.md) or [cold handoff](handoffs/oneli-cold-start-prep-2026-12-22.md) record later evidence.
3. Prefer a merge commit retaining ancestry after Claude's independent review and owner acceptance. A squash would invalidate the containment-based cleanup list. Do not also apply individual patches from the same branches. Review workflow triggers and release defaults before merging. No installed image is derived from this PR by implication.
4. Only the owner prunes. Check the live head against the pinned SHA, merged ancestry, outstanding PR dependencies, named links and any local-only work. Preserve a tag for any tip needed outside main before deletion. If a tip moves or a dependency is unresolved, retain it. Keep active development branches even if their recorded tips are already merged.

## Branch inventory

A = contained in observed main, candidate after dependency checks. B = wait for ancestry-preserving integration and PR resolution. C = retain, active or a dependency. D = divergent evidence, retain pending archival review. The integration branch itself stays until its PR is resolved.

| Branch | Tip | Ahead of main | Disposition |
|---|---|---:|---|
| `astra/cold-start-review-20261222` | [8b1bf5e700](https://github.com/Drzet/razr2022_nuc/commit/8b1bf5e7002bdefa3dc0458ea6c40ef9f6124c79) | 70 | B |
| `astra/oneli-acceleration-status-4af0719` | [6eeaafbe42](https://github.com/Drzet/razr2022_nuc/commit/6eeaafbe423a302c176ed25b4f68e297a4dc7e03) | 3 | D |
| `astra/oneli-boot-recovery` | [33078f7433](https://github.com/Drzet/razr2022_nuc/commit/33078f7433cb0ba6443c3d335a9fbb5c992e2ca3) | 1 | B |
| `astra/oneli-cat5-build` | [053610c588](https://github.com/Drzet/razr2022_nuc/commit/053610c588a97452f8eced8501103b1e7956bf7a) | 53 | B |
| `astra/oneli-video-integration` | [e347257baa](https://github.com/Drzet/razr2022_nuc/commit/e347257baac4f7b678a8e2cceee32d21889ea63a) | 48 | B |
| `astra/oneli-wifi-coordination` | [04acd0c4ac](https://github.com/Drzet/razr2022_nuc/commit/04acd0c4ac1869758d4ce5dff47985353123a499) | 0 | A |
| `claude/cold-start-prep` | [3c65e0f8fb](https://github.com/Drzet/razr2022_nuc/commit/3c65e0f8fb5c303c55a6620f29454fe39a1ee3eb) | 74 | C |
| `claude/handoff-delay` | [7bee04e010](https://github.com/Drzet/razr2022_nuc/commit/7bee04e0108edd2349dc249dc4691dfbc6c863e6) | 65 | C |
| `claude/native-shell` | [7f6612e684](https://github.com/Drzet/razr2022_nuc/commit/7f6612e6842626d886f27bbd9b9e4746c4dbce49) | 62 | C |
| `claude/notes` | [c5925c1b1a](https://github.com/Drzet/razr2022_nuc/commit/c5925c1b1a08d72e02c8e3cd77845ac4c11d1f10) | 0 | A |
| `claude/oneli-fingerprint` | [9a3461843d](https://github.com/Drzet/razr2022_nuc/commit/9a3461843da956977bd361db2af9f8e2507e3f9a) | 2 | C |
| `claude/sm8475-ports-review` | [217f186b2c](https://github.com/Drzet/razr2022_nuc/commit/217f186b2c4cf07b84f874b5f3d690f59a6c7667) | 63 | B |
| `docs/oneli-hardware-status-2026-12-19` | [a1cee053ad](https://github.com/Drzet/razr2022_nuc/commit/a1cee053ad0984a3c65dde7823ea830eb3462973) | 1 | D |
| `kot/docs-oneli-wireguard-policy-routing` | [570884934b](https://github.com/Drzet/razr2022_nuc/commit/570884934b63ab354832bcfd9f2c2a1461232d0c) | 1 | B |
| `kot/oneli-wifi-docked-2026-12-20` | [b579466eda](https://github.com/Drzet/razr2022_nuc/commit/b579466eda57f1ca40772feeb72598dabc44c149) | 0 | A |
| `main` | [ffad8f70ee](https://github.com/Drzet/razr2022_nuc/commit/ffad8f70ee368bf021071ad377225b9bd6dd4c69) | 0 | C |
| `sol/oneli-iris` | [c0b69acd67](https://github.com/Drzet/razr2022_nuc/commit/c0b69acd676a9a539f42e1732a295a35eb37cca8) | 44 | B |
| `sol/oneli-video-userspace` | [f6f86ebe70](https://github.com/Drzet/razr2022_nuc/commit/f6f86ebe70a3b02f5bbb5ba8a57863209047a1ac) | 39 | B |
| `sol/oneli-wifi-analysis` | [88bb9b91b3](https://github.com/Drzet/razr2022_nuc/commit/88bb9b91b30d5b48d099917dc4862ecec8322599) | 2 | D |
| `sol/oneli-wifi-kit` | [8dfc1913cb](https://github.com/Drzet/razr2022_nuc/commit/8dfc1913cbb9481b265624bcd60cc38159414914) | 9 | D |

Camera work is owner-reported and protected. No camera-specific tip appeared among these 20 branches. Confirm its repository and pin with its agent before any shared-resource integration. Fingerprint work stays separate. No absence of a branch implies an agent has stopped.

Divergent work: [19 December status](https://github.com/Drzet/razr2022_nuc/blob/a1cee053ad0984a3c65dde7823ea830eb3462973/docs/HARDWARE_STATUS.md) is historical. Preserve its distinct cross-document edits. [Wi-Fi analysis](https://github.com/Drzet/razr2022_nuc/blob/88bb9b91b30d5b48d099917dc4862ecec8322599/docs/handoffs/wifi-analysis.md) and [toolkit](https://github.com/Drzet/razr2022_nuc/blob/8dfc1913cbb9481b265624bcd60cc38159414914/docs/handoffs/wifi-kit.md) carry unique material. Preserve them outside the default installation. PR 22 has unique history and remains class D.

## PR and issue triage

PRs remain open at audit time. Use the following disposition after integration. Check live status before closing. Do not count a superseded assignment as a completed hardware test.

| PR | Disposition |
|---|---|
| [20](https://github.com/Drzet/razr2022_nuc/pull/20) | WireGuard note retained in full. Confirm live routing separately. |
| [21](https://github.com/Drzet/razr2022_nuc/pull/21) | Boot fallback already in native history. Avoid applying twice. It did not settle the cold loop. |
| [22](https://github.com/Drzet/razr2022_nuc/pull/22) | Preserve Vulkan and Iris observations and firmware inventory. Supersede the proposed Sol dispatch with actual deliveries. Retain original tip. |
| [23](https://github.com/Drzet/razr2022_nuc/pull/23) | Targets claude/handoff-delay. Its queue is completed at offline scope. Section 6 survives. Resolve this PR before retiring either ref. |

Open issue numbers refer to this repository. The historical requests remain evidence. No old queue restarts automatically.

| Issue | Decision for reconciliation |
|---|---|
| #3 DP AUX and graph | Superseded for working dock. Preserve the pin ownership record for U. |
| #4 GPU OPP and compatible | Rendering now observed. G checks identity and original schema evidence before closeout. |
| #5 GPU and VPU manifest | Retain until provenance and decoder loading evidence are recorded separately. |
| #9 regulator contract | P and U compare actual parent rails against the historical request. No voltage change implied. |
| #10 stock reference and UBWC | Avoid duplicate downloads. Retain until the Iris owner verifies the matching layout. |
| #13 QEMU contract | Historical producer task. R locates the exact archive and QEMU result before marking fulfilled or superseded. |
| #14 antenna supply | Working Profile B does not establish the requested supply model. P reviews the discrepancy. |
| #15 old tester run | Superseded as an assignment. Keep any evidence and do not rerun on the installed system. |

## Retention checklist

Claude reviewed 3b351ed1 on 22 December. The six documentation corrections concern audio isolation, direct DP recovery, transport, log cadence, residual FastRPC rules and cat5 provenance. This follow-up changes documentation only. The default list contains **18 including 0030**. The handoff delay adds optional startup code relative to e929714, inactive without the switch. Optional 0035 and 0036 are outside the defaults.

**Before deleting even a class A branch**, recheck these dependencies in order. Only the owner deletes.

1. Merge preserving ancestry. Refresh the inventory. Keep the new [claude/init-handoff-race](https://github.com/Drzet/razr2022_nuc/blob/c70ff5b5aadd82f65fc21bf399e01335db5f76f1/docs/notes/init-handoff-race-2026-12-22.md) branch at c70ff5b or its successor for separate assessment. The 20-tip table predates it. Preserve active camera and fingerprint work and every class D branch.
2. Verify durable archive coverage of the linked fingerprint pin and all four D histories, including the three cited toolkit commits. Claude reports seven exposed links across these five histories. Check reachability individually, since a tag on a descendant can cover multiple commits. Also protect f41dea7d71c1b78aed882f063584025e94bc3b7b and 749d4adb668eebbef467bf473b148c7db19f88fd linked by portability or recovery records. Preserve older historical links. Verify tags before retiring any merged tip.
3. Retarget and check branch-specific triggers in oneli-cat5.yml, oneli-iris.yml and oneli-video-userspace.yml in a separate PR. Until then keep astra/oneli-cat5-build, sol/oneli-iris and sol/oneli-video-userspace. Userspace also supports manual dispatch.
4. R must preserve producer artifact 17211909316 privately with SHA-256 and extraction provenance. Claude reports expiry on 18 March 2027, to be checked against live metadata. The native build needs kernel.config and Iris CI also extracts Module.symvers. Review the config for redistribution, publish the clean config with provenance and verify the fallback before depending on it.
5. Recheck main ancestry, tags, CI, live PRs, local-only changes and branch ownership. Retain uncertain cases. R also owns the pre-alpha privacy and generated-file review in [assignments](ASSIGNMENTS.md).
