# #151 — next-kernel networking configuration candidate

**Offline only.** No change to any existing hashed recipe, no build/release,
no phone session. The installed full margay5 config is a required input,
not the historical producer configs/kernel.config. The owner reported actual
nftables works except ct mark, and confirmed the other missing wishes.
The recorded image is 4570946c, recipe 46eccaf7ed0e (see STATUS and #151).
The final /proc/config.gz and retained packed image are on the owner's
machine; neither is present in this checkout, repo search, issue data or
Library title search. No config reconstruction from incomplete fragments.

## Selection

network.config has 60 enabled floors and one explicit off (legacy SMB).
All 61 symbols located in Kconfig at Drzet/linux
6ae444199945eae07c5e3dccec9b9e6ed33e8dd1, the recipe's kernel base.
Floor=m preserves an existing y instead of turning it into a module.
The exact final config delta will be emitted from the real baseline by
check-config.py; the fragment is not a claim that all these options are new.

| Request | Option/dependency |
|---|---|
| NordVPN | NF_CONNTRACK_MARK=y, requires NETFILTER_ADVANCED=y and NF_CONNTRACK (already working). It is a boolean compiled into conntrack, not a separate module. Preserve NFT_CT, NF_TABLES, inet family and NAT; no change in firewall policy. |
| IPsec / IKEv2 | XFRM_USER, INET_ESP, INET6_ESP=m; XFRM_ALGO/ESP select crypto (AES, authenc, CBC, GCM, HMAC, SHA256, seqiv/echainiv), XFRM infrastructure. Add XFRM_INTERFACE and NFT_XFRM / xt policy matching for route-based tunnels/firewall. No deprecated PF_KEY requirement, AH or hardware offload. IKE daemon remains userspace. |
| USB tethering | RNDIS_HOST selects CDCETHER; IPHETH needs host USB_NET_DRIVERS, pairing userspace (usbmuxd); CDC_MBIM selects USB_WDM and CDC_NCM; ensure USB_USBNET. No change to gadget or role drivers. MBIM support, not promise of every vendor modem protocol. |
| SMB | CIFS=m selects NLS, crypto, KEYS, DNS_RESOLVER, ASN1/OID, NETFS_SUPPORT. Select SMB2.1+ only: newly visible CIFS_ALLOW_INSECURE_LEGACY defaults y; explicitly n. No SMB server, SMB1, insecure SMB2.0 or new key/debug dumping. cifs-utils needed in userspace. |
| Queueing | NET_SCHED=y selects NET_SCH_FIFO; FQ_CODEL and CAKE=m. sch_api.c qdisc_set_default uses request_module for the requested qdisc. Existing Debian sysctl default_qdisc=fq_codel can then load sch_fq_codel; no forced default or shaping configuration. Confirm actual link qdisc with tc; a sysctl read alone doesn't demonstrate shaping. |
| Diagnostics | UNIX_DIAG, PACKET_DIAG, NETLINK_DIAG=m, UNIX/PACKET already needed; no new monitoring service. |
| nft/xt | NFT_COMPAT needs NETFILTER_XTABLES (which builds x_tables and xt_tcpudp). Existing conntrack/NAT, mixed inet and FIB support preserved; NFT_NAT selects NF_NAT, NFT_MASQ/xt_MASQUERADE select NF_NAT_MASQUERADE. |
| Docker bridge | requested comment, xt_MASQUERADE, xt_NAT; additionally XT_MARK, XT_CONNMARK, XT_TARGET_CT (zone/NOTRACK compatibility), NF_CT_NETLINK (conntrack list/delete), NFT_REDIR and XT_TARGET_REDIRECT; keep conntrack and addrtype, bridge/br_netfilter, veth and overlay. |
| ufw | requested xt_limit, nft_limit, nft_log; also NF_LOG_SYSLOG and XT_TARGET_LOG (actual kernel log backend), XT_MATCH_HL and IP6_NF_MATCH_RT (shipped IPv6 before.rules), XT_MATCH_RECENT (ufw limit), XT_MATCH_MULTIPORT, v4/v6 REJECT and IP_NF_IPTABLES/IP6_NF_IPTABLES compatibility prerequisites. Native nft reject family modules and FIB checked. |

Moby's [check-config.sh](https://github.com/moby/moby/blob/master/contrib/check-config.sh)
(blob ff153b6e6373528b80a137acb3c46df792310a11) expects namespace,
cgroup, keys, POSIX message queues, veth, bridge and netfilter.
It also checks old iptables filter/mangle/raw/NAT table modules and
IPVS/Swarm even in its generic requirements. In this exact kernel the
legacy table modules require NETFILTER_XTABLES_LEGACY and IP*_NF_IPTABLES_LEGACY;
iptables-nft does not use them. Do not enable legacy or IPVS simply to
make the generic check green. Existing legacy settings are preserved.
This is for ordinary Docker rootful bridge/published ports via Debian's
iptables-nft, not Swarm/overlay networking, IPVS, rootless or all optional
Docker storage/security/network drivers. Check cgroup v2 required CPU,
memory, I/O, cpuset and pids controllers/CGROUP_BPF; v1-only
CGROUP_CPUACCT/DEVICE/FREEZER and USER_NS for rootless are not mandatory
new additions. Do not switch iptables alternatives or enable Docker/ufw
automatically. Docker and ufw policy interaction (published ports may
bypass ufw's ordinary INPUT rules) is a userspace firewall policy issue.

Ufw source evidence (author's GitHub repo):
[before.rules](https://github.com/jdstrand/ufw/blob/main/conf/before.rules)
23b384eb0676383c95f44d8ffc64daa679767959;
[before6.rules](https://github.com/jdstrand/ufw/blob/main/conf/before6.rules)
abebbe74dced61d3bfcf38c7815011b7d483c5f5;
[backend_iptables.py](https://github.com/jdstrand/ufw/blob/main/src/backend_iptables.py)
0fa85a6743e0321987863ab2651c83b4dd8b6a64; [ufw-init-functions](https://github.com/jdstrand/ufw/blob/main/src/ufw-init-functions)
bb5f9ef0486571728cd9544c56b9ef1d12ac6696.
Default rules need conntrack, addrtype, limit, IPv6 rt and hoplimit;
generated rules add recent, LOG, REJECT. This is source evidence, not
the exact installed Debian userland package or a successful rule load.

## Gate, before next planned build (owner-local artifacts, not a test session)

Use the preserved actual /proc/config.gz if already saved. Alternatively
extract embedded IKCONFIG from the retained margay5 *packed image*
verified against cat5's full margay5.sha256 and image 4570946c.
The existing margay5/common.sh identifies build output and modules.
Do not use the prior producer config as a replacement. On cat5 the actual
retained .config is under the margay5 kernel build out/; compare its
decompressed SHA256 with the embedded configuration before relying on it.

Run on a complete matching patched source tree, on the coordinator's
next build host, not requiring the phone:
`python3 check-config.py prepare MARGAY5_CONFIG DECOMPRESSED_SHA256 /path/to/patched-kernel /path/to/new-config-check`

The path is fresh and outside the source tree. The helper accepts plain
or gzipped config, requires complete 7.3.0-rc6 ARM64 margay5 configuration
and explicit decompressed SHA256, checks existing prerequisites and the
known absence of mark support, copies it, uses scripts/config to set
minimums, runs only real olddefconfig, checks all options and selected
dependencies, and writes delta.json listing every config change and
new/promoted built-in or module. It refuses dropped options and
unapproved changes to existing enabled/scalar settings. If a prerequisite
is unexpectedly missing, stop and bring the exact delta to coordinator;
do not silently enable unrelated cgroups or hardware options. This
gate is not yet a passed olddefconfig run: actual source tree/config
are unavailable in this workspace.

For next accepted recipe, start from the verified generated config,
change only its explicitly approved new localversion and other separately
reviewed config changes; rerun olddefconfig before compiling.
Use the compare check on the final #151-only config before adding other
selected options; repeat the wish/dependency floor check on combined
config (unexpected changes from other work need separate review).
`python3 check-config.py compare MARGAY5_CONFIG DECOMPRESSED_SHA256 FINAL_CONFIG --localversion=-APPROVED_RELEASE`
Do not blindly append to current hashed margay5 script: current
build-lynx.sh regenerates producer+union settings, and margay5/build
expects exactly the old module set. New recipe must consume the verified
config, update allowlisted module additions from actual delta, and
continue release-bound image/modules checks. Full rebuild of Image
and all modules because the conntrack structure changes.

## Image budget

96 MiB = 100663296 bytes, confirmed by build-lynx.sh's hard guard
and HARDWARE.md. Built-in/new boolean settings: NF_CONNTRACK_MARK,
NETFILTER_ADVANCED, NET_SCHED, NF_TABLES_INET (already on according
to #151), plus selected infrastructure (XFRM, GRO_CELLS/SKB_EXTENSIONS
as required by its Kconfig; actual exact built-ins in delta.json).
Most requested code is modular. Most of the full module tar is
separately installed; bootmods only carries boot-critical dependencies
and metadata, not all CIFS/ESP/firewall/qdisc modules. [INFERRED]
the image growth should be much smaller than total module archive
growth; not possible to report an exact byte delta from Kconfig.
The actual size of 4570946c and candidate are not available here.
Measure at the already-planned combined build, not a standalone build:
`python3 check-config.py sizes OLD_PACKED_IMG NEW_PACKED_IMG --raw OLD_RAW_IMAGE NEW_RAW_IMAGE --modules OLD_MODULE_TAR NEW_MODULE_TAR`
This records finished packed, optional raw and module archive changes
and refuses a packed image over 100663296; a combined build's delta
includes other changes, do not attribute all to #151. Verify full
image hash against the owner-local manifest before size check; tool
also checks known margay5 SHA prefix.

## Verification and normal use after an authorized release

Source extraction checked 61/61 fragment names against pinned Kconfig;
Python syntax check and unit-level config validation (dropped mark/log/rt,
legacy SMB inadvertently enabled, lost bridge, wrong release rejected)
passed. No hardware simulation, no real olddefconfig, full build or
runtime checks in this workspace. No separate kernel release.

Remaining #151 acceptance: actual final olddefconfig + size/module
checks; ordinary use confirms ct mark loads and NordVPN firewall on,
connect/disconnect, Meshnet permissions and kill switch; IPsec/IKEv2,
USB tethering, MBIM, SMB, default/per-interface qdisc, ss diagnostics;
Docker bridged published port and ordinary ufw rules/logging.
Do not enable ufw remotely or deliberately interrupt VPN traffic
outside owner-approved normal use. Normal use only, no new session.
