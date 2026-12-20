# WCN6855 review · 20 December 2026

Astra reviewed the [original scope](https://github.com/Drzet/razr2022_nuc/blob/f38ebdac317be9d65025b5940288f6463e74e289/docs/NEXT_TASKS.md). No handset operations performed.

- [Sol 2](https://github.com/Drzet/razr2022_nuc/blob/88bb9b91b30d5b48d099917dc4862ecec8322599/docs/wifi/independent-wcn6855-review.md) accepted for independent analysis. A matched pair comparison is justified. Earlier SBL stalls and post-activation RDDM are distinct observations. Root cause remains open.
- [Sol 1](https://github.com/Drzet/razr2022_nuc/blob/d1538a0f08702dcd5617b512a27ea802f9cdb296/docs/handoffs/wifi-kit.md) accepted for offline preparation and evidence processing. The handoff records replacement 04685 IOE public files after rejecting 03125 LITE. Astra verified ZIP integrity, reran 40 tests on Python 3.12.16 and reproduced the archive byte for byte, SHA-256 `52c877af98e4c4a84e077991802118a15c4f9a35db51ca6a96f80be7db2b7be0`. The firmware bytes were outside that archive and were not rechecked here.

## Remaining toolkit work

Continue from the kit head on its existing branch. Preserve the reviewed analysis and offline tests. No additional firmware search or kernel build is assigned.

1. Reconcile the documented three-file delivery with kit.py. Both manifest creation and validation require the pinned public Git checkout. Support a separately identified local-file mode using the reviewed exact hashes, sizes and Notice, rejecting mixed sets. Retain strict checkout verification and distinguish the two sources in the manifest. Test both modes. Update the README.
2. Implement the owner-run selector and bounded runner under the original assignment. model.py simulates outcomes. It cannot isolate NetworkManager, activate a real interface or restore temporary state. Test the actual runner through mocked system interfaces, including interruption, failed cleanup, competing firmware paths and early activation. Preserve wired access and all prior state. No device work by agents.
3. Deliver a checked archive, operator instructions and explicit readiness criteria. Astra reviews the runner before an owner session. Keep staged, predicted and actually observed identity separate. No release change.
