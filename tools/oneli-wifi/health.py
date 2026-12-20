"""Single-session normal Wi-Fi functional checks.

No firmware changes here, retries, special radio frames or third-party probes.
Use the nominated local interface and an explicitly selected saved connection.
"""
import ipaddress
import json
import re
import shutil
import subprocess
import uuid

import kit


class CheckStopped(Exception):
    pass


class LocalHealth:
    TABLE = 42711
    PRIORITY = 32211
    def __init__(self, backend, connection=None, peer=None, coexist=False):
        self.backend = backend
        self.wifi = backend.wifi
        self.connection = str(uuid.UUID(connection)) if connection is not None else None
        self.peer = None
        if peer is not None:
            address = ipaddress.IPv4Address(peer)
            kit.need(any(address in ipaddress.IPv4Network(block) for block in
                         ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")),
                     "peer must be an explicitly authorised private IPv4 address")
            self.peer = str(address)
        kit.need(self.connection or (self.peer is None and not coexist),
                 "optional checks require a saved connection UUID")
        kit.need(not coexist or self.peer is not None, "coexistence requires local peer")
        self.coexist = coexist
        self.clone_name = None
        self.clone_uuid = None
        self.managed_attempted = False
        self.link_attempted = False
        self.route_baseline = None
        self.driver = None
        self.clock = None
        self.deadline = None

    def command(self, args, timeout=8):
        if self.deadline is not None:
            remaining = self.deadline - self.clock()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(args[0], timeout)
            timeout = min(timeout, remaining)
        return self.backend.command(args, timeout=timeout)

    def nm_value(self, field, identifier):
        return self.command(["nmcli", "-g", field, "connection", "show",
                             "uuid", identifier]).decode("utf-8", "strict").strip()

    def preflight(self):
        programs = ["ip", "iw"]
        if self.connection:
            programs += ["nmcli"]
        if self.peer:
            programs += ["ping"]
        if self.coexist:
            programs += ["bluetoothctl"]
        kit.need(all(shutil.which(p) for p in programs), "health-check commands unavailable")
        if self.connection:
            raw = self.command(["nmcli", "--terse", "--fields", "DEVICE,TYPE,STATE",
                                "device", "status"]).decode().splitlines()
            kit.need(not any(":wifi:" in line and not line.startswith(self.wifi + ":") for line in raw),
                     "another Wi-Fi interface is present")
            kit.need(self.nm_value("connection.type", self.connection) == "802-11-wireless",
                     "saved connection is not Wi-Fi")
            kit.need(self.nm_value("802-11-wireless.mode", self.connection) in ("", "infrastructure"),
                     "only managed station connections supported")
            kit.need(self.nm_value("connection.interface-name", self.connection) in ("", "--", self.wifi),
                     "saved connection belongs to another interface")
            kit.need(self.nm_value("connection.controller", self.connection) in ("", "--"),
                     "controller connections unsupported")
        self.route_baseline = self.wired_routes()
        if self.peer:
            self.verify_own_route_slot_empty()

    def wired_routes(self):
        # Preserve all existing main-table routes, including wired/default routes. Ignore
        # volatile route expiration lifetimes, never export routes or addresses.
        routes = []
        for family in ("-4", "-6"):
            raw = self.command(["ip", "-j", family, "route", "show", "table", "main"])
            data = json.loads(raw)
            kit.need(isinstance(data, list), "route state unavailable")
            for route in data:
                routes.append((family, json.dumps({k:v for k,v in route.items()
                    if k not in ("expires", "used", "age")}, sort_keys=True)))
        return sorted(routes)

    def verify_own_route_slot_empty(self):
        routes = json.loads(self.command(["ip", "-j", "-4", "route", "show", "table", "all"]))
        rules = json.loads(self.command(["ip", "-j", "-4", "rule", "show"]))
        kit.need(isinstance(routes, list) and isinstance(rules, list), "route inventory unavailable")
        kit.need(not any(str(r.get("table")) == str(self.TABLE) for r in routes) and
                 not any(str(r.get("table")) == str(self.TABLE) or
                         r.get("priority") == self.PRIORITY for r in rules),
                 "dedicated routing table or rule already in use")

    def route_guard(self):
        kit.need(self.wired_routes() == self.route_baseline, "wired or default routes changed")

    def clone(self):
        # Unique runtime-only profile; source credentials are never read or
        # re-serialized. Make it non-autoconnecting before managing the NIC.
        name = self.backend.work.name + "-health"
        names = self.command(["nmcli", "-g", "NAME", "connection", "show"]).decode().splitlines()
        kit.need(name not in names, "temporary profile name exists")
        self.clone_name = name
        self.command(["nmcli", "--wait", "8", "connection", "clone", "--temporary",
                      "uuid", self.connection, self.clone_name], 10)
        raw = self.command(["nmcli", "-g", "connection.uuid", "connection", "show",
                            "id", self.clone_name]).decode().strip()
        self.clone_uuid = str(uuid.UUID(raw))
        kit.need(self.clone_uuid != self.connection, "temporary profile not distinct")
        self.command(["nmcli", "--wait", "8", "connection", "modify", "--temporary",
                      "uuid", self.clone_uuid, "connection.autoconnect", "no",
                      "connection.interface-name", self.wifi, "connection.secondaries", "",
                      "ipv4.method", "auto" if self.peer else "disabled",
                      "ipv4.never-default", "yes", "ipv4.ignore-auto-dns", "yes",
                      "ipv4.ignore-auto-routes", "yes", "ipv4.route-metric", "32760",
                      "ipv4.route-table", str(self.TABLE), "ipv4.addresses", "", "ipv4.gateway", "",
                      "ipv4.routes", "", "ipv4.routing-rules",
                      (f"priority {self.PRIORITY} oif {self.wifi} table {self.TABLE}" if self.peer else ""), "ipv4.dns", "",
                      "ipv4.dns-search", "", "ipv6.method", "disabled",
                      "ipv6.never-default", "yes", "ipv6.dns", "", "ipv6.routes", "",
                      "ipv6.routing-rules", ""], 10)

    def active_uuid(self):
        return self.command(["nmcli", "-g", "GENERAL.CON-UUID", "device", "show",
                             self.wifi]).decode().strip()

    def association(self):
        self.clone()
        self.command(["nmcli", "device", "set", self.wifi, "autoconnect", "no"])
        self.managed_attempted = True
        self.command(["nmcli", "device", "set", self.wifi, "managed", "yes"])
        kit.need(self.active_uuid() in ("", "--"), "unexpected active connection")
        self.command(["nmcli", "--wait", "30", "connection", "up", "uuid", self.clone_uuid,
                      "ifname", self.wifi], 32)
        kit.need(self.active_uuid() == self.clone_uuid, "selected connection not active")
        link = self.command(["iw", "dev", self.wifi, "link"], 4)
        kit.need(link.startswith(b"Connected to "), "Wi-Fi association unverified")
        self.route_guard()

    def peer_check(self):
        # Ensure the explicitly nominated owner-local peer is directly
        # reachable via the Wi-Fi interface, not the wired default route.
        assigned = json.loads(self.command(["ip", "-j", "-4", "address", "show", "dev",
                                            self.wifi], 5))
        target = ipaddress.IPv4Address(self.peer)
        on_link = False
        for device in assigned:
            for info in device.get("addr_info", []):
                if info.get("family") != "inet":
                    continue
                interface = ipaddress.IPv4Interface(str(info["local"]) + "/" + str(info["prefixlen"]))
                if target in interface.network and target not in (interface.ip, interface.network.network_address,
                                                                   interface.network.broadcast_address):
                    on_link = True
        kit.need(on_link, "peer must be a distinct host on the assigned Wi-Fi subnet")
        routes = json.loads(self.command(["ip", "-j", "-4", "route", "get",
                                          self.peer, "oif", self.wifi], 5))
        kit.need(isinstance(routes, list) and len(routes) == 1 and
                 routes[0].get("dev") == self.wifi and not routes[0].get("gateway"),
                 "peer is not directly reachable via Wi-Fi")
        self.command(["ping", "-n", "-I", self.wifi, "-c", "2", "-W", "2", "-w", "6",
                      self.peer], 8)
        self.route_guard()

    def bluetooth_connected(self):
        data = self.command(["bluetoothctl", "--timeout", "3", "devices", "Connected"], 4)
        return any(re.match(rb"^Device (?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}(?: |$)", line)
                   for line in data.splitlines())

    def run(self, driver, profile, since, report, *, monotonic, sleep, origin, guard):
        self.driver = driver
        self.clock = monotonic
        self.deadline = monotonic() + 180
        phases = report["phase_evidence"]
        times = report["observation_times"]
        events = {}
        report["health_checks"] = events
        report["ordinary_evidence"] = {}
        phase = "interface up"

        def record(name, status, reason=None):
            phases[name] = status
            event = {"status": status, "elapsed": monotonic() - origin}
            if reason:
                event["reason"] = reason
            events[name] = event

        def check(managed=False, up=True):
            if monotonic() >= self.deadline:
                raise subprocess.TimeoutExpired("health check", 180)
            if guard is not None:
                guard()
            sample = driver.snapshot()
            state = sample["networkmanager"]["wifi"]
            if (not driver.interface_bound() or
                sample["wired"]["admin"] != "up" or sample["wired"]["carrier"] is not True or
                sample["networkmanager"]["wired"] not in ("connected", "connected (externally)") or
                sample["wifi"]["admin"] != ("up" if up else "down") or
                (not managed and state != "unmanaged") or (managed and state != "connected")):
                raise CheckStopped("local state changed")
            self.route_guard()
            diagnostics = driver.markers(since)
            report["diagnostics"] = diagnostics
            if not diagnostics.get("available"):
                raise CheckStopped("diagnostic observation unavailable")
            counts = diagnostics.get("marker_line_counts", {})
            other = "B" if profile == "A" else "A"
            if (counts.get("RDDM", 0) or counts.get("firmware assertion", 0) or
                    diagnostics.get("expected_identity_line_counts", {}).get(other, 0)):
                raise CheckStopped("driver diagnostic failure")

        try:
            # Identity must come from the nominated PCI function and current
            # journal interval, not an unscoped previous version marker.
            trace = driver.trace_evidence(since, origin, monotonic())
            if trace.get("identity") != kit.VERSIONS[profile] or trace.get("identity_ambiguous"):
                raise CheckStopped("firmware identity unverified")
            check(up=False)
            self.link_attempted = True
            report["owner_activity_initiated_by_tool"] = True
            times["up_start"] = monotonic() - origin
            self.command(["ip", "link", "set", "dev", self.wifi, "up"], 10)
            start = monotonic()
            for _ in range(11):
                check()
                if monotonic() - start >= 10:
                    break
                sleep(1)
            kit.need(monotonic() - start >= 10, "stability interval incomplete")
            times["up_end"] = monotonic() - origin
            record(phase, "pass")
            phase = "scan"
            check()
            # Ordinary scan, once. Results are private; only count is retained.
            scan = self.command(["iw", "dev", self.wifi, "scan"], 20)
            count = sum(bool(re.match(rb"^BSS (?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}(?:[ (]|$)", line))
                             for line in scan.splitlines())
            check()
            report["ordinary_evidence"]["fresh_scan_completed"] = True
            report["ordinary_evidence"]["scan_count"] = count
            record(phase, "pass")
            phase = "association"
            if self.connection:
                check()
                self.association()
                check(managed=True)
                record(phase, "pass")
                report["ordinary_evidence"]["association_observed"] = True
            else:
                record(phase, "skipped")
            phase = "traffic"
            if self.peer:
                check(managed=True)
                self.peer_check()
                check(managed=True)
                record(phase, "pass")
                report["ordinary_evidence"]["local_peer_reachable_via_wifi"] = True
            else:
                record(phase, "skipped")
            phase = "coexistence"
            if self.coexist:
                check(managed=True)
                if not self.bluetooth_connected():
                    record(phase, "unknown")
                    report["status"] = "Bluetooth connection unavailable"
                    return
                self.peer_check()
                check(managed=True)
                if not self.bluetooth_connected():
                    raise CheckStopped("Bluetooth connection not maintained")
                report["ordinary_evidence"]["wifi_peer_reachable_with_bluetooth_connected"] = True
                record(phase, "pass")
            else:
                record(phase, "skipped")
            report["status"] = "normal health checks complete"
        except subprocess.TimeoutExpired:
            record(phase, "failure", "timeout")
            report["status"] = "normal health check timed out"
        except CheckStopped:
            record(phase, "unknown")
            report["status"] = "normal health check stopped; state or diagnostics unverified"
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError):
            record(phase, "failure")
            report["status"] = "normal health check failed"
        finally:
            self.deadline = None  # cleanup has its own bounded commands
            times["owner_end"] = monotonic() - origin

    def cleanup(self):
        """Remove only the temporary connection and local admin-up state."""
        ok = True
        if self.clone_name is not None:
            try:
                # Check exact runtime profile existence (also handles a failed
                # clone response), not the unrelated saved connection.
                names = self.command(["nmcli", "-g", "NAME", "connection", "show"]).decode().splitlines()
                if self.clone_name in names:
                    raw = self.command(["nmcli", "-g", "connection.uuid", "connection",
                                        "show", "id", self.clone_name]).decode().strip()
                    identity = str(uuid.UUID(raw))
                    kit.need(identity != self.connection and self.clone_uuid in (None, identity),
                             "temporary profile changed")
                    self.command(["nmcli", "--wait", "10", "connection", "delete", "uuid", identity], 12)
                kit.need(self.clone_name not in self.command(["nmcli", "-g", "NAME", "connection",
                             "show"]).decode().splitlines(), "temporary profile retained")
            except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                ok = False
        if self.managed_attempted:
            try:
                if self.backend.path("/sys/class/net").joinpath(self.wifi).exists():
                    kit.need(self.driver is not None and self.driver.interface_bound(), "wireless binding changed")
                    self.command(["nmcli", "device", "set", self.wifi, "managed", "no"])
            except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                ok = False
        if self.link_attempted:
            try:
                if self.backend.path("/sys/class/net").joinpath(self.wifi).exists():
                    kit.need(self.driver is not None and self.driver.interface_bound(), "wireless binding changed")
                    self.command(["ip", "link", "set", "dev", self.wifi, "down"], 10)
            except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
                ok = False
        try:
            self.route_guard()
            if self.peer:
                self.verify_own_route_slot_empty()
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
            ok = False
        return ok
