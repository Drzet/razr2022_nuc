# Round 24 · Acer baseline audit · 12 December 2026

**Owner-local, read-only gate. All agents paused.** Round 22 remains suspended. See [status](STATUS.md) for accepted Round 23 hashes and hardware evidence. No new builds, adapter work, device commands or repeats of Test 5.

Use the [pinned Boot checker](https://github.com/Drzet/razr2022_nuc/blob/5577916b9d09d0291271f1c78b8378ce4f3c8e76/scripts/package_oneli_v4.py) on the Acer. In that checkout with Python 3 and liblz4.so.1, the full audit is:

```sh
python3 -B scripts/package_oneli_v4.py audit --inputs "$HOME/oneli"
```

The coordinator's standalone oneli-check23.pyz invokes the same audit and prints only the fields needed for review. SHA-256 `82f5d39fc824e6c1d69f340221a445ac803b65512cf7d9cdaeaa2187d9c8d4db`. Return the summary or first error only. Keep all images private.

Verify boot.img, vendor_boot.img and mainline-diag10.img against STATUS. Require the exact producer Image, a compared stock header, legacy LZ4/newc, actual generic length and baseline init hash. Review archive path, non-init content and metadata differences. Resolve errors without relaxing hash checks or substituting stock reconstruction. Never overwrite the original files.

After review, coordinator may select local pack and independent verification using only the accepted init from artifact 16637838768. Inspect the new manifest before selecting a temporary trial. USB controller observation and serial integration remain deferred until a kernel-specific result.
