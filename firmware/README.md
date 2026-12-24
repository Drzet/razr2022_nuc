# Firmware inventory

Track firmware filenames, SHA-256 hashes, source device/package, package build ID, extraction procedure, intended driver and validation outcome. Keep binary blobs out of Git.

The [VPU investigation](../docs/razr2022_vpu_investigation_2026-10-11.md) records a downstream `vpu20_4v` firmware name. On 21 December 2026 the owner listed `/mnt/fw/image/vpu20_4v.mbn`, `.mdt` and segments `.b00`–`.b09`, `.b18`, `.b19` on [the running handset](../docs/STATUS.md). This confirms file presence only. Hashes, build identity, completeness, loader path and successful Iris initialization remain unverified. Keep the files owner-local.

Use `inventory.template.json` for a verified extraction inventory. Its empty entries do not claim that no firmware is needed. Pin package/source revisions; distinguish an available package from the firmware installed on the actual device.
