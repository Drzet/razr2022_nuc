# SPDX-License-Identifier: MIT
"""Minimal dependency-free flattened device tree reader/writer and container parsers.

Only what oneli_abl_sink.py needs: parse an FDT blob into a tree, edit it,
serialize it back (version 17), split concatenated blobs, and read Android
DTBO tables. Structural validation is strict; anything unexpected raises
FdtError rather than being guessed.
"""
import gzip
import struct
import zlib

FDT_MAGIC = 0xD00DFEED
DTBO_MAGIC = 0xD7B7AB1E
BEGIN_NODE, END_NODE, PROP, NOP, END = 1, 2, 3, 4, 9


class FdtError(Exception):
    pass


def _align(n, a=4):
    return (n + a - 1) & ~(a - 1)


class Node:
    def __init__(self, name):
        self.name = name
        self.props = {}            # insertion-ordered name -> bytes
        self.children = []

    def child(self, name):
        for c in self.children:
            if c.name == name:
                return c
        return None

    def find(self, path):
        """Resolve an absolute path; a component without '@' also matches 'name@unit'."""
        if path == '/':
            return self
        node = self
        for comp in path.strip('/').split('/'):
            hit = node.child(comp)
            if hit is None and '@' not in comp:
                hits = [c for c in node.children if c.name.split('@', 1)[0] == comp]
                hit = hits[0] if len(hits) == 1 else None
            if hit is None:
                return None
            node = hit
        return node

    def walk(self, path='/'):
        """Yield (absolute path, node) for this subtree; call on the root."""
        yield path, self
        for c in self.children:
            yield from c.walk(path.rstrip('/') + '/' + c.name)


class Fdt:
    def __init__(self, root, rsvmap=(), boot_cpuid=0):
        self.root = root
        self.rsvmap = list(rsvmap)
        self.boot_cpuid = boot_cpuid

    # ---- parsing ---------------------------------------------------------
    @classmethod
    def parse(cls, blob):
        if len(blob) < 40:
            raise FdtError('blob shorter than FDT header')
        (magic, total, off_struct, off_strings, off_rsv, version, last_comp,
         boot_cpuid, size_strings, size_struct) = struct.unpack('>10I', blob[:40])
        if magic != FDT_MAGIC:
            raise FdtError('bad FDT magic %#x' % magic)
        if total > len(blob) or version < 16 or last_comp > 17:
            raise FdtError('unsupported or truncated FDT (version %d)' % version)
        if off_struct + size_struct > total or off_strings + size_strings > total:
            raise FdtError('FDT blocks exceed totalsize')
        rsv, pos = [], off_rsv
        while True:
            if pos + 16 > total:
                raise FdtError('unterminated memory reservation map')
            addr, size = struct.unpack('>QQ', blob[pos:pos + 16])
            pos += 16
            if addr == 0 and size == 0:
                break
            rsv.append((addr, size))
        strings = blob[off_strings:off_strings + size_strings]
        pos, end = off_struct, off_struct + size_struct
        stack, root = [], None
        while pos < end:
            tok, = struct.unpack('>I', blob[pos:pos + 4])
            pos += 4
            if tok == BEGIN_NODE:
                nul = blob.index(b'\0', pos)
                node = Node(blob[pos:nul].decode('ascii'))
                pos = _align(nul + 1)
                if stack:
                    stack[-1].children.append(node)
                elif root is None:
                    root = node
                else:
                    raise FdtError('multiple root nodes')
                stack.append(node)
            elif tok == END_NODE:
                if not stack:
                    raise FdtError('unbalanced END_NODE')
                stack.pop()
            elif tok == PROP:
                if not stack:
                    raise FdtError('property outside node')
                length, nameoff = struct.unpack('>II', blob[pos:pos + 8])
                pos += 8
                if nameoff >= len(strings):
                    raise FdtError('property name offset out of range')
                name = strings[nameoff:strings.index(b'\0', nameoff)].decode('ascii')
                if name in stack[-1].props:
                    raise FdtError('duplicate property %s' % name)
                stack[-1].props[name] = bytes(blob[pos:pos + length])
                pos = _align(pos + length)
            elif tok == NOP:
                continue
            elif tok == END:
                if stack:
                    raise FdtError('FDT_END inside a node')
                break
            else:
                raise FdtError('bad token %#x' % tok)
        if root is None or stack:
            raise FdtError('incomplete structure block')
        return cls(root, rsv, boot_cpuid)

    # ---- serialization ---------------------------------------------------
    def to_bytes(self):
        strings, offsets = bytearray(), {}

        def stroff(name):
            if name not in offsets:
                offsets[name] = len(strings)
                strings.extend(name.encode('ascii') + b'\0')
            return offsets[name]

        st = bytearray()

        def emit(node):
            st.extend(struct.pack('>I', BEGIN_NODE))
            name = node.name.encode('ascii') + b'\0'
            st.extend(name + b'\0' * (_align(len(name)) - len(name)))
            for k, v in node.props.items():
                st.extend(struct.pack('>III', PROP, len(v), stroff(k)))
                st.extend(v + b'\0' * (_align(len(v)) - len(v)))
            for c in node.children:
                emit(c)
            st.extend(struct.pack('>I', END_NODE))

        emit(self.root)
        st.extend(struct.pack('>I', END))
        rsv = b''.join(struct.pack('>QQ', a, s) for a, s in self.rsvmap) + b'\0' * 16
        off_rsv = 40
        off_struct = _align(off_rsv + len(rsv), 8)
        off_strings = off_struct + len(st)
        total = off_strings + len(strings)
        hdr = struct.pack('>10I', FDT_MAGIC, total, off_struct, off_strings, off_rsv,
                          17, 16, self.boot_cpuid, len(strings), len(st))
        out = bytearray(hdr + rsv)
        out.extend(b'\0' * (off_struct - len(out)))
        out.extend(st + strings)
        return bytes(out)

    # ---- helpers ---------------------------------------------------------
    def max_phandle(self):
        best = 0
        for _, n in self.root.walk():
            for key in ('phandle', 'linux,phandle'):
                v = n.props.get(key)
                if v is not None and len(v) == 4:
                    best = max(best, struct.unpack('>I', v)[0])
        return best


def split_concatenated(blob):
    """Split a buffer of back-to-back FDTs (as in a vendor_boot dtb section)."""
    out, pos = [], 0
    while pos + 8 <= len(blob):
        magic, total = struct.unpack('>II', blob[pos:pos + 8])
        if magic != FDT_MAGIC:
            if any(blob[pos:]):
                raise FdtError('non-FDT data at offset %#x in DTB section' % pos)
            break
        if total < 40 or pos + total > len(blob):
            raise FdtError('truncated FDT at offset %#x' % pos)
        out.append(blob[pos:pos + total])
        pos += total
    if not out:
        raise FdtError('no FDT found')
    return out


def dtbo_entries(blob):
    """Return the DT entries of an Android DTBO image (dt_table v0/v1), decompressed."""
    if len(blob) < 32:
        raise FdtError('DTBO image too short')
    (magic, total, hdr_size, ent_size, count, ent_off, _page, version) = struct.unpack('>8I', blob[:32])
    if magic != DTBO_MAGIC:
        raise FdtError('bad DTBO magic %#x' % magic)
    if total > len(blob) or ent_size < 32 or count == 0 or count > 4096:
        raise FdtError('implausible DTBO table header')
    out = []
    for i in range(count):
        e = ent_off + i * ent_size
        if e + 32 > total:
            raise FdtError('DTBO entry table truncated')
        dt_size, dt_off, _id, _rev, flags = struct.unpack('>5I', blob[e:e + 20])
        if dt_off + dt_size > total:
            raise FdtError('DTBO entry %d out of range' % i)
        data = blob[dt_off:dt_off + dt_size]
        comp = flags & 0xF if version >= 1 else 0
        if comp == 1:
            data = zlib.decompress(data)
        elif comp == 2:
            data = gzip.decompress(data)
        elif comp != 0:
            raise FdtError('DTBO entry %d: unknown compression %d' % (i, comp))
        out.append(bytes(data))
    return out


def build_dtbo(entries, page_size=4096, version=0):
    """Test helper: build an uncompressed DTBO image."""
    hdr_size, ent_size = 32, 32
    ent_off = hdr_size
    data_off = ent_off + ent_size * len(entries)
    table, payload = bytearray(), bytearray()
    for i, d in enumerate(entries):
        table += struct.pack('>8I', len(d), data_off + len(payload), i, 0, 0, 0, 0, 0)
        payload += d
    total = data_off + len(payload)
    hdr = struct.pack('>8I', DTBO_MAGIC, total, hdr_size, ent_size, len(entries), ent_off,
                      page_size, version)
    return bytes(hdr + table + payload)
