# Oneli · 20 December 2026 · internal Wi-Fi

Astra coordinates. [Handover](COORDINATOR_HANDOVER.md) · [rules](../AGENTS.md) · [previous queue](https://github.com/Drzet/razr2022_nuc/blob/664d88d898ec345764afa0c416e0c453b75f750d/docs/NEXT_TASKS.md). The owner relays both assignments in parallel. Start from the relayed coordination commit. Use separate branches and deliver one verified commit series per role. Do not wait for the other Sol. Report once at completion or on a concrete external blocker with the completed work preserved.

## Common experiment

Determine whether changing the firmware pair alone alters the reproducible failure after the first virtual interface is created. [Note m](notes/claude-2026-12-18-m.md) records stock firmware reaching mission mode and crashing about 0.7 s after activation. The generic laptop firmware stalled earlier in SBL. [INFERRED] Firmware compatibility is a hypothesis. The last logged WMM command does not establish cause.

Use the [combined build](../tools/native-shell/build-combined.sh), [existing helper](../tools/native-shell/wifi-up) and [kernel source](https://github.com/Drzet/linux/tree/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/drivers/net/wireless/ath/ath11k). Preserve the same Oneli board data, regulatory data, calibration, driver settings, Bluetooth state and startup sequence. No foreign board data. First planned pair, each on a separate clean boot:

- **A** — owner-local Motorola amss20.bin and matching m3.bin, reported HSP.2.0.c10.
- **B** — linux-firmware WCN6855 nfa765 HSP.1.1-04685 IOE AMSS and matching M3. Verify the [upstream file mapping](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/e477bd5942f436029cee23a9c4cfec2ea36e38c0/WHENCE). Record revision, provenance, licence and hashes. Treat earlier ChromeOS and generic builds as reserve options only.

Both roles use phase names preflight, PCIe, MHI, QMI, firmware ready, idle, interface up, scan, association, traffic, coexistence, cleanup. Distinguish observed pass, failure, unknown and skipped. Record the first failed phase, elapsed time and actual firmware identity. No hardware action, kernel rebuild, system installation, automatic startup change, publishing firmware or credentials, or edits to Claude's branches. Keep raw logs and device identifiers private.

## Sol 1 · firmware profiles and test runner

Branch `sol/oneli-wifi-kit`. Own `tools/oneli-wifi/` including tests and instructions, plus `docs/handoffs/wifi-kit.md`.

1. Build a self-contained offline toolkit with a reproducible public input recipe and local-only Motorola inputs. Validate manifest, path resolution, hashes, complete pairs and board/regulatory selection. No firmware in Git. Support synthetic fixtures without private files.
2. Prepare a reversible owner-run selector and preflight. Account for the existing helper overwriting files, firmware_class path, firmware-2.bin precedence, compressed files, symlinks, fallback directories, board-2.bin, already loaded drivers and NetworkManager activation. Avoid persistent system changes. Stop on ambiguous selection. Record which evidence proves loaded identity and which proves only staging.
3. Provide one invocation per profile, dry-run by default. Separate activation from scanning. Observe 60 seconds idle, then bounded interface-up observation before any scan. Provide optional owner-controlled association, traffic and Bluetooth checks only after stable activation. Preserve Ethernet access. Stop on firmware crash, retain sanitised evidence and restore transient changes on exit or interruption. No repeated reload loop.
4. Exercise success, missing/corrupt/mixed inputs, unintended fallback, early activation, SBL stall, post-activation RDDM, timeout, redaction and cleanup in isolation. Deliver tested source, reproducible archive with checksum, example comparison and short operator guide. Record missing live evidence explicitly. Do not wait for handset access.

## Sol 2 · independent driver and firmware investigation

Branch `sol/oneli-wifi-analysis`. Own `docs/wifi/`, any offline analysis fixtures under `tools/oneli-wifi-analysis/` and `docs/handoffs/wifi-analysis.md`.

1. Trace the actual patched kernel from firmware selection through MHI, QMI, board and regulatory selection, WMI resource setup and first vdev activation. Identify the evidence needed to distinguish pre-boot failure, activation and a later asynchronous failure. Check the trimmed build's module and tracing prerequisites from available evidence. Mark anything requiring live confirmation.
2. Compare [diting](https://github.com/royka1/diting-ubuntu) r42 patches 0087/0088 and their follow-ups, upstream NFA765 support and available Motorola CNSS2/qcacld sources. Pin commits, paths and licences. Separate transferable changes from Xiaomi board assumptions. Check whether earlier Oneli trials identify the exact IOE pair and whether firmware selection can be demonstrated without rebuilding.
3. Rank remaining explanations against the negative trials in note m. Include Bluetooth/shared power and modem coexistence only where evidence warrants. Produce a decision table covering both profiles, unexpected control success, selection ambiguity, SBL stall and repeatable RDDM. Specify the smallest discriminating follow-up and exact trace points if a later debug build is justified.
4. Verify claims with reproducible source checks or offline fixtures. Deliver the evidence table, independent review of selection risks, outstanding uncertainties and recommendation. No duplicate runner, production patch, driver build or hardware work.

## Integration and release

Astra reviews the two handoffs together before proposing the owner-run A/B test. Keep the working desktop and Ethernet available. The owner retains the alpha1 track independently of internal Wi-Fi. Remaining work includes USB Wi-Fi radio testing, longer stability checks, release-mode validation, firmware redistribution review, release notes and tagging. No release action assigned.

## Deferred

- **Why Bluetooth start-up during the parallel Debian boot reset the phone** (avoided by starting BT in the ramdisk). Leads and the next check are in native-status.md.
- **Rare USB-C stall** after a reboot with the dock attached (avoided by starting Linux in place from charging mode).
- **4-lane DisplayPort** (1440p@144 on a DP input).
- **USB-C → DP adapter** (black picture, AUX dies).
- **Audio** (DP audio needs ADSP AudioReach; USB audio via the dock works).
- **Internal panel, hardware video decode, volume-up, modem, mDNS, suspend.**
- **Bluetooth address:** a real address only via a local overlay, never committed.
