# Boot: isolated TLMM reservation diagnostic producer

16 December 2026. Owner direct assignment; main 6b758e94c2a46b2556af81c701eb6b1f88aa4987 pinned and rechecked. Separate diagnostic branch; no changes to main or accepted UART producer.

Source c16cf8c8efab18142f931a9f703bf5281098691a, parent 839fbb81db1098250bc4d43c22cd103a0c754487. Only board DTS adds gpio-reserved-ranges = <28 4>, <36 4>; Motorola kernel-devicetree 90fa7be1db5bd47202673d4431408659149a7359 qcom/cape.dtsi:606 and upstream a5ebb76233b79db01e82e061173cb73c6d2b5c6b SM8450 HDK/QRD agree. QUP8/10 I2C/SPI disabled in native board; no oneli override. gpiolib applies valid mask before registration get_direction calls; MSM callback reads control register. Firmware reset causality [INFERRED], not observed.

Workflow b742cbf584185e0eb76d54f70b13690b07c12a33, [CI 49864456188](https://github.com/Drzet/razr2022_nuc/actions/runs/49864456188), job 153657756804 SUCCESS. All source/config/decoded DT comparison, Image/modules build and native/N1/site linkage checks PASS. [Producer 17033697085](https://github.com/Drzet/razr2022_nuc/actions/runs/49864456188/artifacts/17033697085), 31246660 bytes, ZIP SHA256 1a5213640604018e86a851ca18a2ce5a4657320124105ace8e1e6accf9c9ad86. Downloaded via connector; independently hashed actual ZIP and all 11 manifest members, release and System.map. [Evidence 17033551064](https://github.com/Drzet/razr2022_nuc/actions/runs/49864456188/artifacts/17033551064), API digest 45b0ec4305a873e4ff4c9091f7b09d4981ff4388c638aa55ca6d2f49b70055cb, logs checked; evidence ZIP bytes not downloaded.

Release: 7.3.0-rc6-uartdiag-gc16cf8c8efab.
Image SHA256 2ca30cc3bf34cc8cdc745e43e0d88adfc90f917b5e03a8ea1fd8ba3ead701287.
Config SHA256 f53a66c9e099f74f0286ad875a15fc0863803fe75d0f6a4a3c3a8c5986098710 (byte-identical to accepted).
DTB SHA256 ec9051c0b68e491cd5a7eb46c1102f64a3cc7c6eef7cb7474e4b902dae71036e.
System.map SHA256 ca7271432066ef05c290a457d76f5c7bc30deed25f62a30cd91faae6c37e7cae.
Module.symvers unchanged. Actual extracted ACM modules, release vermagic all 7.3.0-rc6-uartdiag-gc16cf8c8efab SMP preempt mod_unload aarch64:
- libcomposite.ko 90752 bytes 665b6bf89ac5a087b2cec5abf918a429accdf490c918e6ba98116a1e6a2b3d80
- u_serial.ko 25496 bytes c36dd490233eee01a90c25ad7b263f769b8eae3ca19b0942a3e66d756bd8a0a8
- usb_f_acm.ko 16520 bytes 1feedd12761c66a8a7af0dab2f8df16cd21a352a73b1fd8cb6a8d5519ffba724

Placement: Claude a3f5531fcb4500f98ad6c0f83b24d71d5096a974 reported SELECTED 112523 bytes for six modelled 4–128 MiB ramdisks on owner-derived tree, template hash ec9051c0... and placement 0xa8000000. Actual downloaded DTB byte hash exact match; System.map _end minus _text = 0x2410000 exact match. Reuse that host replay and earlier 839fbb81 QEMU early-path evidence under revised WORKFLOW, as owner directed. Replay dependencies pinned da8e1d77fc49d8111dd5506b9d2e10efa477e081. No new QEMU or independent private-tree execution; no physical boot claim.

Next: Userspace bind existing diagnostic behaviour to exact new release and three matching modules; then rebind packaging, retain base and compare only reservation change. Preserve bootargs and LED/USB/timing. No handset operation or packaging performed by this assignment. Durable owner-local artifact copy outstanding; hosted expiry 2027-03-16. No further kernel compilation required.
