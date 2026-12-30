# SPDX-License-Identifier: GPL-2.0-only
"""Read complete physical rows independently. Preserve the original file."""
import csv
import math
import os
import time


def complete_rows(path, fields):
    with open(path, "rb") as stream:
        for raw in stream:
            if not raw.endswith(b"\n") or b"\x00" in raw:
                continue
            try:
                values = next(csv.reader([raw.decode("utf-8")], strict=True))
                if len(values) != len(fields):
                    continue
                row = dict(zip(fields, values))
                time.strptime(row["time"], "%Y-%m-%dT%H:%M:%S")
                if int(row["uptime_s"]) < 0:
                    continue
                for k in fields[2:]:
                    if k in ("charger", "error") or not row[k]:
                        continue
                    if not math.isfinite(float(row[k])):
                        raise ValueError
                yield row
            except (UnicodeError, ValueError, csv.Error, StopIteration, OverflowError):
                continue


def separate_tail(path):
    if path.exists() and path.stat().st_size:
        with open(path, "a+b") as stream:
            stream.seek(-1, os.SEEK_END)
            if stream.read(1) != b"\n":
                stream.write(b"\n")
