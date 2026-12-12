"""Bounded in-memory newc editing. Never unpack owner paths on the host."""
import ctypes as C
from dataclasses import dataclass
import re
import stat
import struct
import zlib

from oneli_boot_v4_layout import align, magic_type, safe_slice, sha, u32

BLOCK = 8 << 20
LIMIT = 64 << 20
MAGIC = bytes.fromhex("02214c18")
lz = C.CDLL("liblz4.so.1")
lz.LZ4_versionString.restype = C.c_char_p
for function in (lz.LZ4_compress_default, lz.LZ4_decompress_safe):
    function.argtypes = [C.c_char_p, C.c_void_p, C.c_int, C.c_int]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def compress(raw):
    require(0 < len(raw) <= LIMIT, "newc length")
    out = bytearray(MAGIC)
    buf = C.create_string_buffer(lz.LZ4_compressBound(BLOCK))
    for pos in range(0, len(raw), BLOCK):
        chunk = raw[pos:pos + BLOCK]
        size = lz.LZ4_compress_default(chunk, buf, len(chunk), len(buf))
        require(size > 0, "LZ4 compression")
        out.extend(struct.pack("<I", size))
        out.extend(buf[:size])
    return bytes(out)


def decompress(data):
    # Allow stock comparison with gzip/raw archives. Output is always legacy LZ4.
    if data.startswith(b"070701"):
        return data
    if data.startswith(b"\x1f\x8b"):
        stream = zlib.decompressobj(31)
        raw = stream.decompress(data, LIMIT + 1)
        require(stream.eof and not stream.unused_data and len(raw) <= LIMIT, "gzip boundary")
        return raw
    require(data.startswith(MAGIC), "expected legacy LZ4, got " + magic_type(data))
    pos = 4
    raw = bytearray()
    buf = C.create_string_buffer(BLOCK)
    while pos < len(data):
        size = u32(data, pos)
        pos += 4
        require(0 < size <= lz.LZ4_compressBound(BLOCK), "invalid LZ4 block length")
        chunk = safe_slice(data, pos, size, "LZ4 block")
        pos += size
        n = lz.LZ4_decompress_safe(chunk, buf, size, BLOCK)
        require(n > 0 and len(raw) + n <= LIMIT, "bad or oversized LZ4 block")
        raw.extend(buf[:n])
    return bytes(raw)


def static_init(data):
    require(data[:7] == b"\x7fELF\x02\x01\x01" and len(data) >= 64, "ELF64 little endian")
    kind, machine, version, entry, offset = struct.unpack_from("<HHIQQ", data, 16)
    eh, stride, count = struct.unpack_from("<HHH", data, 52)
    require((kind, machine, version) == (2, 183, 1), "expected static AArch64 ET_EXEC")
    require(eh == 64 and stride == 56 and 0 < count <= 1024 and
            64 <= offset <= len(data) - stride * count, "ELF program table")
    executable = False
    for i in range(count):
        tag, flags, start, va, _, size, memory, alignment = struct.unpack_from(
            "<II6Q", data, offset + i * stride)
        require(tag not in (2, 3), "dynamic segment or interpreter")
        if tag == 1:
            require(size <= memory and start + size <= len(data) and
                    va + memory <= 1 << 64 and
                    (alignment <= 1 or (alignment & (alignment - 1) == 0 and
                                        (va - start) % alignment == 0)), "ELF load bounds")
            if flags & 1 and va <= entry and entry + 4 <= va + size and entry % 4 == 0:
                executable = True
    require(executable, "no executable file-backed entry point")


@dataclass(frozen=True)
class Member:
    name: str
    mode: int
    start: int
    body: int
    size: int

    def payload(self, raw):
        return raw[self.body:self.body + self.size]


def parse(raw):
    require(len(raw) <= LIMIT, "oversized newc")
    entries = {}
    pos = 0
    while True:
        header = safe_slice(raw, pos, 110, "newc header")
        require(re.fullmatch(rb"070701[0-9a-fA-F]{104}", header), "newc magic/fields")
        fields = [int(header[i:i+8], 16) for i in range(6, 110, 8)]
        mode, links, size, length, check = (fields[i] for i in (1, 4, 6, 11, 12))
        require(1 <= length <= 4096 and check == 0, "newc namesize/check")
        name_end = pos + 110 + length
        encoded = safe_slice(raw, pos + 110, length, "newc name")
        require(encoded[-1] == 0 and b"\0" not in encoded[:-1], "newc name termination")
        name = encoded[:-1].decode("ascii")
        body = align(name_end, 4)
        end = align(body + size, 4)
        require(end <= len(raw) and not any(raw[name_end:body]) and
                not any(raw[body+size:end]), "newc payload/padding")
        if name == "TRAILER!!!":
            require(size == 0 and not any(raw[end:]), "data after newc trailer")
            break
        name = name.removeprefix("./")
        require(name == "." or (re.fullmatch(r"[a-zA-Z0-9_+.,@:/=-]+", name) and
                all(x not in ("", ".", "..") for x in name.split("/"))), "unsafe newc name")
        require(name not in entries and name != "TRAILER!!!" and len(entries) < 65536,
                "duplicate/reserved newc path or entry limit")
        require((stat.S_ISDIR(mode) and size == 0) or
                (stat.S_ISREG(mode) and links == 1 and name != "."), "special/link entry")
        entries[name] = Member(name, mode, pos, body, size)
        pos = end
    for name in entries:
        parent = name
        while "/" in parent:
            parent = parent.rsplit("/", 1)[0]
            require(parent not in entries or stat.S_ISDIR(entries[parent].mode), "file as parent")
    init = entries.get("init")
    require(init and stat.S_ISREG(init.mode) and init.mode & 0o100 and init.size, "missing executable init")
    return entries, end


def describe(raw):
    entries, end = parse(raw)
    init = entries["init"]
    return dict(format="070701/newc", bytes=len(raw), sha256=sha(raw), trailer_end=end,
                init_sha256=sha(init.payload(raw)), init_bytes=init.size,
                members=[dict(path=e.name, mode=oct(e.mode), bytes=e.size,
                              header_name_sha256=sha(raw[e.start:e.body]),
                              sha256=sha(e.payload(raw))) for e in entries.values()])


def replace(raw, data):
    static_init(data)
    entries, end = parse(raw)
    old = entries["init"]
    require(old.payload(raw) != data, "unchanged init")
    # Keep every record verbatim except c_filesize and the init body. Keep
    # conventional GNU cpio block padding, or bare 4-byte mkbootfs alignment.
    size_at = old.start + 54
    out = (raw[:size_at] + b"%08x" % len(data) + raw[size_at+8:old.body] +
           data + bytes(-len(data) % 4) + raw[align(old.body + old.size, 4):end])
    return out + bytes(-len(out) % 512 if len(raw) % 512 == 0 else 0)
