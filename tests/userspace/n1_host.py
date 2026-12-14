#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build and run only host mock fixtures; no phone PID1 or deployable outputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "tests/userspace"
R42 = ROOT / "userspace/adapter-status"
RELEASE = b"7.3.0-rc6-g991ea663ec98\n"
REPLAY_SHA = "836fe8d396bc56784bf21f7aa5dfa269e1876b8412b74a6d1c674afa56dffcd4"
WRAPS = ("getpid uname clock_gettime clock_nanosleep nanosleep reboot pause "
         "fstatfs statx mount readdir open pipe2 fork poll read kill waitpid "
         "__read_chk __poll_chk").split()


def replace_one(source, old, new):
    if source.count(old) != 1:
        raise ValueError("R42 fixture anchor changed: " + old)
    return source.replace(old, new)


def build_and_run(replay, sanitizer):
    raw = replay.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REPLAY_SHA:
        raise ValueError("accepted replay results SHA-256 mismatch")
    results = json.loads(raw)
    expected = (("identity-fallback", 4, 1, 0, 14),
                ("ddr-keys-fallback", 9, 1, 3, 4),
                ("mem-offline-fallback", 9, 1, 4, 5))
    if len(results) != len(expected):
        raise ValueError("unexpected accepted case count")
    rows = []
    for case, (name, status, valid, reason, slot) in zip(results, expected):
        if (case["case"], case["status"], case["valid"], case["reason"],
            case["guest_rc"]) != (name, status, valid, reason, 0):
            raise ValueError("accepted case mismatch")
        rows.append("    {%d, %d, %d, %d}," %
                    (case["status"], case["valid"], case["reason"], slot))
    with tempfile.TemporaryDirectory(prefix="oneli-n1-host-") as td:
        out = Path(td)
        release = out / "kernel.release"
        # Exact accepted release from coordinator queue, not a new build.
        release.write_bytes(RELEASE)
        subprocess.run(["python3", str(R42 / "configure-release.py"),
                        str(release), str(out)], check=True, timeout=10)
        (out / "n1-replay.h").write_text(
            "static const unsigned n1_replayed[][4] = {\n" +
            "\n".join(rows) + "\n};\n", encoding="ascii")
        source = (HERE / "test_adapter_status.c").read_text()
        # Existing wrappers and disposable filesystem fixtures are reused.
        # Retain old fixture functions, but never run its renamed main.
        source = replace_one(source, "int main(void)\n",
                             "int round42_fixture_main(void)\n")
        source = replace_one(source, "if(strstr(p,STATUS)){",
            'if(strstr(p,"/sys/firmware/oneli_fdt_reason") || '
            '(!n1_reason_only && strstr(p,STATUS))){')
        source = replace_one(source,
            "sx->stx_mnt_id=sys_path(name) && (mounted || foreign) ? 2 : 1;",
            'sx->stx_mnt_id=sys_path(name) && (mounted || foreign) ? 2 : 1;\n'
            '    if(n1_wrong_reason_mount && strstr(name,"/oneli_fdt_reason")) sx->stx_mnt_id=3;')
        generated = out / "fixture.c"
        generated.write_text("static _Bool n1_reason_only, n1_wrong_reason_mount;\n" +
                             source + "\n" + (HERE / "n1_consumer_test.c").read_text())
        exe = out / "host-fixture"
        flags = ["-std=c11", "-Os", "-Wall", "-Wextra", "-Werror", "-fno-ident"]
        env = dict(os.environ)
        if sanitizer:
            flags += ["-O1", "-g", "-fno-pie", "-no-pie", "-fsanitize=address,undefined",
                      "-fno-omit-frame-pointer"]
            env.update(ASAN_OPTIONS="detect_leaks=0", UBSAN_OPTIONS="halt_on_error=1")
        subprocess.run(["cc", *flags, "-I", str(HERE), "-I", str(out),
                        "-o", str(exe), str(generated),
                        "-Wl," + ",".join("--wrap=" + w for w in WRAPS)],
                       cwd=ROOT, check=True, timeout=90)
        print("ACCEPTED_REPLAY_SHA256", REPLAY_SHA, flush=True)
        print("ACCEPTED_RELEASE", RELEASE.decode().strip(), flush=True)
        subprocess.run([str(exe)], env=env, check=True, timeout=45)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--replay", type=Path, required=True)
    p.add_argument("--sanitizer", action="store_true")
    args = p.parse_args()
    build_and_run(args.replay, args.sanitizer)
