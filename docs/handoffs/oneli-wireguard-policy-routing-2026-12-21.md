# Oneli: WireGuard full-tunnel policy routing

**21 December 2026 · owner-operated Debian 13 · runtime finding, not a tested kernel fix**

## What failed

WireGuard is present and fresh handshakes succeeded, but the client could not ping either the tunnel gateway or home router. A known-working peer profile, used with its original address and key while its other client was off, showed the same symptom on Oneli. `ip -4 rule` returned `RTNETLINK answers: Operation not supported`. An IPv4 route lookup for the VPN endpoint **using WireGuard's live fwmark** selected the WireGuard interface, not the Wi-Fi uplink. The packet trace also showed endpoint-directed UDP leaving on the WireGuard interface. This is an endpoint routing loop, not evidence of a bad key or an absent WireGuard module.

A more specific endpoint /32 route via the Wi-Fi gateway restored connectivity without a kernel change. Save that route on the relevant NetworkManager **Wi-Fi** profile, not the WireGuard profile. It is specific to the endpoint and that network's gateway. On a captive-portal network, leave VPN autoconnect off, sign in to the portal, then start WireGuard manually. The workaround is not a kill switch. Reboot persistence, IPv6 and resolver behavior were not independently verified.

## Candidate kernel configuration

IPv4 policy routing was unavailable on the running image. The published [desktop config fragment](https://github.com/Drzet/razr2022_nuc/blob/main/tools/native-shell/configs/oneli-desktop.config) requests `CONFIG_WIREGUARD=m` but does not request the policy-routing symbols; neither the published trim fragment nor the historical [base arm64 defconfig](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/arch/arm64/configs/defconfig) sets them. Check the running configuration rather than treating fragments as proof of the booted binary.

For the next planned build, make these explicit in the desktop configuration and verify the final generated `.config` after merging fragments and running `olddefconfig`:

```text
CONFIG_IP_ADVANCED_ROUTER=y
CONFIG_IP_MULTIPLE_TABLES=y
CONFIG_IPV6_MULTIPLE_TABLES=y
```

[`IP_MULTIPLE_TABLES`](https://github.com/torvalds/linux/blob/master/net/ipv4/Kconfig) depends on `IP_ADVANCED_ROUTER`; both IPv4 and [IPv6 multiple tables](https://github.com/torvalds/linux/blob/master/net/ipv6/Kconfig) select `FIB_RULES`. IPv6 is included for dual-stack support, not because its policy-rule failure was observed. IP forwarding on the handset is not required.

## Acceptance on the next image

1. Record `uname -r` and inspect `/proc/config.gz` if available (otherwise use the saved build config matched to that kernel). Confirm `ip -4 rule` and `ip -6 rule` work.
2. With the local endpoint exception removed for the test, establish a fresh full tunnel after any captive-portal login. Confirm the marked endpoint lookup uses the physical uplink and an ordinary public IPv4 lookup uses the tunnel.
3. Confirm reachability to the VPN gateway and an actual home LAN service. Check that IPv6 uses the tunnel or is unavailable, rather than bypassing it, and that system DNS goes through the tunnel. No claim of a kill switch follows from these checks.
4. Restore the local endpoint route if the new image fails the test. Do not change the VPN keys to compensate for routing failures.

Related: [docked Wi-Fi handoff](oneli-wifi-docked-2026-12-20.md).

— Kot 🐾
