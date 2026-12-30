#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Installed-kernel stop. Never force an address or write an enable."""
import ctypes
import fcntl
import os
from pathlib import Path
import runpy
import time
from types import SimpleNamespace


def inhibit(bus, write):
    if bus.byte(11) & 0x78 != 0x68:
        raise ValueError("U502 identity")
    errors = []
    was_off = True
    for reg, mask in ((1, 0x70), (2, 0x3f)):
        try:
            old = bus.byte(reg)
            print(f"REG{reg:02x} before {old:02x}", flush=True)
            # Exercise both writes even on the unloaded rehearsal.
            was_off &= not bool(old & mask)
            off = old & ~mask
            write(reg, off)
            if bus.byte(reg) != off:
                raise ValueError(f"REG{reg:02x} readback")
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    status = bus.byte(8)
    if errors or status & 0x18:
        raise ValueError(f"stop unconfirmed {errors} REG08 {status:02x}")
    return was_off


def main():
    if os.uname().release != "7.3.0-rc6-margay4":
        raise SystemExit("wrong kernel")
    p = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("oneli-packs"))))
    marker = Path("/run/flip58-start")
    while True:
        try:
            node = p.find_bus(Path("/"))
            if not node:
                raise ValueError("waiting for flip bus")
            try:
                with marker.open("x") as out:
                    out.write("review")
                first = True
            except OSError:
                first = False
            bus = p.Smbus(node, p.CHARGER)
            try:
                def write(reg, val):
                    data = p.SmbusData(byte=val)
                    call = p.SmbusCall(0, reg, p.BYTE_DATA, ctypes.pointer(data))
                    fcntl.ioctl(bus.fd, p.I2C_SMBUS, call)
                clean = inhibit(bus, write)
            finally:
                bus.close()
            # Never turn a retry or a later manual invocation into a clean first read.
            if first and clean:
                marker.write_text("clear")
            print("U502 inhibited", flush=True)
            return
        except (OSError, ValueError) as exc:
            print("STOP UNCONFIRMED", exc, flush=True)
            time.sleep(1)


if __name__ == "__main__":
    main()
