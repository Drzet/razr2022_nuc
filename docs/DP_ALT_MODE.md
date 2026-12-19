# USB-C DisplayPort Alt Mode · integration and test plan

## Current target · 18 December

[First video and dock evidence](history/DP_REVIEW_2026-12-18.md) supersedes the starting assumptions below. Reproduce the corrected stack, then demonstrate visible 1080p60. Record initial modes before any detect request. Exercise dock → PC → dock repeatedly, including both orientations and a sink swap while docked. Track USB role and DP independently. Record teardown errors and restore ACM. Separate any UCSI reload or manual detect from unaided success. Treat 1440p60 as an additional advertised-mode test.

## Original hardware target

Show a recognisable CPU-rendered pattern on an external monitor through the Razr's USB-C port. Target advertised 1920 × 1080 at 60 Hz. Record any lower working advertised mode as partial progress. A working monitor takes priority over Ethernet or USB3. Test USB2 data coexistence and powered-dock Ethernet in the same campaign where possible. Record power role and battery trend independently. A sink indication alone does not establish sustained charging.

[Recorded shell and hardware results](NATIVE_SHELL.md) · [active owners](NEXT_TASKS.md) · [recovery](RECOVERY.md)

## Historical USB-only starting point

- Drzet/linux [c16cf8c8](https://github.com/Drzet/linux/commit/c16cf8c8efab18142f931a9f703bf5281098691a), release `7.3.0-rc6-uartdiag-gc16cf8c8efab`, producer 17033697085. Preserve Assignment 19, consumer 17037911594 and the existing shell sources and evidence.
- [Claude snapshot](https://github.com/Drzet/razr2022_nuc/tree/7b611f1c836796610625f79026b1e0a48d94bb02/tools/native-shell), [patch inventory](native-shell-patches.json) and [hardware note](https://github.com/Drzet/razr2022_nuc/blob/8f9d35aa4c9a4ae286710ad817bb86384b2326c7/docs/notes/claude-2026-12-16-h.md). Reuse only relevant parts of 0001–0004 and their actual prerequisites. UCSI device/sink and partner detection were reported. Patch 0004 wires USB2 only. It does not establish Alt Mode, monitor detection, host mode or VBUS supply. The later init respawn change needs verification. Do not enable the full startup script or passwordless SSH by default. Preserve read-only firmware handling if needed.
- [Prior graph and AUX evidence](https://github.com/Drzet/razr2022_nuc/blob/2f992d150b5c13b5f98c59e4b7fb9ee802ed918d/docs/handoffs/2026-10-11-displayport-oneli.md). The isolated GPIO-SBU driver passed [host, schema and ARM64 CI](https://github.com/Drzet/linux/actions/runs/38987006218). Reuse that evidence for unchanged code. Recheck integration against the current base.

## Shared interfaces

| Interface | Responsibility and invariant |
|---|---|
| USB2 data | USB owns connector port 0 to DWC3 HS, PTN3222 and UCSI data-role changes. Keep the proven PM8350C GPIO7 reset configuration. |
| Orientation and mode | GLINK alone consumes TLMM91. USB verifies forwarding to Type-C switches, muxes, retimer and DRM HPD. Trace the actual signal route on this kernel. |
| Main link | USB owns connector port 1 through PS5169 ports 0/1 and TLMM19 enable. Display owns the QMP DP side through MDSS DP0. Boot reconciles combo PHY ownership, resources and reciprocal endpoints. |
| AUX | DisplayPort owns connector port 2 through independent GPIO-SBU mux. Prior schematic mapping is TLMM2 OE_N active low, TLMM71 SEL active high and shared L2B. [INFERRED] Installed WAS7227Q population remains unverified. No PS5169 AUX endpoint or FSA4480 enablement. |
| Power and pin control | Validate votes, supplies, pin conflicts, safe states and the existing TLMM reservations across all fragments. No inference of measured voltage from a requested regulator vote. |
| Userspace | Discover actual DRM and network devices dynamically. Preserve a bounded local session with no dependency on a simultaneously connected USB host. Keep test data in RAM. |

Each producer publishes one stable fragment or series with base, required Kconfig, module order, exported labels, owned resources, negative tests and known gaps. Boot checks the contract directly and integrates compatible work on its isolated branch. Only incompatible shared decisions need Astra. Avoid repeated complete kernel builds for individual fragments.

## Evidence for one supervised campaign

1. Record exact candidate and dock/cable/monitor, stock A and recovery readiness. Distinguish physical DP Alt Mode from a USB graphics adapter. Carry forward the approved RAM-only recovery policy.
2. Verify shell, release and native identity. Arm bounded collection before swapping the cable. Establish in advance how the observation survives ACM disconnect and how the operator regains control. No assumption that an ACM terminal remains online during host mode.
3. Capture partner and data/power roles, DP negotiation and pin assignment where exposed, mux orientation, HPD, DRM connector state, AUX/DPCD and EDID results. Record the first failed stage and pertinent errors. An unavailable trace is unknown.
4. Use an advertised mode and a distinct test pattern. Record successful modeset, link state and actual visible output separately. Verify detach, reattach and both orientations when available. If video works directly but fails via the dock, preserve both results.
5. Where available test wired Ethernet concurrently, confirm traffic and report power behaviour. Record return to ACM or the reviewed recovery path and verified stock A. Preserve only sanitised evidence in GitHub.
6. For acceleration, repeat the same visible test with a verified hardware renderer, record driver identity, render node, errors and sustained output. Keep the software reference available for comparison.

This plan assigns no handset action. Record offline validation and physical observations separately. A failed optional dock feature does not invalidate demonstrated video.
