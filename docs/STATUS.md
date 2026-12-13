# Oneli project status · 13 December 2026

**Native boot on A is the preferred investigation. No handset changes assigned.** First target is an interactive USB ACM shell in RAM. [Assignments](NEXT_TASKS.md) · [Policy](WORKFLOW.md)

## Boot · QEMU accepted, native USB integration assigned

[Boot handoff](https://github.com/Drzet/razr2022_nuc/blob/ede58a5748e3500c5305cb1563c1f0977e1260ba/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) · [Six results](https://github.com/Drzet/razr2022_nuc/blob/ede58a5748e3500c5305cb1563c1f0977e1260ba/tests/boot-single/direct_qemu-results.json) · [Final CI](https://github.com/Drzet/razr2022_nuc/actions/runs/49149319465). Reviewed the recorded outcomes and final CI log. Both synthetic layouts reached PID 1 with 14 activated pools. Exhaustion, overlap, registration and activation failures stopped at the expected stages. Earlier verifier failure corrected with retained evidence. Accepted only for isolated ARM64 QEMU. No handset ownership or recovery evidence.

[Current assignment](NEXT_TASKS.md) selects the [accepted USB driver](https://github.com/Drzet/linux/commit/145af22a10b050f163cd941d600a2d8e6e294e07) and [GPIO7 procedure](https://github.com/Drzet/razr2022_nuc/blob/a3a998adc35dd7cbfe5bcca1c1f4d9c8acda4d8e/docs/usb/ptn3222-reset-validation.md) for a combined native build. No promotion or handset test. [Previous status](https://github.com/Drzet/razr2022_nuc/blob/c2d9fcf16ce5da82674e4e98fb254cc627ed59d4/docs/STATUS.md).

## USB offline acceptance

13 December · [Handoff](https://github.com/Drzet/razr2022_nuc/blob/a3a998adc35dd7cbfe5bcca1c1f4d9c8acda4d8e/docs/handoffs/2026-10-13-usb-tenth-round.md) and [validation](https://github.com/Drzet/razr2022_nuc/blob/a3a998adc35dd7cbfe5bcca1c1f4d9c8acda4d8e/docs/usb/ptn3222-reset-validation.md) accepted against [assignment](https://github.com/Drzet/razr2022_nuc/blob/f9431096a69879d28a6f4453c5702e28d054dd95/docs/NEXT_TASKS.md). Reviewed [driver 145af22a](https://github.com/Drzet/linux/commit/145af22a10b050f163cd941d600a2d8e6e294e07), branch diffs, checker and CI logs. Failed reset release blocks I²C. Retryable assertion failure retains supply votes. Final teardown still attempts ordered power-off if assertion fails.

[Initial run](https://github.com/Drzet/razr2022_nuc/actions/runs/49160803879) failed at the multiline diagnostic checker after 57 driver and 132 mocked SPMI scenarios, ARM64 object and disposable DTB compilation and five graph negatives passed. [Corrected evidence replay](https://github.com/Drzet/razr2022_nuc/actions/runs/49161360976) passed four schema checks and both expected rejections without rebuilding. USB paused. Boot owns integration. No combined kernel, electrical verification or handset enumeration yet. No owner decision required for this closure.

## GPIO7 decision

13 December · Owner-authorised temporary coordination. Isolated USB work now complete. Supersedes the R50 GPIO7 development hold. Boot owns shared DTS integration. No hardware trial authorised. [Assignment](https://github.com/Drzet/razr2022_nuc/blob/f9431096a69879d28a6f4453c5702e28d054dd95/docs/NEXT_TASKS.md) · [Previous status](https://github.com/Drzet/razr2022_nuc/blob/e9d63ecac0b408482e7ed96f0d973eabc12c2a4f/docs/STATUS.md).

[INFERRED] Use comparable BUK reset protection as a working assumption for the R49 pad configuration. [NXP identifies BUKZ as custom](https://community.nxp.com/t5/Other-NXP-Products/Inquiry-about-PTN3222/td-p/1575013). [CUK 1.2](https://www.nxp.com/docs/en/data-sheet/PTN3222_CUK.pdf), [DUK 1.1](https://www.nxp.com/docs/en/data-sheet/PTN3222DUK.pdf), [EUK 1.1](https://www.nxp.com/docs/en/data-sheet/PTN3222EUK.pdf) and [HUK 2.0](https://www.nxp.com/docs/en/data-sheet/PTN3222HUK.pdf) list RST_N absolute maximum 2.4 V, recommended maximum 1.98 V and ≤1 µA backpower current with each rail grounded separately (DEV-CUR-PRIO1-021/024). These tests do not establish simultaneous power loss or BUK limits. [Motorola source trace](https://github.com/Drzet/razr2022_nuc/blob/9186798746d5cc8c895fca7280a26dd2ee4af20e/docs/handoffs/2026-10-13-usb-tenth-round.md#L1-L49) requests high before its own supply votes. Actual pad voltage, rail state and timing remain unknown. Reassess on contrary evidence. Preserve hardware and recovery review.

## Round 53 closed · Synthetic inputs accepted

[Boot](https://github.com/Drzet/razr2022_nuc/blob/3bc758b1ef3354e8eb492db361c96f3c4879104d/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) · [CI 49146683393](https://github.com/Drzet/razr2022_nuc/actions/runs/49146683393) passed at 0d283f93d50132bd6d34cf25ad84f88dfde77cbb. Four compiled fragments and 12 negative checks passed. The old 2 GiB virt profile cannot cover the required high memory. The synthetic layout needs at least 3384 MiB backing from 0x40000000. Actual placement, kernel configuration and OF/CMA execution remain unverified. [Previous status](https://github.com/Drzet/razr2022_nuc/blob/b6c6c8e40ef9ee6652c407655ac3713266430518/docs/STATUS.md).

## Round 52 closed · Source review accepted

[Boot review](https://github.com/Drzet/razr2022_nuc/blob/7d833b99978240b693b64c5d220c92d0f73f19ac/docs/boot/round52-reservation-policy.md). DTS alone cannot enforce the required checks. A header reservation applied before fixed no-map handling can obstruct that protection. Require fixed exclusions first, checked header protection next, then dynamic allocation. Registration alone cannot prove activation. CMA failure can release pages. No implementation or execution claimed. Keep direct hardware boot on hold.

## Round 51 closed · Host differential accepted

[Boot results](https://github.com/Drzet/razr2022_nuc/blob/920f3a17044492ea902e4b5f135fda5682d5dbca/tests/boot-single/round51-results.json) · [CI 49143692696](https://github.com/Drzet/razr2022_nuc/actions/runs/49143692696) passed at 6ca32506056c1d7f783519ab6a4e4cc526402cf7. Across five synthetic cases and 70 requests, late protection let demura_heap_region take the 40 MiB header span in both layouts. Early protection rejected no-fit and allowed all 14 pools with alternate space. Injected CMA setup failure correctly blocked acceptance. Require protection before allocation and rejection on allocation or registration failure. Real memblock, modeled FDT traversal and CMA setup. No proof of live placement or ownership.

## Round 50 closed · Source review only

[Boot](https://github.com/Drzet/razr2022_nuc/commit/75f90670b22009c93941127dfbfcb87f3760a13a) identified an ordering risk. [INFERRED] A dynamic reserved-memory pool can claim a header-only exclusion before it is reserved. The adapter previously mirrored uncovered spans. The static Round 49 projection alone cannot establish runtime safety. Test the order on a host before selecting a direct-tree policy.

[USB](https://github.com/Drzet/razr2022_nuc/commit/9186798746d5cc8c895fca7280a26dd2ee4af20e) traced cached pad values through pre-probe pin control and active-low driver acquisition. [INFERRED] A retained high may deassert reset before rail votes. Physical levels and off-rail tolerance remain unknown. The original GPIO7 hold is superseded above. No guessed forced level. No new builds or hardware results. See [current assignments](NEXT_TASKS.md).

## Round 49 closed · Host evidence accepted

[Userspace handoff](https://github.com/Drzet/razr2022_nuc/commit/41c9fc094e1be3828f0940ff75fde550f348ecc4) consumed the exact producer summary. [CI 49108703590](https://github.com/Drzet/razr2022_nuc/actions/runs/49108703590) succeeded at a94bb08e592b66071eebc7d0bdd942f955ae8bba with 17 host checks reported. No runtime readiness inferred.

## Hardware hold

Leave B parked after the boot loop. Keep the temporary adapter as fallback. Loader fixups, DDR and secure ownership, rollback and [recovery](RECOVERY.md) remain open. No native shell or recovery demonstrated.

[History through Round 50](STATUS-through-round50-2026-12-13.md) · [Resume on another machine](PORTABILITY.md)
