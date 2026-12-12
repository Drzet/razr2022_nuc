# Oneli USB2 diagnostic offline finalizer

**Host-only structural validation; no handset launch or partition write authorized.** The generic image is intentionally USB-disabled and carries no VID/PID. It is not the selected serial trial. The input archives are the exact accepted producer and tested Userspace delivery, unchanged. All output is unsigned and RAM-trial-only in intent; Motorola loader selection, actual load addresses, native boot and USB enumeration are unproven.

## Reproduce on a trusted Linux host (no network needed)

Requires Python 3 and zstd on PATH. The artifact includes the pinned AOSP source and legacy parser helpers. Verify the outer artifact digest against the BOOT handoff before extraction, then from the extracted bundle directory:

```sh
sha256sum -c SHA256SUMS
python3 scripts/package_oneli_usb2diag_v2.py --aosp pinned-aosp --self-test
python3 scripts/package_oneli_usb2diag_v2.py --producer inputs/producer.zip --userspace inputs/userspace.zip --aosp pinned-aosp --output ../generic-reproduced
cmp generic/oneli-usb2diag1.GENERIC-USB-DISABLED.UNSIGNED.img ../generic-reproduced/oneli-usb2diag1.GENERIC-USB-DISABLED.UNSIGNED.img
```

Only after coordinator review, the owner's isolated, non-distributed private bench finalizer may explicitly supply the shared test pair **1209:0001** ([registry policy](https://pid.codes/1209/0001/)): **non-unique, private testing only. Never use outside testing or for redistribution, sale or manufacture.** Registry permission only, not USB-IF approval or exclusive allocation. This is not a production default. Do not upload or distribute the resulting image. Private mode refuses CI and missing acknowledgement.

```sh
python3 scripts/package_oneli_usb2diag_v2.py --producer inputs/producer.zip --userspace inputs/userspace.zip --aosp pinned-aosp --private --vid 0x1209 --pid 0x0001 --ack-private-bench --output ../oneli-private-local
(cd ../oneli-private-local && sha256sum -c SHA256SUMS)
```

The same restriction above applies to these explicit ID arguments. The finalizer retains UART and init arguments, adds only the USB opt-in and explicit identity, and includes no shell, named UDC or QEMU shutdown argument. It rechecks ZIPs, all producer/module/ramdisk bytes, the accepted QEMU evidence, header and independent AOSP unpack/repack before writing the new local output directory. Review the report and SHA256SUMS; record the local private image digest with the coordinator, not the image itself. The generic archive and public report do not contain a private-identity boot image.

Descriptor declarations: EF/02/01, single ACM function, high-speed; inherited bmAttributes=0x80, MaxPower=2 mA. These values are not measured current and require a separate physical power review. Keep shell disabled. Future host acceptance must capture a fresh serial transcript containing RAZR_USB_ACM_READY_V1, RAZR_USB_ACM_RELEASE=7.3.0-rc6-oneli-usb2diag1-g8358090d0078 and kernel output following RAZR_USB_ACM_KMSG_BEGIN. A COM port or a fastboot response alone is not proof.

## Stock-return boundary

Before any separately authorized handset experiment, the owner/coordinator must establish a credible stock-return route, known original firmware/slot state and recovery access. Preserve stock vendor_boot and every handset partition; no flash, slot change, rootfs or firmware modification is selected. Structural addresses are templates, not verified Motorola RAM placements. No device action is performed by this finalizer.
