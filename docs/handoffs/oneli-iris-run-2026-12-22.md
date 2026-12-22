# Iris decode build and test · 22 December 2026

Scope from Astra, relayed by the owner 22 Dec 16:56: keep the PID 1 guard, build the optional Iris image, verify registration and direct H.264, then VA-API, browser, Moonlight. No further dedicated cold-start tests.

Contents: current default (no ADSP audio) + PID 1 guard + `tools/native-shell/iris/options.sh`. Nothing else.

Offline check here (clang, stand-in config without the producer artifact): all 18 default and 4 Iris patches apply in order; `VIDEO_QCOM_IRIS=m`, `SM_VIDEOCC_8450=m` and the `-dpdiag-iris1` release survive the trim list; Iris, VIDEOCC and the oneli DTB compile; the DTB has the decoder node enabled. No image built, nothing run on the phone.

Rollback: image `oneli-shell-69a1eefa.img`. Its modules stay on the phone, because the Iris build has its own release name.

Order: [build and archive check](oneli-iris.md#integration-for-claude) → push the full module set → flash → `check.py --live` → `decode.py h264.mp4 h264-direct --direct-only` → stop and review → [VA-API and browser](oneli-video-userspace.md).

**Built on cat5, 22 Dec 17:10, from 306e40f:** `oneli-shell-afd7e99b.img`; modules `7.3.0-rc6-dpdiag-iris1-g6ae444199945-dirty`, 400, stamp 7e57960f86076d16674f968a02823362, tar SHA-256 `894e2bc27e164bfbb5f30093cd8f93ff19ab95d15024a6bc6788d7f0fb425908`. Archive check passed.
