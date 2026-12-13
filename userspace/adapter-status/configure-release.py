#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generate a C literal from an explicit, canonical kernelrelease record."""
import pathlib
import re
import sys
import tempfile


def validate(data):
    # Linux uname release has at most 64 bytes excluding the terminator.
    # Refuse shell/C metacharacters, whitespace, non-ASCII, extra lines.
    if not re.fullmatch(rb"[A-Za-z0-9._+~-]{1,64}\n", data):
        raise ValueError("release file must contain one safe ASCII token (1..64 bytes) plus newline")
    return data[:-1]


def configure(source, out):
    with source.open("rb") as f:
        data = f.read(66)
    release = validate(data)
    for name, value in (
        ("expected-release.h", b'#define EXPECTED_RELEASE "' + release + b'"\n'),
        ("expected-release.txt", data),
    ):
        dest = out / name
        if not dest.exists() or dest.read_bytes() != value:
            tmp = dest.with_suffix(dest.suffix + ".tmp")
            tmp.write_bytes(value)
            tmp.replace(dest)


def self_test():
    for good in (b"x\n", b"7.3.0-rc6+test~x_2\n", b"x" * 64 + b"\n"):
        assert validate(good) == good[:-1]
    for bad in (b"", b"\n", b"x", b"x\n\n", b"x\r\n", b"x y\n",
                b'x"y\n', b"x\\y\n", b"\xff\n", b"x" * 65 + b"\n"):
        try:
            validate(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    with tempfile.TemporaryDirectory() as td:
        d = pathlib.Path(td)
        source = d / "input"
        try:
            configure(source, d)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("missing release accepted")
        source.write_bytes(b"fixture-one\n")
        configure(source, d)
        assert (d / "expected-release.h").read_bytes() == b'#define EXPECTED_RELEASE "fixture-one"\n'
        source.write_bytes(b"fixture-two\n")
        configure(source, d)
        assert (d / "expected-release.h").read_bytes() == b'#define EXPECTED_RELEASE "fixture-two"\n'
        assert (d / "expected-release.txt").read_bytes() == b"fixture-two\n"
    print("RELEASE_INPUT_TEST_PASS")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) == 3:
        try:
            configure(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
        except (OSError, ValueError) as e:
            sys.exit(str(e))
    else:
        sys.exit("usage: configure-release.py RELEASE_FILE OUT_DIRECTORY")
