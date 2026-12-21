# Oneli Iris decoder · 21 December 2026

**Offline ARM64 qualification passed. Hardware pending.** Astra completed Sol 1's assignment on `sol/oneli-iris`. No handset access, installation, image build or changes to Claude's branch. This is an optional decoder candidate. Use the owner-built image and its exact full module archive together. The CI module is compile evidence only.

## Integration for Claude

- [Queue](https://github.com/Drzet/razr2022_nuc/commit/6eeaafbe423a302c176ed25b4f68e297a4dc7e03) · [combined baseline](https://github.com/Drzet/razr2022_nuc/commit/4e3f699b00348aa0357b84bcd2067dffb0230156) · [kernel](https://github.com/Drzet/linux/commit/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1) · [tested changes](https://github.com/Drzet/razr2022_nuc/commit/5f7524aaee75508ddcc1de93f1d195de10fdff57).
- Take the branch delta from that combined baseline. The default build is unchanged. Recheck patch order and kernel pin if Claude advances. Keep reset trials independent. The optional build reuses the established Lynx workspace, including the disposable linux-ncm checkout. Preserve the working image, module tar and ID before a new owner build. No other experiment flags.
- From the integrated checkout, the owner can use this single build command. It selects the four optional patches, the desktop union and the separate `-dpdiag-iris1` release. It checks the local full archive after the build. Use the same local dependencies as the combined build including producer 17211909316, GPU and BT firmware. The build recipe resets its disposable kernel checkout, so keep personal edits elsewhere.

```bash
( set -e; export LC_ALL=C BASE=union TRIM=1; source tools/native-shell/iris/options.sh; bash tools/native-shell/build-combined.sh; python3 tools/native-shell/iris/check.py --archive "$HOME/oneli/shell/modules-7.3.0-rc6-dpdiag-iris1-g6ae444199945-dirty.tar" )
```

- The boot subset excludes Iris and VIDEOCC. Stage the **full** matching `modules-$REL.tar` and `.id` via the existing owner-controlled `push-modules` flow before the trial. It selects the newest archive, so check its identity first. The archive check verifies both module aliases, architecture, vermagic, dependency entries and the build stamp against the sidecars. It does not verify a flashed image. The current ramdisk preserves a matching staged tree and otherwise installs only its boot subset.
- Firmware is already owner-local. The existing `oneli-up` mounts modem_a read-only, sets the firmware search path to `/mnt/fw/image` and moves the mount during handoff. The DT requests `vpu20_4v.mbn` there. No blob goes in Git. The driver uses the ordinary MDT loader and PAS 9. The observed filename alone does not establish firmware identity or acceptance.
- Rollback uses the retained known-working image and its matching modules. For future normal builds omit `options.sh` in a clean shell. No default boot script or release change is required.

## First owner observation

After a separate owner decision to boot the matched candidate, run from the checkout on Debian. This reads module files, DT, firmware and sysfs without opening a video stream.

```bash
python3 tools/native-shell/iris/check.py --live
```

Require one `qcom-iris-decoder` and no Iris encoder. Keep the local firmware hash with trial notes. If absent, check the release, module stamp, VIDEOCC and deferred probe log before proceeding. First open initiates firmware startup. Record firmware version, PAS and IOMMU results and stop on initialization errors or instability. Use [Sol 2's kit](https://github.com/Drzet/razr2022_nuc/blob/f6f86ebe70a3b02f5bbb5ba8a57863209047a1ac/docs/handoffs/oneli-video-userspace.md) for direct 8-bit H.264 1080p60, correct frames against software, drain/restart and resolution change. Only then try HEVC, VP9, VA-API and browser playback. Check higher resolutions separately because admission uses the driver's initial 480 fps until updated. No claim of 4K capacity, latency, sustained playback, suspend or reset recovery.

## Evidence

[Run 50886710227](https://github.com/Drzet/razr2022_nuc/actions/runs/50886710227), job 157072133842, [artifact 17475322897](https://github.com/Drzet/razr2022_nuc/actions/runs/50886710227/artifacts/17475322897). Ubuntu 24.04, GCC 13.3.0 aarch64-linux-gnu. [Qualification script](../../tools/native-shell/iris/qualify.sh) consumes the combined recipe through olddefconfig, compiles the Oneli DTB, VIDEOCC object and all Iris objects, then links the module with MODPOST against the pinned producer's symbol table. This scoped build does not replace final linking of the full desktop kernel. The producer's kernel.config and Module.symvers hashes are checked in the script. All 18 baseline patches and four additions applied in order.

The read-only checker accepted the compiled candidate alias and release, accepted the original VIDEOCC module for its own release, and rejected both an older Iris alias and a mismatched release. Its stamp calculation matched the build command over 1,172 original producer modules. The final owner archive and live paths remain untested.

The final downloaded ZIP matched the GitHub digest. All five manifest entries and all 22 input patch hashes were verified independently. The ELF reports AArch64, the new OF alias and the iris1 release. The compiled sm8450_data has four pipes, no_encoder set and the 16-session ceiling. DT checks include the dedicated Oneli 7 MiB reservation at 0x9fd00000, register window, SPI 174, two IOMMU stream IDs, clock provider, power domains, reset, interconnects, four OPP rates and firmware lookup. Runtime resource mappings and the effective clock divider remain [INFERRED] until tested.

| Item | SHA-256 |
| --- | --- |
| Evidence ZIP | `1d86f792fee7ffa166f7f257153a877e4d121b0c6375719cf3b0c193474ce605` |
| qcom-iris.ko | `ed1bef7bf3c836f70d973cc1bfa7351ad634fb25549e60c7f8fdfcfe4c35e8f0` |
| Oneli DTB | `0049888fa13313e6abf7826a0cf27f4e6d804a56aedba7b26d230cbda17c1491` |
| resolved.config | `3ec45181d10efdb52bf557ecf034148df9f4980e4ecfe5f743f8f3da62ee2ab2` |
| patches.sha256 | `22f71fc5b1711c3e29aba95b55b0b0e2271bcfb29505683d22af9b9d32182ba0` |

## Source decisions

- [October review](https://github.com/Drzet/razr2022_nuc/blob/ffad8f70ee368bf021071ad377225b9bd6dd4c69/docs/history/COORDINATOR_VPU_REVIEW_2026-10-18.md) and [October handoff](https://github.com/Drzet/razr2022_nuc/blob/c0a2ae91156f14d9000c9a159cd3178fd31fbb0b/docs/handoffs/2026-10-13-vpu-tenth-recovery.md) concerned a separate, probe-disabled child-IOMMU prototype. Retain its descriptor-specific NONE/NULL/0 RESUME behavior for settings changes and drain. Use the combined kernel's existing single-device DMA model with Diting's nonsecure streams and bus reset. The older child routing, admission implementation and tests do not qualify this candidate.
- [Diting](https://github.com/royka1/linux-diting) and the [Zenfone report](https://kernelthread.org/t/20261213202621.158194-1-dev%40farias.me) support testing SM8450 Iris2 on SM8475. Use Oneli's own memory reservation, firmware and board-only node. Keep encoding excluded. The four [patches](../../tools/native-shell/patches/iris/) identify individual source commits and retain source file licensing. They cover timestamp handling, encoder exclusion, Gen2 without partial buffers, power sequencing, admission, IRQ drain and empty-frame recycling. The last patch changes common Iris code within this opt-in build. Other boards have not been tested.
- Initial run 50886173517 passed but is superseded. Review exposed that the base driver could return success for an untracked session over the limit. Final code restores Diting's 16-session ceiling and returns EBUSY on overflow with cleanup. This ceiling is not a measured concurrency guarantee.
