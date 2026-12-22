#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# route-check against real WireGuard interfaces in private network namespaces.
# Root on a build host or CI runner. Documentation addresses, throwaway keys.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); N=oneli-rt-$$; fail=0
trap 'ip netns del $N 2>/dev/null || true' EXIT
x() { ip netns exec $N "$@"; }
fresh() {
  ip netns del $N 2>/dev/null || true; ip netns add $N; x ip link set lo up
  x ip link add up0 type dummy; x ip addr add 198.51.100.2/24 dev up0; x ip link set up0 up
  x ip route add default via 198.51.100.1; x ip -6 addr add 2001:db8:1::2/64 dev up0 nodad; x ip -6 route add default via 2001:db8:1::1
  x ip link add wg0 type wireguard
  x wg set wg0 private-key <(wg genkey) fwmark 0xca6c peer "$(wg genkey | wg pubkey)" endpoint 203.0.113.9:51820 allowed-ips 0.0.0.0/0,::/0
  x ip addr add 10.0.0.2/32 dev wg0; x ip link set wg0 up
}
policy() { x ip "$1" route add default dev wg0 table 51820; x ip "$1" rule add not fwmark 0xca6c table 51820; x ip "$1" rule add table main suppress_prefixlength 0; }
expect() { # NAME RC TEXT
  rc=0; out=$(x "$here/route-check" wg0 2>&1) || rc=$?
  if [ $rc = "$2" ] && grep -q "$3" <<< "$out"; then echo "ok   $1"; else echo "FAIL $1 (rc $rc)"; sed 's/^/     /' <<< "$out"; fail=1; fi
  if grep -qE '203\.0\.113|198\.51|2001:db8' <<< "$out"; then echo "FAIL $1: address printed"; fail=1; fi
}
fresh; policy -4; policy -6;                       expect "policy routing" 0 "endpoint leaves on up0"
fresh; policy -4;                                  expect "IPv6 beside the tunnel" 1 "IPv6 leaves on up0"
fresh; x ip route replace default dev wg0;         expect "endpoint loop of 21 December" 1 "loop, no traffic can pass"
x ip route add 203.0.113.9/32 via 198.51.100.1; x ip -6 route del default; expect "endpoint /32 workaround" 0 "endpoint leaves on up0"
exit $fail
