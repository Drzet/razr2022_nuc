# WCN6855 review · 20 December 2026

Astra reviewed the [original scope](https://github.com/Drzet/razr2022_nuc/blob/f38ebdac317be9d65025b5940288f6463e74e289/docs/NEXT_TASKS.md). No handset operations performed.

- [Sol 2](https://github.com/Drzet/razr2022_nuc/blob/88bb9b91b30d5b48d099917dc4862ecec8322599/docs/wifi/independent-wcn6855-review.md) accepted for independent analysis. A matched pair comparison is justified. Earlier SBL stalls and post-activation RDDM are distinct observations. Root cause remains open.
- [Sol 1](https://github.com/Drzet/razr2022_nuc/blob/d1538a0f08702dcd5617b512a27ea802f9cdb296/docs/handoffs/wifi-kit.md) accepted for offline preparation and evidence processing. The handoff records replacement 04685 IOE public files after rejecting 03125 LITE. Astra verified ZIP integrity, reran 40 tests on Python 3.12.16 and reproduced the archive byte for byte, SHA-256 `52c877af98e4c4a84e077991802118a15c4f9a35db51ca6a96f80be7db2b7be0`. The firmware bytes were outside that archive and were not rechecked here.

## Final decision · lab objective achieved

Close both Sol assignments. [Sol 2’s review](https://github.com/Drzet/razr2022_nuc/blob/88bb9b91b30d5b48d099917dc4862ecec8322599/docs/wifi/independent-wcn6855-review.md) supported the comparison. [Sol 1’s final kit](https://github.com/Drzet/razr2022_nuc/blob/8dfc1913cbb9481b265624bcd60cc38159414914/tools/oneli-wifi) added bounded normal activation, scan and optional connectivity checks. Astra verified all 21 archive entries against source, 139 existing regressions and the deterministic ZIP digest `e3fb4ebbab8ed07b8d7289c0cf8aa8fe46a752c1ba0c48f109f3538fb0f9ad72`. The regressions did not exercise the new live stages.

[Kot’s hardware report, PR #19](https://github.com/Drzet/razr2022_nuc/blob/b579466eda57f1ca40772feeb72598dabc44c149/docs/handoffs/oneli-wifi-docked-2026-12-20.md) records a successful Profile B run on `wlp1s0` with 60 seconds idle, at least 10 seconds up, three scan results and clean restoration. The owner separately confirmed a 5320 MHz connection without Ethernet. Wi-Fi, Ethernet and the Bluetooth keyboard worked together on the final docked reboot. Some timeline markers remained unknown. No matched A/B root-cause claim or throughput result follows.

Use NFA765 04685 IOE AMSS and M3 with Motorola board and regulatory inputs kept on the handset. The system board bundle coincided with 2.4 GHz-only results. Moving it aside restored 5 GHz. Preserve the known backup, the read-only firmware lookup, explicit QRTR MHI loading and the alias blacklist. Avoid the old stock-selecting helper. [Claude’s installer candidate](https://github.com/Drzet/razr2022_nuc/blob/8d6882976a8f5101d7744a95c1e2a2e6c944f98a/tools/native-shell/deb-wifi-b) consolidates the service and uses any enx-prefixed NIC. Review its replacement of existing drop-ins and validate independently before rollout.

Earlier findings below are historical. [Dock and release priorities](NEXT_TASKS.md) supersede the former test queue.

## Second review · [3522ba0e](https://github.com/Drzet/razr2022_nuc/tree/3522ba0e2c5046f3a6f8683758f088a8b83e992e/tools/oneli-wifi)

Partial acceptance. The three-file verifier, temporary staging, scoped NetworkManager exclusion, driver registration and passive observation are implemented. Astra verified the ZIP, ran 115/115 tests and reproduced SHA-256 `0a2df41492f5a13e22dc860f2af6e41824fe307d8eae2070b9db932a97c90991`. No handset operation. The original findings below are historical.

### Findings at that revision

1. **Oneli firmware path.** tools/native-shell/oneli-up line 16 sets /mnt/fw/image. Using FakeMaintenance with that path reproduced a preflight refusal at maintenance.py:264. Recovery at lines 384–388 assumes an empty original path. Support the documented baseline while preserving other firmware consumers, record the original state for interrupted sessions and restore it exactly. Refuse unexpected changes. Test clean exit, interruption and retained recovery with the real path. Do not manually clear it. Check driver prerequisites before changing network or firmware state, including QRTR MHI.
2. **Invalid paired verdict.** Feeding qualification.compare two event lists containing only preflight pass, interface up failure and cleanup pass at elapsed 0, 1 and 2 produced a conclusion about changing the pair with both identities unknown. Require affirmative identity and preceding phase evidence including the idle interval for activation comparisons, even on failure. Missing evidence must yield inconclusive. Distinguish failure at activation from confirmed RDDM. Add regression tests.
3. **Execution gap.** lifecycle.py observes owner activity only. Complete the agreed bounded activation, scan and optional connection checks through mocked system interfaces and ensure the resulting timeline can be consumed by the comparator. Keep automatic steps opt-in, restore only owned state and retain Ethernet. No handset testing by agents.

## Original toolkit review · superseded by second review

Continue from the kit head on its existing branch. Preserve the reviewed analysis and offline tests. No additional firmware search or kernel build is assigned.

1. Reconcile the documented three-file delivery with kit.py. Both manifest creation and validation require the pinned public Git checkout. Support a separately identified local-file mode using the reviewed exact hashes, sizes and Notice, rejecting mixed sets. Retain strict checkout verification and distinguish the two sources in the manifest. Test both modes. Update the README.
2. Implement the owner-run selector and bounded runner under the original assignment. model.py simulates outcomes. It cannot isolate NetworkManager, activate a real interface or restore temporary state. Test the actual runner through mocked system interfaces, including interruption, failed cleanup, competing firmware paths and early activation. Preserve wired access and all prior state. No device work by agents.
3. Deliver a checked archive, operator instructions and explicit readiness criteria. Astra reviews the runner before an owner session. Keep staged, predicted and actually observed identity separate. No release change.
