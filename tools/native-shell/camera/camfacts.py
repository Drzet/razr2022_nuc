#!/usr/bin/env -S python3 -I
# SPDX-License-Identifier: GPL-2.0-only
"""Print the wiring facts of a Qualcomm CamX sensor module file.

  camfacts.py com.qti.sensormodule.mot_oneli_*.bin
  camfacts.py --regs FILE.bin       also list every register table (LOCAL USE)

Without --regs the output holds no register data and may be posted in the
repo: sensor name, I2C address, chip id, MCLK, power order, lens and EEPROM
names, lane count, D-PHY or C-PHY, lane map, and the size/rate of each mode.

File layout: section table at 0xac {node_off, node_size, 1, data_off,
data_size}. Node entries are 56 bytes (parser 3.4, documented by
royka1/diting-ubuntu tools/camera/chromatix_regs.py, GPL-2.0) or 60 bytes
(Motorola's 2022 files, which carry an explicit node id as the last word).
Checked against the stock files of bronco, zeekr and dubai; field positions
not covered by that comparison are printed raw.
"""
import struct
import sys

POWER = {0: "MCLK", 1: "VANA", 2: "VDIG", 3: "VIO", 4: "VAF", 5: "VAF_PWDM",
         6: "CUSTOM_REG1", 7: "CUSTOM_REG2", 8: "RESET", 9: "STANDBY",
         10: "CUSTOM_GPIO1", 11: "CUSTOM_GPIO2"}
WIDTH = {1: 8, 2: 16, 3: 24, 4: 32}


class Module:
    def __init__(self, path):
        with open(path, "rb") as f:
            self.d = f.read()
        if len(self.d) < 0xc0:
            raise ValueError("file too short")
        tbl, size, _, self.base, dsize = struct.unpack_from("<5I", self.d, 0xac)
        if self.base + dsize > len(self.d) or tbl + size > len(self.d):
            raise ValueError("section table does not fit the file")
        self.entry = next((n for n in (60, 56) if size % n == 0 and self._ids_ok(tbl, size, n)), None)
        if not self.entry:
            raise ValueError(f"unknown node entry size (table {size} bytes)")
        self.nodes = {}
        for i in range(size // self.entry):
            o = tbl + self.entry * i
            nid, = struct.unpack_from("<I", self.d, o)
            name = self.d[o + 4:o + 36].split(b"\0")[0].decode("ascii", "replace")
            off, length = struct.unpack_from("<2I", self.d, o + 48)
            self.nodes[nid] = (name, off, length)

    def _ids_ok(self, tbl, size, n):
        """Every entry must start with a printable node name."""
        for i in range(min(size // n, 64)):
            name = self.d[tbl + n * i + 4:tbl + n * i + 36].split(b"\0")[0]
            if not name or not all(32 <= c < 127 for c in name):
                return False
        return True

    def raw(self, nid):
        _, off, length = self.nodes[nid]
        return self.d[self.base + off:self.base + off + length]

    def words(self, nid):
        r = self.raw(nid)
        return struct.unpack(f"<{len(r) // 4}I", r[:len(r) // 4 * 4])

    def named(self, name):
        return [n for n, v in self.nodes.items() if v[0] == name]

    def first(self, name):
        for n in self.named(name):
            if self.nodes[n][2]:
                return n
        return None

    def text(self, nid):
        return self.raw(nid).split(b"\0")[0].decode("ascii", "replace")

    def regs(self, nid):
        out = []
        r = self.raw(nid)
        for e in range(len(r) // 40):
            w = struct.unpack_from("<10I", r, 40 * e)
            n_data, data, at, dt, op, n_delay, delay = w[3:10]
            vals = self.words(data)[:n_data] if n_data else ()
            out.append((w[2], vals, at, dt, op, self.words(delay)[0] if n_delay else 0))
        return out


def power(m, nid):
    w = m.words(nid)
    steps = []
    for t, v, d in zip(w[::3], w[1::3], w[2::3]):
        val = f"{v / 1e6:g}MHz" if t == 0 and v else str(v)
        steps.append(f"{POWER.get(t, f'type{t}')}={val}" + (f" (+{d}ms)" if d else ""))
    return " -> ".join(steps)


def facts(m):
    drv = m.words(m.first("sensorDriverData"))
    name = m.first("sensorName")
    # slaveAddress, addr type, data type, id register, id, mask follow the
    # string references; locate them by shape so extra fields do not matter.
    for i in range(3, len(drv) - 6):
        s, at, dt, reg, cid, mask = drv[i:i + 6]
        if 0x10 <= s <= 0xfe and not s & 1 and at in (1, 2) and dt in (1, 2, 3, 4) \
           and reg <= 0xffff and mask in (0xffff, 0xffffff, 0xffffffff):
            print(f"  I2C address      0x{s >> 1:02x} (7-bit; stock 8-bit value 0x{s:02x})")
            print(f"  registers        {WIDTH[at]}-bit address, {WIDTH[dt]}-bit data")
            print(f"  chip id          0x{cid:x} at 0x{reg:04x}")
            break
    else:
        print("  I2C address      NOT FOUND, raw:", " ".join(f"{x:x}" for x in drv[:24]))
    seqs = m.named("powerSetting")
    if len(seqs) >= 2 and m.raw(seqs[0]) and m.raw(seqs[1]):
        print("  power up        ", power(m, seqs[0]))
        print("  power down      ", power(m, seqs[1]))
    for key in ("actuatorName", "eepromName", "oisName"):
        for n in m.named(key):
            r = m.raw(n)
            if len(r) == 8:     # {length, node} reference in moduleConfiguration
                ref = struct.unpack("<2I", r)[1]
                if ref in m.nodes and m.nodes[ref][2]:
                    print(f"  {key:16s} {m.text(ref)}")
            elif len(r) > 3 and all(32 <= c < 127 for c in r.rstrip(b"\0")):
                print(f"  {key:16s} {m.text(n)}")
    # First data word of each driver block after the {length, name} reference:
    # the 8-bit I2C address in the low half, the bus speed in the high half.
    for key in ("actuatorDriver", "EEPROMDriverData", "OISDriver"):
        for n in m.named(key):
            if m.nodes[n][2] < 24:
                continue
            w = m.words(n)
            a = next((x & 0xffff for x in w[1:8] if 0 < x >> 16 <= 0x40
                      and 0x10 <= x & 0xffff <= 0xfe and not x & 1), None)
            if a:
                print(f"  {key:16s} I2C 0x{a >> 1:02x} (7-bit)")
    la = m.first("laneAssign")
    if la:
        print(f"  lane assign      0x{int.from_bytes(m.raw(la), 'little'):x}")
    streams = [n for n in m.named("streamConfiguration") if m.raw(n)]
    res = m.words(m.first("resolutionData"))
    for idx, n in enumerate(streams):
        s = m.words(n)
        # One stream is 15 words; the image stream has CSI data type 0x2a-0x2d.
        for k in range(0, len(s) - 14, 15):
            if s[k + 2] in (0x2a, 0x2b, 0x2c, 0x2d):
                print(f"  mode {idx}: {s[k + 5]}x{s[k + 6]} at ({s[k + 3]},{s[k + 4]}),"
                      f" data type 0x{s[k + 2]:x}, {s[k + 7]} bit")
                break
    # ... {n, tpgInfo}, laneCount, {n, downScaleFactor}, settleTimeNs, is3Phase
    down = set(m.named("downScaleFactor"))
    k = 0
    for i in range(1, len(res) - 4):
        if res[i + 2] in down and res[i + 1] in (0, 1) and 1 <= res[i] <= 4:
            phy = {0: "D-PHY", 1: "C-PHY"}.get(res[i + 4], f"unknown ({res[i + 4]})")
            unit = "trios" if res[i + 4] == 1 else "lanes"
            fps = clock = None
            for j in range(max(0, i - 14), i - 1):
                f, = struct.unpack("<d", struct.pack("<2I", res[j], res[j + 1]))
                if 1 < f < 1000:
                    fps, clock = f, res[j - 3]
                    break
            extra = f", {fps:.2f} fps, output pixel clock {clock / 1e6:g} Mpix/s" if fps else ""
            print(f"  mode {k} link: {res[i]} {unit}, {phy}, stock settle value {res[i + 3]}{extra}")
            k += 1
    if not k:
        print("  link             NOT DECODED, raw:", " ".join(f"{x:x}" for x in res[:40]))
    return name


def main(argv):
    regs = "--regs" in argv
    files = [a for a in argv if a != "--regs"]
    if not files:
        sys.exit(__doc__)
    bad = 0
    for path in files:
        print(path.rsplit("/", 1)[-1])
        try:
            m = Module(path)
            facts(m)
            if regs:
                for n in m.named("regSetting"):
                    if m.nodes[n][2]:
                        print(f"== regSetting node {n}")
                        for a, v, at, dt, op, delay in m.regs(n):
                            print(f"0x{a:04x} {' '.join(f'0x{x:x}' for x in v)} at={at} dt={dt} op={op} delay={delay}us")
        except (ValueError, struct.error, KeyError, TypeError, IndexError) as err:
            print(f"  NOT READABLE: {err}")
            bad = 1
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
