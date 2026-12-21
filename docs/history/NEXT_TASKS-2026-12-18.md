# External display and dock · 18 December 2026

Astra coordinates. Read [review and exact inputs](DP_REVIEW_2026-12-18.md), [integration plan](DP_ALT_MODE.md) and [workflow](WORKFLOW.md). This replaces the [first-video queue](https://github.com/Drzet/razr2022_nuc/blob/f0683bb665ca80787ed3927d25eec48e5e459893/docs/NEXT_TASKS.md). First video is reported. The next target is a reproducible boot with stable dock reconnect and visible advertised 1080p60. GPU work proceeds independently.

Resume existing razr/oneli-dp-<role> branches in both repositories without rewriting history. Use Drzet/linux `ace8dc04c05158935aa8ee2071760acdface9289` as the integrated reference. For new kernel work based on that tree use razr/oneli-dp-<role>-v2 if the old branch diverges. Boot alone owns shared DTS and final integration. Keep project handoffs in docs/handoffs/dp-<role>.md. Publish pinned interfaces early and consume each other's updates directly. Complete research, implementation, focused tests, applicable ARM64 builds, debugging and verified handoff autonomously. Reuse unchanged qualifications. Report once at completion or a concrete external blocker with preserved progress. Distinguish offline tests from physical evidence.

## Boot 8 · boot

Produce a clean, reproducible CPU display release from the integrated reference. Own Claude's 0001/0006/0007/0009 reconciliation including upstream provenance, read-only UFS prerequisites, display AXI and SM8475 UBWC. Verify the actual match and module load order before MDSS. Preserve the known working combination as reference and account for config differences. No manual replacement module. Publish stable source, release and module contract to Userspace and GPU1. Integrate source-backed fixes from USB and Display when ready, keeping experimental fixes separable.

Verify DT, config, module dependencies, firmware path and size/placement with the actual consumer. Complete offline packing and independent saved-image readback where inputs permit. Record hashes, retained artifacts, exact owner-local step for any inaccessible inputs and one consolidated recovery and trial plan. Preserve USB-only and previous DP artifacts.

## Userspace 5 · userspace

Finish the provisional toolkit against Boot's corrected release. Own runtime firmware setup, verified read-only modem_a with no journal replay before PAS, readiness checks and explicit failure handling. Keep unrelated partitions untouched. Resolve the complete module closure including UBWC, dock Ethernet and DP before cable swap. Automate any required RAM staging and verify hashes. No dependency on the original host after detach. Keep network services opt-in.

Use dynamic connector and framebuffer discovery. Exercise advertised 1080p60, record actual mode and visible-pattern instructions, preserve 720p fallback and distinguish initial modes from re-detection. Capture role, EDID, link, teardown, traffic and return-to-ACM evidence across swaps. Retain bounded cleanup and independent recovery. Test failures, stale roles, reconnect and timeouts on fixtures and ARM64. Deliver a release-bound archive and manifest directly to Boot.

## USB 3 · usb

Own stale UCSI after dock → PC → dock. Trace partner removal, GLINK notifications, role-switch and DWC3 state when DP works but USB stays device and reports ENOTCONN. Cover initial enumeration flapping and gadget loss. Test repeated cycles, delayed or missed events, orientation, USB-only and DP coexistence. Deliver a justified fix with regression tests and ARM64 checks or precise instrumentation if evidence cannot distinguish causes. Treat UCSI reload as a diagnostic control. Preserve sink behaviour and ACM recovery. No forced VBUS.

## Display 3 · display

Own hotplug mode loss, MDP clock behaviour and DPU disable timeouts. Trace HPD through final link limits, mode validation and re-probe using Claude's two sinks. Separate missing advertised modes from failed scanout. Investigate the 85.714 MHz observation and RCG warning independently. Evaluate perpetua 4ab7e23 against this SoC before considering a power-cycle change. Boot owns UBWC and AXI integration. Deliver tested fixes or targeted diagnostics with ARM64 evidence, repeated teardown tests and a 720p/1080p60/1440p60 validation matrix. No forced unsupported modes.

## GPU1 · gpu

Start Drzet/linux razr/oneli-dp-gpu from the integrated reference above. Consume Boot's corrected series when pinned. Proceed now with isolated A730, GMU, firmware, power and 3da0000 SMMU work. Provide Boot a separate DT fragment. Deliver a build-tested acceleration variant and Mesa Freedreno/EGL workload with render-node checks, software fallback detection, sustained output and recovery criteria. Preserve CPU scanout. Hardware claims await physical evidence. Defer Vulkan and VPU.

## Other roles and scope

DisplayPort (aux) complete, idle unless a specific routing failure arises. Tester retains earlier evidence. Boot and Userspace own the next matrix. Power, internal panels, Wi-Fi and persistent installation remain parked. Offline work only. No handset, live USB, partition writes, slot changes, private transfers or promotion. Existing owner permissions remain unchanged.
