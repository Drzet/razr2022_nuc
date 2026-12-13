# SPDX-License-Identifier: GPL-2.0-only
"""Round 48 offline interface model. No OS, sysfs, device or reboot operations."""
from dataclasses import dataclass

PREFIX = "ONELI_DIAG_V1"
RELEASE = "7.3.0-rc6-g87a3382fb721"  # comparison fixture, not a future producer
BASE = ("oneli,native-base", b"round47-native-base-v1\0")
OVERLAY = ("oneli,native-overlay", b"round47-pvt-c000-v1\0")
COMPAT = b"motorola,oneli\0qcom,sm8475\0"
DEADLINES = {"identity": 30, "controller": 60, "acm": 60,
             "challenge": 90, "ready": 180}


@dataclass(frozen=True)
class Observer:
    integrated: bool
    bound: bool
    stable: bool
    controller: str


@dataclass(frozen=True)
class Udc:
    name: str
    controller: str
    free: bool = True


@dataclass(frozen=True)
class Gadget:
    bound: str
    state: str
    port: int
    tty_verified: bool
    functions: tuple = ("acm.diag",)
    descriptor: tuple = ("0xef", "0x02", "0x01", "high-speed")


def markers_exact(properties):
    # Sequence, not dict: duplicates must be detected before collapsing keys.
    for key, value in (BASE, OVERLAY):
        if [v for k, v in properties if k == key] != [value]:
            return False
    return True


class Session:
    """Pure mock supervisor. All times are injected integer monotonic seconds.

    The host classifier uses its own observed event timestamps, never compares
    them to PID1's monotonic clock. At the exact deadline the timer wins.
    """
    def __init__(self, start=0, *, backend=True, recovery=True, used=None):
        self.start = self.last = start
        self.backend, self.recovery = backend, recovery
        self.used = set() if used is None else used
        self.stage = "identity"
        self.records = []
        self.requests = []
        self.nonce = None
        self.selected = None
        self.shell_ready = False

    def emit(self, event, *args):
        self.records.append(" ".join((PREFIX, event, *map(str, args))))

    def stop(self, why):
        if self.stage in ("requested", "hold"):
            return False
        self.emit("STOP", why)
        # Model cancellation only: no syscall, worker or unbind operation.
        self.emit("WORKERS_CANCELLED")
        if self.backend and self.recovery:
            self.stage = "requested"
            self.requests.append("bootloader")
            self.emit("BOOTLOADER_RESTART_REQUESTED", "bootloader")
        else:
            self.stage = "hold"
            self.emit("MANUAL_RECOVERY_REQUIRED")
        return False

    def tick(self, now):
        if self.stage in ("requested", "hold"):
            return False
        if type(now) is not int or now < self.last:
            return self.stop("CLOCK")
        self.last = now
        if now - self.start >= DEADLINES[self.stage]:
            return self.stop("TIMEOUT_" + self.stage.upper())
        return True

    def expect(self, now, stage):
        if not self.tick(now):
            return False
        return self.stage == stage or self.stop("OUT_OF_ORDER")

    def identity(self, now, release, properties, compatible, *,
                 pid1=True, ram=True, modules=True, adapter=False,
                 bootargs=""):
        if not self.expect(now, "identity"):
            return False
        if release != RELEASE:
            return self.stop("RELEASE")
        self.emit("RELEASE", release)
        if not pid1 or not ram or not modules or adapter:
            return self.stop("PREREQUISITES")
        # No fallback to bootargs, even if they contain both marker tokens.
        if compatible != COMPAT or not markers_exact(properties):
            return self.stop("NATIVE_MARKERS")
        self.emit("NATIVE_MARKERS", BASE[1].hex(), OVERLAY[1].hex())
        if not self.backend or not self.recovery:
            return self.stop("REBOOT_PROVIDER")
        self.stage = "controller"
        return True

    def controller(self, now, observer, first, second):
        if not self.expect(now, "controller"):
            return False
        if not (observer.integrated and observer.bound and observer.stable
                and observer.controller):
            return self.stop("CONTROLLER")
        if not first or not second:
            return self.stop("UDC_ABSENT")
        if len(first) != 1 or len(second) != 1:
            return self.stop("UDC_AMBIGUOUS")
        if first != second:
            return self.stop("UDC_UNSTABLE")
        udc = first[0]
        if not udc.name or udc.controller != observer.controller:
            return self.stop("UDC_MISMATCH")
        if not udc.free:
            return self.stop("UDC_BUSY")
        self.selected = udc.name
        self.emit("CONTROLLER_BOUND", observer.controller, udc.name)
        self.stage = "acm"
        return True

    def gadget(self, now, evidence):
        if not self.expect(now, "acm"):
            return False
        if (evidence.bound != self.selected or evidence.functions != ("acm.diag",)
                or evidence.descriptor != ("0xef", "0x02", "0x01", "high-speed")
                or type(evidence.port) is not int or evidence.port < 0
                or not evidence.tty_verified):
            return self.stop("ACM_BIND")
        self.emit("ACM_BOUND", evidence.bound, evidence.port)
        if evidence.state != "configured":
            # Parent still uses the original 60 s absolute deadline.
            return False
        self.emit("ACM_CONFIGURED")
        self.emit("SHELL_OFFER")
        self.stage = "challenge"
        return True

    def issue(self, now, nonce):
        if not self.expect(now, "challenge"):
            return False
        if (self.nonce is not None or len(nonce) != 32
                or any(c not in "0123456789abcdef" for c in nonce)
                or nonce in self.used):
            return self.stop("NONCE")
        self.used.add(nonce)
        self.nonce = nonce
        return True

    def reply(self, now, response, second, *, host_match=True):
        if not self.expect(now, "challenge"):
            return False
        # A framed transformed response (not terminal echo) and independent
        # marker read are both required. Mock bytes, not actual shell execution.
        if self.nonce is None or not host_match:
            return self.stop("SHELL_RESPONSE")
        expected = f"{PREFIX} SHELL_RESPONSE {self.nonce[::-1]} {RELEASE} 0\n"
        marker_read = f"{PREFIX} LIVE_MARKERS {BASE[1].hex()} {OVERLAY[1].hex()}\n"
        if response != expected or second != marker_read:
            return self.stop("SHELL_RESPONSE")
        self.shell_ready = True
        self.emit("SHELL_READY")
        self.stage = "ready"
        return True

    def exit(self, now):
        if not self.expect(now, "ready"):
            return False
        self.stop("OWNER_EXIT")
        return True

    def restart_returned(self):
        if self.stage == "requested":
            self.stage = "hold"
            self.emit("RESTART_RETURNED")
            self.emit("MANUAL_RECOVERY_REQUIRED")


@dataclass(frozen=True)
class HostEvent:
    kind: str
    time: int
    port: str
    identity: str
    generation: str
    product: str = ""
    slot: str = ""
    mode: str = ""
    ok: bool = False


def fastboot_result(request_seen_at, events, *, port, identity, generation,
                    manual=False):
    """Classify only a fresh, matched detach/attach/protocol sequence.

    This consumes host evidence supplied by fixtures; it never runs Fastboot.
    An observed manual return is explicitly not an autonomous return.
    """
    if request_seen_at is None:
        return "NO_OBSERVED_REQUEST"
    if not events:
        return "REQUESTED_NOT_CONFIRMED"
    if len(events) != 3:
        return "INCONCLUSIVE"
    detach, attach, response = events
    if tuple(x.kind for x in events) != ("detach", "attach", "protocol"):
        return "INCONCLUSIVE"
    if not request_seen_at < detach.time < attach.time < response.time:
        return "INCONCLUSIVE"
    if any((e.port, e.identity) != (port, identity) for e in events):
        return "INCONCLUSIVE"
    if (detach.generation != generation or not attach.generation
            or attach.generation == generation
            or response.generation != attach.generation):
        return "INCONCLUSIVE"
    if not response.ok or (response.product, response.slot, response.mode) != (
            "oneli", "A", "bootloader"):
        return "INCONCLUSIVE"
    return "MANUAL_FASTBOOT" if manual else "FASTBOOT_RETURN_CONFIRMED"
