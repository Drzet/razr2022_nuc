# Boot · Round 53 · PASS (host fixture scope; future profile conditional)

**Old R38 2048 MiB virt profile incompatible.** Two pools require 56 MiB above 4GiB, and several fixed spans are beyond old RAM. [Feasibility review](../../tests/boot-single/round53-feasibility.md) pins QEMU v8.2.0 source and K config/CMA constraints. Minimum new backing retaining R51 high endpoint is 3384 MiB at 0x40000000. New synthetic profile adds low loader backing, preserves all 42 fixed ranges/flags, 14 exact ordered pool constraints (468 MiB), header competitor and high banks. Sparse advertised map, actual loader placement within [0x40000000,0x60000000), >=14 free CMA slots, effective 2MiB CMA minimum and correct resolved config/zone geometry are prerequisites for future integration, not verified machine/config. No change to prior producer contract or R38 harness. 

**16/16 host checks PASS**: four compiled memory-only fragments, 12 expected rejections. Baseline and alternate-fit have explicit disjoint geometric witnesses; no-alternate-fit has only 16MiB high space vs 56MiB demand; partial header crosses fixed NOMAP tail and uncovered gap. Exact fixed NOMAP header duplicate in the two competing cases. Reuse alternate-fit for later registration/activation fault injection. Verified actual FDT bytes, header entries, ordered nodes, exact property values using existing parser + pinned libfdt fdtget; no allocator model or kernel execution. Exact frozen marker bytes are synthetic, not real overlay provenance. Fragments intentionally lack a bootable machine topology/chosen; future harness must assemble verified real virt topology/loader values and verify final x0.

Assignment b6c6c8e40ef9ee6652c407655ac3713266430518; K=87a3382fb72119e68536469e615ea9bc8d94f3e0; tested [0d283f93d50132bd6d34cf25ad84f88dfde77cbb](https://github.com/Drzet/razr2022_nuc/commit/0d283f93d50132bd6d34cf25ad84f88dfde77cbb); [CI 49146683393](https://github.com/Drzet/razr2022_nuc/actions/runs/49146683393) job 151183889429 SUCCESS first run. [Exact results](../../tests/boot-single/round53-results.json) (7749 bytes SHA256 f21ccc5f86b1b01b25876fc296d5e3dc5afb04ceed15552f62f1cb6e21d60c21; Git blob b2a10cea8e1177564577f31237d955d72f830500) contain DTB/DTS hashes, geometry and mutation outcomes. [Evidence ZIP 16690300153](https://github.com/Drzet/razr2022_nuc/actions/runs/49146683393/artifacts/16690300153) 7062 bytes SHA256 e7746975fcc6c465490d140c8c75d6eeb53b7af61992e1313e6b18f728011e19 independently verified, seven unique members CRC OK, tested SHA and all four DTS hashes match. Archive contains only DTS text, JSON and provenance; no DTBs committed or archived. No independent rerun.

## Portable reproduction

Checkout tested Boot source (or this handoff revision); checkout dgibson/dtc at 2d10aa2afe35527728db30b35ec491ecb6959e5c into dtc. Host GCC/make/flex/bison, Python3. Exact CI commands:

```sh
make -C dtc -j2 STATIC_BUILD=1 NO_PYTHON=1 dtc fdtget
python3 -B tests/boot-single/round53_fixtures.py --tools dtc --out work/fixtures
```

DTC 1.7.2-g2d10aa2a. Output directory must not exist; emits synthetic DTS/DTB and results locally. Uses immutable Round51 results blob f676b2d28632733a1296c0cd5356b059bacb86c1; no firmware or kernel artifact dependency. [Generator/checker](../../tests/boot-single/round53_fixtures.py) · [workflow](../../.github/workflows/boot-round53-fixtures.yml). Verify results against committed JSON. 

**Stop:** no QEMU boot, real CMA registration/activation, kernel changes/builds, old suite reruns, deployable images, firmware downloads or handset operations. Actual loader/DDR/secure/RMTFS and recovery unresolved; hardware HOLD. Future changed emulator profile/config and integration test require coordinator review/assignment. [Previous handoff](https://github.com/Drzet/razr2022_nuc/blob/7d833b99978240b693b64c5d220c92d0f73f19ac/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) · [Round 52 policy](../boot/round52-reservation-policy.md).
