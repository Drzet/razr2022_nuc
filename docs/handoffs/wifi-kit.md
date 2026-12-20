# Wi-Fi kit · 20 December · offline qualification extension

**Delivered scope:** read-only precedence prediction, pinned public pair/Notice verification, allow-listed passive diagnostic summaries, sanitized pair comparison and synthetic transaction fixtures. Extends existing delivery ba21849ff895f16eaf8531f8a2be0a0fbdc5495a on the assigned branch; queue f38ebdac317be9d65025b5940288f6463e74e289. Reuses [independent review](https://github.com/Drzet/razr2022_nuc/blob/88bb9b91b30d5b48d099917dc4862ecec8322599/docs/handoffs/wifi-analysis.md) and [note m](../notes/claude-2026-12-18-m.md). [Operator/offline instructions](../../tools/oneli-wifi/README.md).

Python 3.12.16: 40/40 tests pass (original 16 plus 24 new; 18 scenario subcases across both profiles). Read-only lookup covers root/suffix precedence, API2 conflicts, missing/mismatched bytes and variant-dependent regulatory path. In-memory isolation, normal activation, optional phases, stop and restoration fixtures are not real driver or NetworkManager qualification. Passive summaries count markers only; no raw log or actual device state is published. No handset/driver operations, kernel rebuild, firmware redistribution or main changes.

Archive: tools/oneli-wifi/oneli-wifi-kit.zip; SHA-256 52c877af98e4c4a84e077991802118a15c4f9a35db51ca6a96f80be7db2b7be0. Two deterministic builds matched and ZIP integrity verified. Run python3 -m unittest -v, python3 package.py and sha256sum -c oneli-wifi-kit.zip.sha256 in the toolkit directory.

**Remaining:** tested alternative trusted upstream HTTPS Git sources (GitLab official and Google kernel mirror), both failed TLS certificate-chain validation; no bypass. The owner later supplied the correct public binaries and notice; their original release blob identities were independently verified below. Exact local Git checkout at the assignment's public pin, owner-local Motorola inputs, loaded identity and hardware results remain unverified. This is not an executable runtime selector, automatic crash reproduction, live network isolation/activation or cleanup implementation. Actual normal operation checks and restoration require separate owner-controlled validation; [INFERRED] compatibility remains a hypothesis. No release action.

## Public-input follow-up (20 December 2026)

Owner-supplied replacement files match all three full upstream Git blob identifiers from the [04685 IOE introduction commit 71b945d2](https://kernel.googlesource.com/pub/scm/linux/kernel/git/jkirsher/firmware/+/71b945d2190cbaf6bebe8c1a8b0b41a71d65ec31%5E!/). The AMSS embedded build string is WLAN.HSP.1.1-04685-QCAHSPSWPL_V1_V2_SILICONZ_IOE-1. The first uploaded AMSS was 03125 LITE and rejected; the initial WHENCE was from a different revision. The [pinned WHENCE](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/e477bd5942f436029cee23a9c4cfec2ea36e38c0/WHENCE) independently identifies the intended IOE build.

| Public file | Bytes | SHA-256 | Git blob (full upstream identity) |
|---|---:|---|---|
| amss.bin | 5005312 | cac34489268cbb4735c445160c98583e5d741fd00c440331b9e0663bc2eafec4 | f15279166264d06359db25584b8205f2cabbbee0 |
| m3.bin | 266684 | 9be43a8d9dc9454a629d65368df7ccd532d8768a0ac1fd935f57bcd37cbefecd | a259e845e6f774f4159918181f9e0ccb6fcb7105 |
| Notice.txt | 152394 | 770720d03de70ff503c6d9bb6f6932fc7833d078647fe8352c6d5d49d44bbc5f | edf86d4a7b5ddb42077edb8426a9ed2eb9a2c821 |

Verified by local sha256sum/git hash-object and full upstream blob IDs on the Google kernel mirror, not by disabling TLS or accepting supplied filenames. This proves a byte match to the original IOE introduction artifacts, not an independently retrieved tree at e477bd59; the existing strict checkout verification is unchanged. No firmware or notice bytes committed. No new runtime or hardware qualification.
