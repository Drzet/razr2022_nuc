# Round 25 · Offline Test 6 packaging and verification

Coordinator to prepare an Acer-local invocation using pinned Boot 5577916b, its pinned AOSP unpacker and the verified init from [artifact 16637838768](https://github.com/Drzet/razr2022_nuc/actions/runs/49025143213/artifacts/16637838768). Verify ZIP and init hashes against [STATUS](STATUS.md). Keep agent work paused and Round 22 suspended.

Use the default mainline-diag10.img template with the original stock pair. No --image override. Keep images private and originals intact. Pack into a fresh directory, run verify on the resulting candidate and compare manifests. Require unchanged kernel and expected raw archive with only init replacement, size and padding adjustments. Review candidate hash, layout, init hash and independent unpack result before any hardware decision. Stop on mismatch. No device commands, repeat of Test 5 or new build.
