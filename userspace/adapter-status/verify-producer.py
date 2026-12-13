#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Verify the coordinator-selected Round 41 producer, then copy its release bytes."""
import hashlib
import pathlib
import sys
import zipfile

ZIP = "a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279"
RELEASE = "8fabba1915f2863b68d1d523be1b0a697c1a5876e1b1a1188358c9f6ec60f250"
IMAGE = "f5ff647bbea02133103d72c0e81220296d6e893438c09f01f6f28825422b71dd"
IDENTITY = (
    b"project=749d4adb668eebbef467bf473b148c7db19f88fd\n"
    b"kernel=87a3382fb72119e68536469e615ea9bc8d94f3e0\n"
    b"coordinator=6826cea0ba7b824df454936af2fa1aa8c51481ea\n"
)
FILES = {
    "Image", "Module.symvers", "System.map", "kernel.config", "kernel.release",
    "modules.order", "modules.tar.zst", "sm8475-motorola-oneli.dtb",
    "source-identity.txt",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(archive, out):
    with archive.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == ZIP, "producer ZIP hash")
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) == 47 and z.testzip() is None,
                "producer member count, uniqueness or CRC")
        manifest = z.read("release/SHA256SUMS")
        seen = set()
        for line in manifest.decode("ascii").splitlines():
            digest, name = line.split()
            require(name.startswith("./") and name[2:] in FILES, "unexpected manifest path")
            name = name[2:]
            require(name not in seen, "duplicate manifest entry")
            seen.add(name)
            with z.open("release/" + name) as f:
                require(hashlib.file_digest(f, "sha256").hexdigest() == digest,
                        "manifest digest: " + name)
            print("PASS producer manifest", name)
        require(seen == FILES, "incomplete manifest")
        release = z.read("release/kernel.release")
        require(hashlib.sha256(release).hexdigest() == RELEASE and
                release == b"7.3.0-rc6-g87a3382fb721\n", "kernel.release pin")
        require(hashlib.sha256(z.read("release/Image")).hexdigest() == IMAGE, "Image pin")
        require(z.read("release/source-identity.txt") == IDENTITY, "source identity")
        require(z.read("evidence/project-sha.txt") == IDENTITY.splitlines()[0][8:] + b"\n",
                "project evidence identity")
        require(z.read("evidence/kernel-sha.txt") == IDENTITY.splitlines()[1][7:] + b"\n",
                "kernel evidence identity")
    out.mkdir(parents=True, exist_ok=False)
    (out / "kernel.release").write_bytes(release)
    (out / "source-identity.txt").write_bytes(IDENTITY)
    (out / "SHA256SUMS").write_bytes(manifest)
    (out / "producer-zip-sha256.txt").write_text(ZIP + "  artifact-16652458123.zip\n")
    print("ROUND42_PRODUCER_PASS")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: verify-producer.py ZIP NEW_OUTPUT_DIR")
    try:
        verify(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        sys.exit(str(exc))
