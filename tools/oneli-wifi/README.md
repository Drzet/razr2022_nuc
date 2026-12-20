# Oneli offline Wi-Fi comparison kit

Scope: offline input preparation, read-only candidate precedence prediction, synthetic transaction/failure fixtures, structured log evidence summarization, and bounded owner-run passive observation of local system state. Includes opt-in reversible local firmware-path, per-boot NetworkManager preparation and single local driver registration/teardown. Default observation is passive; explicit health-check mode performs ordinary local functional checks. Offline and read-only commands make no system changes and run as an ordinary user. Explicit maintenance apply mode requires local privileges and makes only the documented reversible per-boot changes. Keep firmware inputs, manifests and raw device logs outside Git.

## Provenance and controlled variables

- A is owner-local Motorola stock amss20.bin/m3.bin from the same extraction, reported HSP.2.0.c10; the manifest verifies bytes against the local inventory, not their authenticity.
- B is linux-firmware commit e477bd5942f436029cee23a9c4cfec2ea36e38c0, ath11k/WCN6855/hw2.0/nfa765/{amss,m3}.bin, HSP.1.1-04685 IOE. Pinned WHENCE lists the hw2.1 files as links to hw2.0. See https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/e477bd5942f436029cee23a9c4cfec2ea36e38c0/WHENCE and the adjacent nfa765/Notice.txt. The public pair and Notice.txt can be checked against pinned Git objects, or against the independently verified exact release bytes supplied by the owner. Local-file verification is explicitly distinguished from a pinned repository checkout. Do not redistribute firmware.
- Both use the exact same owner-local stock bdwlang.elf.oneli.epa and regdb.bin. Claude note m reports testing the v2 ELF. No change to calibration, Bluetooth, driver settings, kernel or startup.
- For strict checkout mode (default), prepare the public checkout using a fresh directory. Review Notice.txt locally.

```sh
git clone https://gitlab.com/kernel-firmware/linux-firmware.git inputs/public
git -C inputs/public checkout --detach e477bd5942f436029cee23a9c4cfec2ea36e38c0
```

The upstream repository is identified in the official [kernel mirror README](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware.git); the [introduction record](https://lists.infradead.org/pipermail/ath11k/2025-August/007765.html) confirms the nominated build. Both upstream GitLab and kernel.googlesource Git access failed certificate validation in the qualification environment. TLS verification must remain enabled. On an owner-controlled host with trusted network access, retain the following hash record and review Notice.txt locally:

```sh
python3 kit.py provenance inputs > provenance.json
```

Alternatively, place exactly the reviewed replacement amss.bin, m3.bin and Notice.txt in inputs/public/ (no repository, no nested ath11k path). The local verifier checks each file size and complete SHA-256 against the independently verified original 04685 IOE release. It never falls back to another source. Read the [provenance record](https://github.com/Drzet/razr2022_nuc/blob/d1538a0f08702dcd5617b512a27ea802f9cdb296/docs/handoffs/wifi-kit.md).

```sh
python3 kit.py provenance inputs --public-source local-files > provenance.json
python3 kit.py manifest inputs --public-source local-files > manifest.json
```

Schema 2 records public_source as checkout or local-files. Legacy schema 1 is checkout-only. Manifest validation repeats the correct verifier, including Notice.txt; a wrong or mixed file never qualifies even if supplied as a new manifest. The local-file mode has an upstream introduction byte match, not independent retrieval of the pinned Git tree.

Place private files in inputs/stock: amss20.bin, m3.bin, bdwlang.elf.oneli.epa, regdb.bin. No symlink inputs. Create and retain the manifest locally. Keep the same manifest for both profiles; do not regenerate it if the inputs change without requalifying them. In checkout mode create it with the default command below; for local-files use the explicit source command above.

```sh
python3 kit.py manifest inputs > manifest.json
python3 kit.py prepare inputs manifest.json A
python3 kit.py prepare inputs manifest.json B
```

The default is dry-run. An explicit --stage argument creates only a fresh working directory, containing the chosen pair and identical board/regulatory files. It is not a live selector. Delete the private staging directory after use. Never direct this output at system firmware directories.

## Why staging alone is insufficient

At Drzet/linux commit 6ae444199945eae07c5e3dccec9b9e6ed33e8dd1, core.h's ath11k_core_create_firmware_path selects firmware-name or the compatible-table usecase, except board files. core.c lists five QCOM NFA765-compatible reference boards, not Oneli. fw.c tries firmware-2.bin first, and mhi.c consumes embedded AMSS when present. qmi.c handles embedded M3. drivers/base/firmware_loader/main.c uses custom, release updates, updates, release and base roots. Compressed variants, symlinks, board-2, cached/built-in firmware and loaded modules prevent inferring identity from staging alone. Existing tools/native-shell/wifi-up overwrites the selected pair with stock and activates the interface; do not use it unchanged for the comparison.

```sh
python3 kit.py audit / "$(uname -r)"
```

Pass the actual custom firmware_class path via --custom-path when configured. This read-only inventory is deliberately conservative: any competing candidate or loaded module is ambiguous. It checks common raw/compressed candidate names and broken symlinks, not every possible kernel lookup, cached or built-in firmware. It does not prove actual selection or enforce NetworkManager state. The coordinator must review the actual driver load path and independently verify system state before approval. Do not disable networking globally; retain wired access.

## Read-only prediction and offline fixtures

Given a captured filesystem root, release string, validated inputs/manifest and independently established firmware-name assumption, predict candidate precedence. This new command separates API2 container and board candidates from raw expected pair selection, reports internal hashes, and treats compressed-only, broken, mismatched or ambiguous candidates as inconclusive. It does not prove cache, built-in, platform fallback, exact live selector, or actual firmware consumption. It never changes the inspected tree. A clear prediction is not an authorization or a live selection result.

```sh
python3 qualification.py predict CAPTURE_ROOT RELEASE inputs manifest.json A --selector base
python3 qualification.py predict CAPTURE_ROOT RELEASE inputs manifest.json B --selector nfa765
python3 model.py A success
python3 model.py B fallback
python3 -m unittest -v
```

The model uses exclusively fake state and time. In-memory isolation, restoration, failure, and optional-stage results are synthetic; no Linux driver, NetworkManager, AP, Bluetooth or device I/O is implemented. Both profiles exercise all nine scenarios, including interruption and failed restoration. Optional-stage simulation is off by default. It cannot operate or crash a real device.

An existing owner-local text log can be summarized without exporting raw text, network identifiers or device identifiers. The summary counts marker-bearing lines, not confirmed failures or timing; even a negative/historical mention contributes to counts.

```sh
python3 summarize.py PRIVATE_LOG > summary.json
python3 qualification.py compare example-A.json example-B.json
```

A comparison remains inconclusive if restoration or preflight is unverified. Both profiles must independently show affirmative matching firmware identity, ordered PCIe/MHI/QMI/firmware-ready milestones, and at least 60 seconds of verified idle before an activation verdict is possible. A reported activation failure is separate from an explicit RDDM report; an earlier-phase failure is not proof about activation compatibility. Example inputs deliberately have unknown cleanup.

## Reversible local preparation and recovery

maintenance.py implements a real, scoped preparation session with a dry-run default. The apply gate accepts only the assigned motorola,oneli DT identity, missing WLAN driver/binding/interface, known WLAN PCI function present, an initially empty firmware custom path **or the documented read-only /mnt/fw/image baseline**, and a named, connected wired interface. The explicit wireless name must be owner-confirmed. For a nonempty documented baseline, it requires the read-only mount and preserves unrelated firmware lookup via links to the unchanged original tree. It checks that the firmware-loader mount namespace and root match PID 1, records the exact original parameter and baseline identity in a private session journal, and refuses unexpected external changes. In driver registration mode it checks QRTR/MHI and the module dependency plan before changing either firmware selection or NetworkManager. It stages a validated complete pair under a private per-boot directory, predicts candidate precedence including API2 conflicts, requests a single device-specific runtime NM exclusion and reloads only NM configuration. It checks merged config, selects and reads back the temporary firmware-loader path, then monitors the unchanged wired and unloaded-driver state during a bounded interval. A live interface's effective unmanaged state cannot be verified before enumeration; a scoped declaration is not proof of such isolation. The default preparation-only mode does not load a driver or initiate radio activity. See the explicitly gated driver registration mode below.

Pinned kernel source: [firmware search path](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/drivers/base/firmware_loader/main.c), [string parameter copy/store](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/kernel/params.c). [NetworkManager runtime configuration](https://networkmanager.dev/docs/api/latest/NetworkManager.conf.html) and [reload conf](https://networkmanager.dev/docs/api/latest/nmcli.html) are supported interfaces. Clearing an empty parameter uses a counted NUL write, not a newline; actual handset behavior is not yet verified.

Dry-run validates inputs and does not alter the system:

```sh
python3 maintenance.py prepare inputs manifest.json B --selector base --wireless WIRELESS_IFACE --wired WIRED_IFACE
```

After coordinator review, the operator may explicitly authorize the same **preparation-only** command with --apply, with appropriate local privileges. Do not externally load the driver during the preparation-only interval. The separate opt-in registration mode owns its own single load. On normal exit or a handled interruption, the session restores the exact original firmware path (including /mnt/fw/image when applicable), removes its exact NM configuration file, reloads config, and removes private staging. State changes by external actors are never silently overwritten; if a driver appears, cleanup is intentionally deferred and the retained /run session is reported. Never delete retained firmware manually while it might be referenced.

For a retained preparation with the driver absent, use the recovery subcommand with the reported session name and actual interface names. It validates the retained session journal, baseline mount identity and its exact exclusion ownership, refuses an external path or active driver, and restores only its own changes. Recovery defaults to dry-run; --apply requires explicit operator approval. A normal reboot also clears the per-boot staging and runtime configuration; no persistent boot change is installed by this toolkit. A recovery refusal is not restoration success.

The real adapter is tested on temporary synthetic system paths and mocked status/reload interfaces, plus transaction failure injection. Restoration of kernel/NM state is still hardware-unverified. This is not authorization to automate radio activation or to operate during an external driver-load race.

## Single driver registration and ordinary-use observation

The same maintenance transaction has a separate explicit --register-driver option. It first inspects the normal modprobe dependency plan and rejects overrides, unknown dependencies, missing QRTR/MHI readiness, and unrelated module-state changes. Only the assigned initially absent ath11k and ath11k_pci modules may be introduced; use the documented current baseline with prerequisites already present. It performs one ordinary local module registration (no retries), waits a bounded time for the nominated interface to bind to the assigned PCI function, confirms actual NM unmanaged state and interface-down state, observes the expected firmware identity marker, and then observes a 60-second down-state interval. Absence of a marker or competing markers remains inconclusive; no claim of AMSS/M3/BDF consumption follows from version text. No source patches or driver settings are changed.

The opt-in --observe-owner-use SECONDS option (10–120; default off) permits a bounded passive observation window only after the down-state interval qualifies. The tool announces when the window opens, never initiates radio activation, radio discovery, association or test packets, and stops on unexpected state changes or review-required diagnostic markers. If ordinary use is independently initiated, it samples whether interface-up state remains stable for ten seconds. It can read existing association status, local interface counter changes and a connected Bluetooth device predicate; these are not connectivity/coexistence performance verification. No raw SSID, MAC, BT name, journal, or traffic is exported. The read-only scan-cache query counts cached BSS entries, never initiates a scan and never establishes fresh scan success. The actual registration result includes an ordered events array accepted by the comparator. Positive MHI mission-mode, QMI identity and firmware-ready messages are matched to the nominated PCI function and current monotonic observation window; missing debug messages or ambiguous identities leave phase evidence unknown. Exact scoped RDDM messages after observed activation can be reported separately from generic diagnostic markers. The passive observer does not infer boot milestones from generic marker counts.

Cleanup attempts removal of only the two newly introduced local driver modules, without force and without removing preexisting dependencies. If insertion outcome is uncertain, removal fails, or an unrelated module change is detected, retain firmware staging and NM exclusion and report recovery required. Normal removal must precede restoring path and network configuration. This prevents an active driver from unexpectedly consuming fallback bytes. Verify actual module and device state before any recovery.

The local driver command semantics are documented by [modprobe](https://man7.org/linux/man-pages/man8/modprobe.8.html) and [rmmod](https://man7.org/linux/man-pages/man8/rmmod.8.html); read-only link and Bluetooth predicates follow [iw status](https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html) and [BlueZ status](https://manpages.debian.org/trixie/bluez/bluetoothctl.1.en.html). All newly implemented actions are qualified only with mocked system interfaces. Coordinator review is required before an operator session.

## Owner-run passive readiness observation

runtime.py validates the non-synthetic manifest, inspects current firmware lookup candidates without changing them, reads local interface flags/carrier and NetworkManager status, and samples only when the wireless interface is already down and unmanaged and the wired link is present. It stops on ambiguous prediction, unknown/changed state, interruption, or its bounded observation duration. The only subprocesses query device status and existing kernel journal records. The network manager, kernel path, modules and interfaces are never changed, and actual live identity and hardware restoration remain unverified. Wire carrier and NetworkManager state are indicators, not a proof of traffic. An operator must independently establish the approved system state using normal controls; the observer never initiates radio activity.

```sh
python3 runtime.py inputs manifest.json A --selector base --wireless WIRELESS_IFACE --wired WIRED_IFACE --seconds 60
```

Use the independently established selector and actual interface names, not guessed names. The default duration is 60 seconds, maximum 120. The JSON includes bounded samples and marker counts only. No raw logs or interface names are emitted. Resource cleanup of the observer is not network/driver restoration. The observer is tested using mock command responses and temporary synthetic sysfs and firmware paths, not a handset. A profile prediction, observed state, or diagnostic marker cannot prove which pair was consumed. Do not treat this passive observation as complete readiness for an autonomous activation run.

## Comparison evidence

Use separate clean boots. Owner-controlled procedure only after coordinator approval: confirm preflight, PCIe, MHI, QMI, actual firmware version, interface remains down for 60 s, then observe interface up for at least 10 s before considering optional scan/association/traffic/coexistence. Stop at RDDM, SBL stall, timeout, premature activation or ambiguity. Do not repeatedly reload. Record cleanup honestly. The default passive observer and registration-only mode do not initiate network activity. The explicit health-check mode below performs normal local checks without asserting hardware-verified restoration. The owner conducts approved ordinary-operation checks separately using existing supported system interfaces. Do not use this package as an executable fault-reproduction workflow; failures are represented as offline mock fixtures and reported observations.

The registration JSON contains an events array for the comparator. Save the two separate sanitized JSON reports locally, pass the complete report JSON files to the comparator (or compare their extracted events arrays). Record only allow-listed JSON events (see example). Elapsed time is monotonic seconds since experiment start. Use unknown/skipped when not demonstrated; a firmware version indication is not independent proof of matching M3 or board bytes. Never export MAC, SSID, serial, IP, raw dumps or logs.

```sh
python3 kit.py evaluate A example-A.json
python3 kit.py evaluate B example-B.json
python3 qualification.py compare example-A.json example-B.json
python3 -m unittest -v
python3 package.py
```

Examples are synthetic scenarios, not trial results. A reports RDDM after activation; B reports a stable activation with later phases skipped. No claim that this is actual B behavior.


## Automatic normal-operation health checks

After validating both firmware inputs and reviewing the correct selector for this handset, request a single session on one selected profile. No interactive steps occur within a session. The dry-run default validates inputs; explicit apply is required for any actual operation. Existing preparation and observation modes remain available.

```sh
python3 maintenance.py prepare inputs manifest.json B --selector base --wireless WIRELESS_IFACE --wired WIRED_IFACE --register-driver --health-check --apply
```

The session performs the normal local checks only after driver registration, current scoped identity confirmation and the existing 60-second down-state observation. It attempts one normal administrative activation, checks stability over ten seconds, and runs one ordinary scan. Scan output remains local; only completion and the count of returned entries are reported. No repeated activation, custom packets, forced recovery or firmware change occurs in the health-check stages. Health checks use a 180-second overall operation deadline plus separately bounded cleanup commands. On a timeout, diagnostic failure or unexpected state the session stops and enters cleanup.

The optional `--connection-uuid SAVED_WIFI_UUID` uses an explicitly nominated existing owner Wi-Fi station connection; there is no interactive password entry. Only a temporary NetworkManager clone is modified/activated, with autoconnect disabled, IP addressing disabled for association-only checks, and no changes to the saved profile. `--local-peer PRIVATE_IPV4` enables IPv4 DHCP on that clone with a dedicated routing table and an interface-scoped routing rule; default routes and DNS are disabled and all main-table routes must remain unchanged. The peer must belong to the owner's directly connected local network and respond to normal ICMP echo. `--bluetooth-coexistence` additionally checks local-peer reachability while an existing Bluetooth connection remains connected; it does not pair or connect a Bluetooth device or certify Bluetooth throughput/audio. These arguments require the saved connection UUID, and coexistence requires the local peer. The UUID and address are not exported.

Optional connection setup requires NetworkManager support for temporary clones and device-specific management, plus `ip`, `iw`, and for peer checking `ping`. If unavailable, the stored credentials require an interactive agent, or a route slot is already occupied, the corresponding session refuses or stops, rather than falling back to wired traffic or another network. Cleanup deletes only the toolkit-owned temporary profile, restores the local interface state, and removes the newly registered WLAN driver before restoring the firmware path and isolation. Cleanup uncertainty is reported rather than claiming restoration. If a temporary health profile remains after interrupted cleanup, recovery refuses to certify restoration; the per-boot profile is not persistent across a reboot.

Use separate sessions/clean boots for the A/B comparison; this mode does not automatically retry a failed driver or switch firmware. To compare with an existing opposite-profile report automatically, append `--reference-report PREVIOUS_REPORT.json` to the single-session command. The complete reports are also accepted by `qualification.py compare A.json B.json` (A first). The sanitized report includes the ordered `events` array used by the comparator, and individual health-check outcomes. Comparison still requires affirmative prior boot evidence for both sessions; missing debug records remain inconclusive even when normal operation appears successful. No hardware validation has been performed. Normal-operation checks are not a crash-reproduction procedure.
