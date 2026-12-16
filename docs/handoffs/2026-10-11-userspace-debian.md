# Userspace 5 · TLMM-reservation combined diagnostic · PASS

Owner direct assignment. Pinned main 6b758e94c2a46b2556af81c701eb6b1f88aa4987, [Boot 8 handoff 3839a13b](https://github.com/Drzet/razr2022_nuc/blob/3839a13bf77420234419401c4bd4dfc09090555d/docs/handoffs/2026-12-16-boot-tlmm-reservations.md). Prior accepted [UART qualification e4b3185c](https://github.com/Drzet/razr2022_nuc/commit/e4b3185cc62f7d9a2b0fa952572818236bd148a0) preserved. Isolated branch razr/userspace-tlmm-indicator. No handset, packing, kernel build, earlycon or clock/power changes.

## Qualified retained artifact

[CI 49878095924](https://github.com/Drzet/razr2022_nuc/actions/runs/49878095924), job153706004095 SUCCESS first run. Tested source ebd5877d3047b2b028d8ed660757d57467ba9eed, qualifier621cc20e82eb1f5bd8e44bb989baed8d1b50c544, workflow6ac84ddf4c1cd64ddc49a192e7b77644d2cef5f9. [Artifact17037911594](https://github.com/Drzet/razr2022_nuc/actions/runs/49878095924/artifacts/17037911594), ordinary unencrypted ZIP386855 bytes SHA256 36380981b2cd510d59878cf42c82ef4ef17396e8a91e5f03ad4b9b1d35a3df7f, retention90 days.

| Member | Bytes where recorded | SHA256 |
|---|---:|---|
| init |707224|c7fa95efa23328009d22bb9c31b9b233d0cc3d1878936d4fa5ded98076dda0fe|
| contract.h | |47c4d52a9b52e00e4dd218cd635cce56d2f2ef8182c64001e72679b5fe09d338|
| qualification-report.json | |371e41ee3469e073dd051fa10fd54407d0de543a7a842c22cf94a6634539a08b|
| owner-binding.json | |aa47a8d3948527a2459bd78993c2ca471fc721b1c4f20b1db04b8ee70003b31e|
| modules/libcomposite.ko |90752|665b6bf89ac5a087b2cec5abf918a429accdf490c918e6ba98116a1e6a2b3d80|
| modules/u_serial.ko |25496|c36dd490233eee01a90c25ad7b263f769b8eae3ca19b0942a3e66d756bd8a0a8|
| modules/usb_f_acm.ko |16520|1feedd12761c66a8a7af0dab2f8df16cd21a352a73b1fd8cb6a8d5519ffba724|
| producer-audit.json | |ac01e6913c5b97486d18089568fe8aa3111515ef14b0b2694b3a424ce034edb5|

CI verified SHA256SUMS on saved bytes; actual logs and ZIP API metadata checked. New publication ZIP not independently downloaded in this chat; owner durable copy and independent saved-byte verification before packaging. Retains only one ELF; two identical build outputs checked.

## Exact changed inputs and evidence reuse

Producer17033697085 ZIP31246660 bytes SHA2561a5213640604018e86a851ca18a2ce5a4657320124105ace8e1e6accf9c9ad86; verification17033551064 ZIP130834 bytes SHA25645b0ec4305a873e4ff4c9091f7b09d4981ff4388c638aa55ca6d2f49b70055cb. Both independently downloaded, ZIP/CRC checked, all11 release manifest members checked in Userspace CI. Kernel c16cf8c8efab18142f931a9f703bf5281098691a, release 7.3.0-rc6-uartdiag-gc16cf8c8efab. Image2ca30cc3bf34cc8cdc745e43e0d88adfc90f917b5e03a8ea1fd8ba3ead701287, config f53a66c9e099f74f0286ad875a15fc0863803fe75d0f6a4a3c3a8c5986098710 unchanged, DTB ec9051c0b68e491cd5a7eb46c1102f64a3cc7c6eef7cb7474e4b902dae71036e, module archive2df6c893ea574b8f92a813405053674cc9d625e16b20a18724ec30b74ed31c72. Module.symvers unchanged9c854ab9045259cd903d5513f6b14dd1d25f5ddd2703d55ef38839c1d0122c12; modules.dep unchanged1ac1677cf9a35ed52f315cda413318b64cd385f134abcc046fefc347c9899caa. Exact new vermagic, ELF and dependency/import closure69/51/35 PASS; no size change. DT reservation property exact28 4 36 4, LED/USB nodes and caps checked; Boot linkage witnesses checked. Prior selector/placement evidence reused per Boot handoff, no duplicate QEMU kernel tests.

Only production changes: release, three module hashes, kernel commit pin. Init.c, transport.h (90752 capacity), linux.h, LED/USB timing, experiment identity, capture harness unchanged. Observer release and matcher digest rebound. The new static PID1, after reversing only new release/kernel identity and three module hashes, is **byte-identical to the actual prior accepted ELF** downloaded from artifact17012731971; normalized SHA256 d1317a3c3ae896f5ca18f2689e387f0cb8969e2b4699390f2d236ae496ef96d7. Prior ZIP and report hash independently verified in CI. Prior full 732 x3 host/sanitizer/ARM64 cases retained as unchanged behavior evidence; not repeated. Fresh targeted ARM64 wrapped cases22/22 (module hash/negative pin checks, selected/fallback and prior exact release rejection), log12f923abc46cc5f82deffa7c388e90945c7e25c8cab1be41fa5cdd3ee3864875. Observer isolation and JS new/old release admission tests PASS, source and enabled-patch derivation, 49 imports, static ELF/markers/guard checks and two identical static builds PASS. Actual hardware and standalone PID1 not executed.

## Binding for Boot 8

Binding schema oneli-uart-indicator-owner-binding-v1; report oneli-indicator-local-qualification-v1. Qualified source and observer commit ebd5877d3047b2b028d8ed660757d57467ba9eed; qualification_handoff_commit e4b3185cc62f7d9a2b0fa952572818236bd148a0 (accepted predecessor), bound_handoff5c593dfaf177064a3f1cf0504336795e213e759b. Report explicitly changed_inputs_only=true and prior_qualification record; wrapped.modes.arm64.cases=22, previous full suites linked not claimed as new execution. Retain existing product ONELI_NATIVE_PRIVATE_026dc943_V1, descriptor N1_INDICATOR_DESCRIPTOR_PRIVATE_1209_0001_026DC943_V1, VID/PID0x1209/0x0001, LED marker N1_NATIVE_INDICATOR_25D4C756_V1 (historic suffix). No new approval or runtime activation inferred. Boot rebind exact packer and preserve base/bootargs; owner saved-image verification remains. Capture harness unchanged per assignment; old strict live release gate remains closed, not a prerequisite to approved passive capture. Debian recovery16951202815 retained unchanged.

**STOP: deliver to Advisor / Boot 8.** Only new matched artifact17037911594 for this producer; prior artifact17012731971 remains valid for prior producer only. No handset operations.
