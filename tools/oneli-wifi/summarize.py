#!/usr/bin/env python3
"""Count allow-listed diagnostic markers in an existing, owner-local text log.

This is passive summarization, not a collector, controller, or crash reproducer.
Marker counts do not establish a phase, timing, or causal relationship.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import kit

LIMIT = 32 * 1024 * 1024
MARKERS = {
    "ath11k": re.compile(r"\bath11k(?:_pci)?\b", re.I),
    "MHI": re.compile(r"\bmhi\b", re.I),
    "QMI": re.compile(r"\bqmi\b", re.I),
    "SBL": re.compile(r"\bSBL\b", re.I),
    "mission mode": re.compile(r"\bmission mode\b", re.I),
    "RDDM": re.compile(r"\bRDDM\b", re.I),
    "firmware assertion": re.compile(r"\b(?:firmware assert(?:ion|ed)?|ExIPC)\b", re.I),
    "timeout": re.compile(r"\b(?:timeout|timed out)\b", re.I),
}


def summarize(data):
    kit.need(isinstance(data, bytes) and len(data) <= LIMIT, "invalid log size")
    counts = dict.fromkeys(MARKERS, 0)
    ids = dict.fromkeys(kit.VERSIONS, 0)
    for line in data.decode("utf-8", "replace").splitlines():
        for key, pattern in MARKERS.items():
            if pattern.search(line):
                counts[key] += 1
        for profile, version in kit.VERSIONS.items():
            if re.search(r"(?<![A-Za-z0-9_.-])" + re.escape(version) +
                         r"(?![A-Za-z0-9_.-])", line):
                ids[profile] += 1
    return {"marker_line_counts": counts, "expected_identity_line_counts": ids,
            "phase_or_cause_proven": False, "raw_data_exported": False,
            "limitations": ["marker mentions may include historical, negative or recovery messages",
                            "no SBL stall, RDDM phase, loaded pair, or root cause inferred"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("local_log", type=Path)
    a = p.parse_args()
    try:
        kit.need(a.local_log.is_file(), "not a regular file")
        with a.local_log.open("rb") as f:
            out = summarize(f.read(LIMIT + 1))
        print(json.dumps(out, indent=2, sort_keys=True))
        return 0
    except (OSError, ValueError):
        print("FAILED: log missing, unreadable, or over limit", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
