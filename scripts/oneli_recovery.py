#!/usr/bin/env python3
"""Retrieve or audit ONE pinned Motorola package. No device I/O, no XML execution."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

URL = "https://mirrors-obs-1.lolinet.com/firmware/lenomola/2022/oneli/official/RETGB/XT2251-1_ONELI_RETEU_14_U2SLS34.1-42-14-11_subsidy-DEFAULT_regulatory-DEFAULT_cid50_CFC.xml.zip"
SIZE = 4353164507
SHA = "620117217b2474411ce8f86c9a0e08d9b9fd82f42098c3ab65b1fcd6d976903c"
PINS = {
    "boot.img": "287b3b5e3c61dec6a40f2b9203942b57533df206b0ed2ef16ecdb6bbe01e305d",
    "vendor_boot.img": "1c27e22565f6f50919812bfcb5254cea2f3b629d98f5c26a7b54f5ece452036e",
    "dtbo.img": "daf02eb24af55cf4c20569db51b5bca70f0550d035846672ef3054f0c0484bd0",
    "vbmeta.img": "2eab9c3e71dc1a5089337b8d84dbb8cb528a22143cf912f3710d23552a290872",
    "gpt.bin": "dd97f6d335e53cefe0d5ca0707b980b229f197dd06bead7dc066d3e935baebb4",
    "flashfile.xml": "052aa0ad1bbd772ef203c57fdc22bdb1e4494d8a0b4e79a234f161632745a318",
    "servicefile.xml": "cf2e39f6c85ce2ae26fb7dd94c58a8287e5c05f7b793d9a48a639fb6e2980085",
}
TARGETS = ("boot", "vendor_boot", "dtbo")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(path):
    require(path.is_file() and path.stat().st_size == SIZE, "archive missing or wrong size")
    with path.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == SHA, "archive SHA-256 mismatch")


def download(folder):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / URL.rsplit("/", 1)[1]
    if path.exists():
        return path
    tmp = path.with_suffix(".zip.partial")
    require(not tmp.is_symlink(), "unsafe partial path")
    start = tmp.stat().st_size if tmp.exists() else 0
    require(start <= SIZE, "oversize partial file")
    if start < SIZE:
        req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-", "Accept-Encoding": "identity"})
        with urllib.request.urlopen(req, timeout=90) as r:
            require(r.status == 206 and r.headers.get("Content-Range") ==
                    f"bytes {start}-{SIZE-1}/{SIZE}", "unexpected mirror response")
            with tmp.open("ab") as out:
                while start < SIZE:
                    block = r.read(min(1024**2, SIZE-start))
                    require(block, "interrupted download, rerun to resume")
                    out.write(block)
                    start += len(block)
    verify(tmp)
    path.hardlink_to(tmp)
    tmp.unlink()
    return path


def geometry(gpt):
    # This pinned Motorola container has six primary GPTs with 4 KiB sectors.
    found = {}
    off = gpt.find(b"EFI PART")
    while off >= 0:
        lba, count, stride = struct.unpack_from("<QII", gpt, off+72)
        require(lba == 2 and stride == 128 and count <= 128, "unexpected GPT")
        for i in range(count):
            at = off + 4096 + stride*i
            name = gpt[at+56:at+128].decode("utf-16le").split("\0")[0]
            if name in {f"{p}_{s}" for p in TARGETS for s in "ab"}:
                first, last = struct.unpack_from("<QQ", gpt, at+32)
                require(name not in found and last >= first, "ambiguous GPT")
                found[name] = (last-first+1)*4096
        off = gpt.find(b"EFI PART", off+8)
    require(len(found) == 6, "missing GPT entries")
    return found


def avb(v, images):
    # Compare salted hash descriptors. This does not authenticate a signing key.
    require(v[:4] == b"AVB0", "vbmeta magic")
    auth = struct.unpack_from(">Q", v, 12)[0]
    offset, size = struct.unpack_from(">QQ", v, 96)
    p = 256 + auth + offset
    end = p + size
    require(end <= len(v), "descriptor area")
    checked = {}
    while p < end:
        tag, n = struct.unpack_from(">QQ", v, p)
        require(p+16+n <= end, "descriptor overrun")
        if tag == 2:
            length, alg, nl, sl, dl = struct.unpack_from(">Q32sIII", v, p+16)
            at = p+132
            require(at+nl+sl+dl <= p+16+n, "hash descriptor overrun")
            name = v[at:at+nl].decode("ascii")
            if name in TARGETS:
                data = images[name+".img"]
                salt = v[at+nl:at+nl+sl]
                expected = v[at+nl+sl:at+nl+sl+dl]
                h = hashlib.new(alg.rstrip(b"\0").decode("ascii"), salt)
                h.update(memoryview(data)[:length])
                require(name not in checked and h.digest() == expected, name+" AVB digest")
                require(data[-64:-60] == b"AVBf" and
                        struct.unpack_from(">Q", data, len(data)-52)[0] == length, name+" footer")
                checked[name] = length
        p += 16+n
    require(set(checked) == set(TARGETS), "missing AVB coverage")
    return checked


def inspect(z):
    require(len(z.infolist()) == len(set(z.namelist())) == 35, "unexpected archive members")
    files = {k: z.read(k) for k in PINS}
    for name, data in files.items():
        require(hashlib.sha256(data).hexdigest() == PINS[name], name+" SHA-256")
    report = {"archive_sha256": SHA, "members": {}, "recipes": {}}
    md5 = {}
    for entry in z.infolist():
        h = hashlib.sha256()
        m = hashlib.md5(usedforsecurity=False)
        with z.open(entry) as src:
            while block := src.read(1024**2):
                h.update(block)
                m.update(block)
        md5[entry.filename] = m.hexdigest()
        report["members"][entry.filename] = [entry.file_size, h.hexdigest()]
    for recipe in ("flashfile.xml", "servicefile.xml"):
        root = ET.fromstring(files[recipe])
        steps = root.findall(".//step")
        writes = [s for s in steps if s.get("operation") == "flash"]
        for step in writes:
            require(md5[step.attrib["filename"]] == step.attrib["MD5"].lower(), "XML MD5")
        report["recipes"][recipe] = {
            "cid": root.find(".//cid_value").get("value"),
            "model": root.find(".//phone_model").get("model"),
            "version": root.find(".//software_version").get("version"),
            "writes": [s.get("partition") for s in writes],
            "erases": [s.get("partition") for s in steps if s.get("operation") == "erase"],
        }
    report["partition_bytes"] = geometry(files["gpt.bin"])
    report["avb_payload_bytes"] = avb(files["vbmeta.img"], files)
    report["package_rollback_index"] = struct.unpack_from(">Q", files["vbmeta.img"], 112)[0]
    return report, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--archive", type=Path)
    source.add_argument("--download", type=Path, metavar="CACHE_DIR")
    parser.add_argument("--extract", type=Path, metavar="NEW_PRIVATE_DIR")
    args = parser.parse_args()
    path = args.archive or download(args.download)
    verify(path)
    with zipfile.ZipFile(path) as z:
        report, files = inspect(z)
    if args.extract:
        args.extract.mkdir(mode=0o700, parents=True, exist_ok=False)
        for name in TARGETS:
            with (args.extract / (name+".img")).open("xb") as dst:
                dst.write(files[name+".img"])
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
