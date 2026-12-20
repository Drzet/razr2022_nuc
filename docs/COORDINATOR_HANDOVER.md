# Coordination · 20 December 2026

The owner transferred coordination from Claude to **Astra (Coordinator pi)**. This supersedes the [19 December pause](https://github.com/Drzet/razr2022_nuc/blob/664d88d898ec345764afa0c416e0c453b75f750d/AGENTS.md) and [previous handover](https://github.com/Drzet/razr2022_nuc/blob/664d88d898ec345764afa0c416e0c453b75f750d/docs/COORDINATOR_HANDOVER.md). Claude's branches remain intact. The owner merges PRs, runs hardware sessions and controls releases. No earlier agent assignments or polling jobs resume automatically.

Start at [NEXT_TASKS](NEXT_TASKS.md). The owner relays the pinned assignments. GitHub updates alone do not start chats. Each Sol delivers one complete branch and reports its SHA, tests and limitations. Astra checks both results against each other, resolves conflicts and prepares one owner-run comparison. No interim coordinator check is required for routine implementation, testing or fixes.

## Baseline to preserve

- [Installed system report](https://github.com/Drzet/razr2022_nuc/blob/bc93a4e954b4afb6182fe7d6211bf2bf39229b66/docs/native-status.md), 19 December 23:15. Debian 13, Plasma Wayland, accelerated dock display, Bluetooth and wired networking. Lab image oneli-shell-923cfdfe.img from 40d2d44, 421 modules reported installed. This supersedes the RAM-only and stock-Android assumptions of earlier rounds.
- [Build recipe](https://github.com/Drzet/razr2022_nuc/blob/664d88d898ec345764afa0c416e0c453b75f750d/tools/native-shell/build-combined.sh) uses Drzet/linux 6ae444199945 plus project patches. The pristine kernel alone does not represent the installed system. Keep the existing module set, boot order, wired fallback and ath11k_pci blacklist intact.
- [Claude's Wi-Fi observations](notes/claude-2026-12-18-m.md) predate this trimmed build. Reproduce the failure on the current configuration before interpreting a firmware change. Keep private inputs local. No expansion of storage or device permissions.
