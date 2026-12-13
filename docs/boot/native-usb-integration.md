# Native Oneli USB integration: evidence and reproduction

Assignment: [coordinator 00609cca2026b3a461af80d0f6aa7eacc5017b38](https://github.com/Drzet/razr2022_nuc/blob/00609cca2026b3a461af80d0f6aa7eacc5017b38/docs/NEXT_TASKS.md). Offline candidate only. This evidence record is not an acceptance or promotion decision.

## Exact source

| Input | Commit or artifact |
| --- | --- |
| Starting Boot handoff | ede58a5748e3500c5305cb1563c1f0977e1260ba |
| Accepted native handset base | Drzet/linux 87a3382fb72119e68536469e615ea9bc8d94f3e0 |
| Accepted PTN3222 correction, direct parent | Drzet/linux 145af22a10b050f163cd941d600a2d8e6e294e07 |
| Combined native candidate, razr/oneli-usb-integration | Drzet/linux 01ace3b60993646b34e4dc3d38fd857834621a49 |
| Build harness | c9d1f2077c6a57b5acb7ba386bead7f0ac4666a6 |
| Retained-link replay harness | 62bf70f71650ca889096f7673f5d8453066f2c6d |
| USB validation and candidate generator | a3a998adc35dd7cbfe5bcca1c1f4d9c8acda4d8e |
| USB parser | c35c4249bdd6b6353446f12505a4d2c7e693a5a8 |
| R49 summary | e9a7ffd3b1218411c50aba01c00b3a393a56c25c |
| Round 41 build harness | 749d4adb668eebbef467bf473b148c7db19f88fd |
| Round 41 retained ZIP | 16652458123 |
| dtc | dgibson/dtc 2d10aa2afe35527728db30b35ec491ecb6959e5c |
| Retained stock property metadata | c0a2ae91156f14d9000c9a159cd3178fd31fbb0b |
| Composed property metadata | 6826cea0ba7b824df454936af2fa1aa8c51481ea |

The combined candidate is exactly two commits above the native base. Its second commit changes only arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts (+14 lines), with the accepted driver commit unchanged as ancestry. No QEMU-only code. Source transformation reproduced independently and with the pinned USB generator on a disposable directory in CI; byte comparison to the committed file passed.

- Original DTS blob: ec18c56899f5a95394b2e9e839b0b2c24314dd14; SHA256 51ecc5ca232e9487736205d26958a60e713c9264995f0a2c4d2f79c552a45b76.
- Candidate DTS blob: 766611a7b3a6e78fab2e14437d0a2c6b6bc694db; SHA256 b1fa8f956052cd8f80f039ee59df4f0332c9201095d193baf57a6554c3aa0402.
- Accepted driver SHA256: 776df3e6b1314e405486f06c29b2c25bbf212cf3c8ad6170c6c6dc4655e2d731.
- Historical Round 41 ZIP independently downloaded, digest/CRC and release manifest verified: a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279.
- Historical config SHA256: 419b2603ab45a0d318482925a39a4ad6071b10e30bb8c33d7991a57612271aa3.
- Historical DTB SHA256: a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2.
- Approved combined DTB SHA256, exact compile gate passed: 4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065.

GPIO7 remains active-low, default pinctrl link, normal function, power-source 1, drive strength 2, bias disabled, input and output enabled, no forced output level. Supplies, delays, tuning and polarity unchanged. Reuse accepted [USB driver/PMIC fault tests and source review](https://github.com/Drzet/razr2022_nuc/blob/a3a998adc35dd7cbfe5bcca1c1f4d9c8acda4d8e/docs/usb/ptn3222-reset-validation.md), including 57 driver and 132 SPMI mocked controls, original CI 49160803879 and corrected schema replay 49161360976. [INFERRED] Comparable BUK protection remains a working assumption, not measured electrical evidence.

## Gates and debugging

[Build workflow](https://github.com/Drzet/razr2022_nuc/blob/c9d1f2077c6a57b5acb7ba386bead7f0ac4666a6/.github/workflows/boot-oneli-pi-native-r39.yml) uses the historical config unchanged semantically. Initial workflow submission 49163276001 failed YAML quoting before jobs ran; corrected submission 49163312660 caught added pahole tool-dependent Kconfig entries (no full build). Remove the unneeded tool and preserve the original config; do not waive the gate. Native PTN3222, SNPS eUSB2, DWC3 core/Qualcomm glue and providers all required built-in. Keep USB_LIBCOMPOSITE=m, USB_F_ACM=m, USB_U_SERIAL=m, USB_CONFIGFS=m, USB_CONFIGFS_ACM=y, CONFIGFS_FS=y and USB_G_SERIAL unset, as in Round 41. No PTN module requirement.

[Combined CI 49163468781](https://github.com/Drzet/razr2022_nuc/actions/runs/49163468781), job 151237518113: syntax, pinned source and metadata, resolved configuration semantic delta (empty), relevant binding documentation, compiled exact approved DTB, GPIO7/supply/USB graph readback and five negative controls, four relevant schema instance checks and two negative controls, native host and ASan/UBSan transaction regressions (59 generated controls; identical logs), missing-owner-input early rejection, and focused PI compile all passed. Full Image/modules compilation entered. No claim of completed compilation or verified candidate archive until actual output is available.

The historical R41 stack verifier rejected GCC's linked __pi_adapt.constprop.0 because the .su entry is adapt.constprop (432 static bytes). Build harness resolves exact clone names and unique unnumbered compiler record, never another numbered clone. Inspection of actual retained R41 readelf/.su also exposed duplicate local libfdt symbols from separate objects. The replay checker adds STT_FILE ownership to resolve those records conservatively; local actual R41 symbol/frame-record tests and negative ownership controls passed. Unknown targets, recursion, indirect branches and missing/ambiguous frames remain rejected. The corrected checker is committed without restarting the combined build. [Replay workflow](https://github.com/Drzet/razr2022_nuc/blob/62bf70f71650ca889096f7673f5d8453066f2c6d/.github/workflows/boot-oneli-native-usb-replay.yml) [run 49164187657](https://github.com/Drzet/razr2022_nuc/actions/runs/49164187657) serializes behind that exact build, downloads and verifies its retained archive, checks the exact checker-only delta, runs built-in/module/embedded-template/backing/stack verification, and does not compile another kernel.

## Clean-host reproduction (offline candidate)

The pinned workflow is the complete command record, including pinned checkouts, package installs, schema versions, disposable transformation, negative controls and host tests. Use an Ubuntu 24.04 host and authenticated GitHub CLI access. For the primary source and build inputs:

```sh
git clone https://github.com/Drzet/razr2022_nuc.git oneli-usb && cd oneli-usb
git checkout --detach c9d1f2077c6a57b5acb7ba386bead7f0ac4666a6
git clone https://github.com/Drzet/linux.git kernel && git -C kernel checkout --detach 01ace3b60993646b34e4dc3d38fd857834621a49
mkdir -p work build release evidence
gh api repos/Drzet/razr2022_nuc/actions/artifacts/16652458123/zip > work/producer.zip
echo 'a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279  work/producer.zip' | sha256sum -c -
unzip -p work/producer.zip release/kernel.config > work/producer.config
echo '419b2603ab45a0d318482925a39a4ad6071b10e30bb8c33d7991a57612271aa3  work/producer.config' | sha256sum -c -
```

Perform the remaining pinned checkout/dependency and cheap gate steps exactly as recorded in the workflow before the expensive build. Do not fetch firmware. On a clean dedicated host with the specified cross-compiler, absence of pahole and workflow environment:

```sh
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- LC_ALL=C TZ=UTC KBUILD_BUILD_TIMESTAMP='Sun Dec 13 00:00:00 UTC 2026' KBUILD_BUILD_USER=ci KBUILD_BUILD_HOST=usb-integration
cp work/producer.config build/.config
make -C kernel O="$PWD/build" olddefconfig
kernel/scripts/diffconfig work/producer.config build/.config | tee evidence/config-semantic-delta.txt
test ! -s evidence/config-semantic-delta.txt
make -C kernel O="$PWD/build" -j"$(nproc)" CHECK_DTBS=y qcom/sm8475-motorola-oneli.dtb
echo '4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065  build/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dtb' | sha256sum -c -
# Run the pinned graph/schema/host/PI gates before this step.
make -C kernel O="$PWD/build" -j"$(nproc)" KCFLAGS=-fstack-usage Image modules
make -C kernel O="$PWD/build" INSTALL_MOD_PATH="$PWD/work/modules" INSTALL_MOD_STRIP=1 modules_install
```

Preserve the exact resolved config, delta, Image, DTB, System.map, Module.symvers, module inventories and archive, kernel.release, source identity, vmlinux, .su records and test/linkage evidence using the workflow steps. For retained output verification use the replay harness and the existing archive, not a second compilation. Actual archive IDs and digests belong in the completed acceptance record only.

## Limits

No handset, firmware retrieval, phone image packaging, merges, promotion, new PID 1 or shared-contract changes. No runtime binding, status 9 resolution or enumeration inference. No changes to direct-QEMU experimental branch or the accepted native base. Hardware hold remains. Coordinator review required for new release identity and subsequent dependent Userspace test assignment.
