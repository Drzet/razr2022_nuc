# SPDX-License-Identifier: GPL-2.0-only
"""Round 49 host-only consumer of the pinned Boot evidence, not a live reader."""
from dataclasses import dataclass
import hashlib
import json
import re

from round48_model import BASE, OVERLAY, RELEASE, Observer

PRODUCER_REF = "e9a7ffd3b1218411c50aba01c00b3a393a56c25c"
PRODUCER_SHA256 = "2a0ba9558018ec4ca96f73e8780b095c271d95b109a433bba7030c11f2ba0767"
KERNEL = "87a3382fb72119e68536469e615ea9bc8d94f3e0"
DTB = "a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2"
CONTROLLER_PATH = "/soc@0/usb@a600000"
CONTROLLER_COMPAT = b"qcom,sm8450-dwc3\0qcom,snps-dwc3\0"
PERIPHERAL = b"peripheral\0"
# From the frozen comparison source/observer, not a translation of the summary.
ADDRESS = 0x0a600000
DRIVER = "dwc3-qcom"
RUNTIME_UNKNOWN = {
    "acm": None, "driver_binding": None, "firmware_reservations": "unresolved",
    "kernel_release": None, "overlay_selection": None, "pmic_selection": None,
    "ram": None, "udc": None,
}


class EvidenceError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise EvidenceError(reason)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON property: " + key)
        result[key] = value
    return result


def nonstandard_constant(value):
    raise EvidenceError("nonstandard JSON constant: " + value)


def object_keys(value, keys, reason):
    require(type(value) is dict and set(value) == set(keys), reason)


def decode_hex(value, reason):
    require(type(value) is str and re.fullmatch(r"(?:[0-9a-f]{2})+", value)
            is not None, reason)
    return bytes.fromhex(value)


@dataclass(frozen=True)
class StaticExpectation:
    """Static comparison values only. Deliberately no runtime-ready fields."""
    markers: tuple
    controller_path: str
    controller_compatible: bytes
    controller_dr_mode: bytes


def decode_static(raw):
    """Semantic parser for the checked input and negative fixture tests.

    Consumers of producer files MUST use load_pinned(), which verifies
    the exact bytes against the coordinator pin before calling this parser.
    """
    try:
        summary = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                             parse_constant=nonstandard_constant)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise EvidenceError("invalid JSON encoding or syntax") from exc
    object_keys(summary, ("deployable_images", "inputs", "markers", "runtime",
                          "scope", "serialized", "tests", "usb"), "summary fields")
    require(summary["deployable_images"] is False and summary["scope"] ==
            "host-only serialized synthetic pair; not OEM selection or runtime",
            "static scope")
    # These are producer-reported unknowns, not values to be defaulted.
    require(summary["runtime"] == RUNTIME_UNKNOWN, "unexpected runtime claim")
    inputs = summary["inputs"]
    require(type(inputs) is dict and inputs.get("kernel_comparison") == KERNEL
            and inputs.get("dtb_sha256") == DTB, "comparison identity")
    serialized = summary["serialized"]
    require(type(serialized) is dict
            and type(serialized.get("stock_fixed_covered")) is int
            and serialized["stock_fixed_covered"] == 35
            and type(serialized.get("stock_nomap_covered")) is int
            and serialized["stock_nomap_covered"] == 34, "static coverage")
    tests = summary["tests"]
    require(type(tests) is dict and type(tests.get("passed")) is int
            and tests["passed"] == 22 and type(tests.get("cases")) is list
            and len(tests["cases"]) == 22, "producer test count")
    names = set()
    for case in tests["cases"]:
        require(type(case) is dict and type(case.get("name")) is str
                and case["name"] and case["name"] not in names
                and case.get("outcome") in ("pass", "expected-rejection"),
                "producer case evidence")
        if case["outcome"] == "expected-rejection":
            require(type(case.get("reason")) is str and case["reason"],
                    "producer rejection diagnostic")
        names.add(case["name"])
    require(any(case["name"] == "serialized-pair-usb-ownership"
                and case["outcome"] == "pass" for case in tests["cases"]),
            "producer USB case")

    markers = summary["markers"]
    object_keys(markers, (BASE[0], OVERLAY[0]), "marker keys")
    decoded = []
    for key, expected in (BASE, OVERLAY):
        item = markers[key]
        object_keys(item, ("bytes", "bytes_hex"), "marker fields: " + key)
        value = decode_hex(item["bytes_hex"], "marker hex: " + key)
        require(type(item["bytes"]) is int and item["bytes"] == len(value),
                "marker byte length: " + key)
        # Exact byte equality includes the single final NUL.
        require(value == expected, "marker value: " + key)
        decoded.append((key, value))

    usb = summary["usb"]
    require(type(usb) is dict, "USB evidence")
    path = usb.get("controller_path")
    compatible = decode_hex(usb.get("controller_compatible_hex"), "controller hex")
    mode = decode_hex(usb.get("controller_dr_mode_hex"), "controller mode hex")
    require(path == CONTROLLER_PATH, "controller path")
    require(compatible == CONTROLLER_COMPAT, "controller compatible")
    require(mode == PERIPHERAL, "controller mode")
    # No binding, availability, UDC or physical GPIO claim follows from this.
    return StaticExpectation(tuple(decoded), path, compatible, mode)


def load_pinned(raw):
    require(hashlib.sha256(raw).hexdigest() == PRODUCER_SHA256, "producer SHA-256")
    return decode_static(raw)


@dataclass(frozen=True)
class SimulatedIdentity:
    release: str
    properties: tuple
    root_compatible: bytes
    pid1: bool
    ram: bool
    modules: bool
    adapter: bool


@dataclass(frozen=True)
class SimulatedController:
    path: str
    compatible: bytes
    dr_mode: bytes
    translated_address: int
    driver: str
    observer: Observer


def apply_identity(session, now, expected, observation):
    """No observation means no transition. Never synthesize one from a summary."""
    if observation is None:
        return False
    if not session.expect(now, "identity"):
        return False
    if observation.release != RELEASE:
        return session.stop("RELEASE")
    if sorted(observation.properties) != sorted(expected.markers):
        return session.stop("PRODUCER_MARKER_MISMATCH")
    return session.identity(now, observation.release, observation.properties,
                            observation.root_compatible, pid1=observation.pid1,
                            ram=observation.ram, modules=observation.modules,
                            adapter=observation.adapter)


def apply_controller(session, now, expected, observation, first, second):
    if observation is None:
        return False
    if not session.expect(now, "controller"):
        return False
    if (observation.path != expected.controller_path
            or observation.compatible != expected.controller_compatible
            or observation.dr_mode != expected.controller_dr_mode
            or observation.translated_address != ADDRESS
            or observation.driver != DRIVER):
        return session.stop("PRODUCER_CONTROLLER_MISMATCH")
    # The opaque device identity, binding/stability flags and UDC samples
    # are supplied independently by the simulated runtime, not by the DT path.
    return session.controller(now, observation.observer, first, second)
