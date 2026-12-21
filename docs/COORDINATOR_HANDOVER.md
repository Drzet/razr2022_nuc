# Coordination · 21 December 2026

The owner transferred coordination from Claude to **Astra (Coordinator pi)**. This supersedes the [19 December pause](https://github.com/Drzet/razr2022_nuc/blob/664d88d898ec345764afa0c416e0c453b75f750d/AGENTS.md) and [previous handover](https://github.com/Drzet/razr2022_nuc/blob/664d88d898ec345764afa0c416e0c453b75f750d/docs/COORDINATOR_HANDOVER.md). Claude's branches remain intact. The owner merges PRs, runs hardware sessions and controls releases. No earlier agent assignments or polling jobs resume automatically.

Start at [NEXT_TASKS](NEXT_TASKS.md). The Wi-Fi experiment is closed. Preserve Kot’s working Profile B and coordinate existing USB teardown work before dispatching anything new. The owner relays assignments. Report completion or a concrete blocker with evidence.

## 21 December update

The owner reports cold-boot resets even without the dock. Claude is to review those separately. The [graphics and video checks](STATUS.md) confirm Vulkan device discovery and local VPU firmware files. Iris still lacks a usable decoder device. The [two proposed offline tasks](NEXT_TASKS.md#video-acceleration-proposal) await owner relay.

## Shared video build

Use [claude/native-shell at 4e3f699b0034](https://github.com/Drzet/razr2022_nuc/blob/4e3f699b00348aa0357b84bcd2067dffb0230156/tools/native-shell/build-combined.sh) as the integration reference for both video tasks. This pins the project patch series on Drzet/linux `6ae444199945eae07c5e3dccec9b9e6ed33e8dd1`. The queue PR defines scope. Its main-based tree does not define the image.

- Sol 1 should use a separate work branch from this reference and supply the kernel changes as reviewable patches for the existing `EXTRA_PATCHES` and `EXTRA_CONFIG` inputs. Preserve the default build and patch order. Sol 2 should consume the same driver interface without maintaining a separate kernel.
- Before integration, compare Claude’s latest head with this pin, reconcile newer reset fixes and verify patch application and resolved config against the chosen combined revision. Record its SHA and patch order. Coordinate one owner build with Claude. Keep Iris optional so reset testing can proceed independently. No direct writes to Claude’s branch.

## Baseline to preserve

- [Installed system report](https://github.com/Drzet/razr2022_nuc/blob/bc93a4e954b4afb6182fe7d6211bf2bf39229b66/docs/native-status.md), 19 December 23:15. Debian 13, Plasma Wayland, accelerated dock display, Bluetooth and wired networking. Lab image oneli-shell-923cfdfe.img from 40d2d44, 421 modules reported installed. This supersedes the RAM-only and stock-Android assumptions of earlier rounds.
- [Build recipe](https://github.com/Drzet/razr2022_nuc/blob/664d88d898ec345764afa0c416e0c453b75f750d/tools/native-shell/build-combined.sh) uses Drzet/linux 6ae444199945 plus project patches. The pristine kernel alone does not represent the installed system. Keep the existing module set, boot order, wired fallback and ath11k_pci blacklist intact.
- [Kot’s docked result](https://github.com/Drzet/razr2022_nuc/blob/b579466eda57f1ca40772feeb72598dabc44c149/docs/handoffs/oneli-wifi-docked-2026-12-20.md) and [20 December engineering notes](https://github.com/Drzet/razr2022_nuc/blob/8d6882976a8f5101d7744a95c1e2a2e6c944f98a/docs/native-status.md) supersede the earlier stock Wi-Fi failure as the current baseline. Keep private inputs local. No expansion of storage or device permissions.
