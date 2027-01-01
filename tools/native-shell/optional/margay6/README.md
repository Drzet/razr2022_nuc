# margay6: commit-based kernel, no release

Pinned Drzet/linux `oneli/margay6` at `d5df204919b0b0b39c66866653577ba068ed6179`, tree `83ea0310127e07a830e2489c10135dee178924aa` (#189). It already contains the four folded repairs, including the flip full latch. No old branch or recipe changes. The extra patches are, in order:

- #142: `usb-a-charger/0002` and corrected `0003` (#178). Log the UCSI partner flags and adapter properties 6/7; no current/limit change. Do not select connector repair `0001`.
- #156: the exact `0001-l2.patch` from `power/margay5`, non-legacy upstream host-only L2 message. No autosuspend policy change, no wake IRQ changes. No #101 candidate.
- #159: the exact `0001-decision.patch` from `power/margay5` adds a disabled-by-default genpd idle-decision tracepoint. No governor or Wi-Fi timer policy change. The measurement itself is not part of this recipe or startup.

#151: starts with the actual [running config](../../../../docs/evidence/margay5-running.config), SHA-256 `1a1e9bcd964eb28c7312a7123c89bbbccb2464ba4f4da72f5561f8395e412af0`, not the original producer config. `build` stages it as `ART/kernel.config` and calls the unchanged `build-commit.sh` with `BASE=producer`. The latter runs the existing olddefconfig and exact requested settings checks; `check-recipe config` compares the actual completed config with the running one and rejects any missing floor, dependency, demotion, unexpected change, or wrong count. Coordinator's #151 olddefconfig result: 45 settings added, 40 modules, five built-ins (NF_CONNTRACK_MARK, NF_NAT_REDIRECT, XFRM, CIFS_DEBUG, CIFS_STATS2). SMB1/2.0 off; existing enabled settings preserved.

#159: the exact `event.config` is appended after the network requests, with each unset directive translated to `CONFIG_NAME=n` for the unchanged builder. Both the fragment and its original `check.py` are pinned by content. The config checker runs the event checker and requires only the event-tracing Kconfig closure in addition to the 45 network settings; the packed image checker requires the embedded configuration to equal the checked final configuration and the baseline image to match the captured running configuration. No tracer is activated and there are no boot trace parameters or automatic captures. The coordinator already verified the combined olddefconfig and compilation of the five touched files in #189. On a PC use `CROSS_COMPILE=aarch64-linux-gnu-` with `check-config.py prepare`; a different compiler requires normalising the baseline via olddefconfig first and separately reviewing tool-derived changes, not relaxing the cat5 recipe gate.

Before a release, `./check-recipe source` checks the inherited margay5 recipe and exact inputs; `tree` checks every source file against the pinned commit plus the four patches. After building, `config` checks the full delta, `build` checks image config, DT (only fixed BT address removed) and ramdisk against margay5. The size report checks the actual 96 MiB boot_a ceiling, packed image and module archive deltas; raw Image delta when both files are retained. The module list must retain all previous modules. Existing firmware, late-start, fingerprint and hardware feature checks stay. An actual size result awaits the approved build.

## After coordinator review and owner's agreement only

| cat5 command in this folder | What it does |
|---|---|
| `./run build` | isolated build, checked against retained margay5; no phone |
| `./run ram` | verify margay5 boot_a and module sets, keep its existing userspace, stage only new modules, one RAM boot, read-only checks |
| `./run result` | confirm that exact RAM start, boot_a unchanged |
| `./run install` | separately released installation of the checked image; then finish |
| `./run finish` | verify installed boot_a, matching modules and read-only checks |
| `./run back` | restore the recorded margay5 image if needed, or normal reboot from RAM; remove only the new module set |
| `./run back-fastboot` | only if this recorded installation was interrupted and normal rollback cannot identify boot_a; owner deliberately enters fastboot and confirms restoring checked margay5 |

Release files as before: full recipe hash alone in `released-build`, `ram HASH` in `released-starts`, `recipe HASH` in `released-boot_a`. **None is supplied.** A prior RAM pass is required for installation, coupled to boot ID and image hash. The rollback identity and matching candidate set are retained before any phone changes; restoring margay5 does not require the candidate files or current recipe. If the set record is damaged, leave its modules alone and report deferred cleanup. The existing modem, flip, memory and desktop files remain in place. No APN questions, no service installation, no change to memory mode, no unattended test, 30-minute discharge, charging test, mobile-data toggle or downloads. Check gauges, clocks, memory policy, modem status and kernel log, using existing ordinary startup; no manual load/charge tests. For #142 collect the messages on ordinary USB-A, cat5 and dock connections later, with `oneli-ucsi status` and `oneli-adapter`; the repair remains held.

## Offline evidence

The four patch files applied and reversed cleanly with Git on the five exact source files fetched at the pinned commit. Running config verified by its full hash; the explicit floors in options are derived from it, keeping existing built-ins. The coordinator already ran the actual olddefconfig in #151. Shell syntax and new Python syntax checked. Full build, image and phone checks have not run. No release or hardware claim.
