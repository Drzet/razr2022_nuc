#!/usr/bin/env python3
"""Exercise the exact owner line with fake cat/getprop; never contact a phone."""
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

FIELDS = "soc_id revision hw_platform platform_version platform_subtype_id platform_oem_variant_id pmic_model pmic_die_revision dtb_idx dtbo_idx".split()
EXPECTED_CALLS = [("cat", "/sys/devices/soc0/" + k) for k in FIELDS[:8]] + [("getprop", "ro.boot." + k) for k in FIELDS[8:]]


def mock(values):
    lines = ['#!/bin/sh', 'test "$#" = 1 || exit 99',
             'printf "%s\\t%s\\n" "${0##*/}" "$1" >> "$CALLS"', 'case "$1" in']
    for key, (_, path) in zip(FIELDS, EXPECTED_CALLS):
        code, out, err = values[key]
        lines.append(f'{shlex.quote(path)}) printf %s {shlex.quote(out)}; printf %s {shlex.quote(err)} >&2; exit {code};;')
    lines.extend(['*) exit 99;;', 'esac'])
    return '\n'.join(lines) + '\n'


def main():
    helper = Path(__file__).with_name("oneli-stock-id.sh")
    if not helper.is_file():
        helper = Path(__file__).resolve().parents[2] / "scripts/oneli-stock-id.sh"
    line = helper.read_text()
    assert len(line.splitlines()) == 1
    positive = dict(zip(FIELDS, ["530", "1.0", "MTP", "65536", "0", "0", "65563", "0", "0", "0,3"]))
    normal = {k: (0, v + "\n", "") for k, v in positive.items()}
    # Synthetic values, not measurements or approved hardware tuples.
    mixed = normal | {"soc_id": (1, "", "cat: Permission denied PRIVATE_SERIAL\n"),
                      "revision": (1, "", "cat: No such file or directory\n"),
                      "hw_platform": (0, "\n", ""),
                      "platform_version": (1, "", "I/O error PRIVATE_SERIAL\n"),
                      "pmic_model": (1, "", "Operation not permitted\n"),
                      "dtb_idx": (0, "\n", ""),
                      "dtbo_idx": (1, "", "getprop: not found\n")}
    mixed_expected = positive | {"soc_id": "DENIED", "revision": "UNAVAILABLE", "hw_platform": "EMPTY", "platform_version": "ERROR", "pmic_model": "DENIED", "dtb_idx": "EMPTY_OR_UNSET", "dtbo_idx": "UNAVAILABLE"}
    unexpected = normal | {"soc_id": (0, "PRIVATE_SERIAL\n", ""),
                           "hw_platform": (0, "PRIVATE_SERIAL\n", ""),
                           "pmic_model": (0, "1" * 80 + "\n", ""),
                           "dtbo_idx": (0, "3\nPRIVATE_SERIAL\n", ""),
                           "revision": (0, "1.0\n", "warning PRIVATE_SERIAL\n")}
    unexpected_expected = positive | {k: "UNEXPECTED" for k in ("soc_id", "hw_platform", "pmic_model", "dtbo_idx", "revision")}
    missing = {k: (1, "", "No such file or directory\n") for k in FIELDS[:8]} | {k: (0, "\n", "") for k in FIELDS[8:]}
    cases = [("normal-and-zero", normal, positive),
             ("mixed-errors-and-empty", mixed, mixed_expected),
             ("unexpected-and-no-leak", unexpected, unexpected_expected),
             ("missing-and-unset", missing, {k: "UNAVAILABLE" if k in FIELDS[:8] else "EMPTY_OR_UNSET" for k in FIELDS})]
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for shell in (["dash"], ["bash", "--posix"]):
            subprocess.run(shell + ["-n", str(helper)], check=True)
            for name, values, expected in cases:
                for cmd in ("cat", "getprop"):
                    p = d / cmd
                    p.write_text(mock(values))
                    p.chmod(0o755)
                calls = d / "calls.tsv"
                calls.write_text("")
                env = os.environ | {"PATH": str(d) + os.pathsep + os.environ["PATH"], "CALLS": str(calls)}
                run = subprocess.run(shell + [str(helper)], env=env, text=True, capture_output=True, check=True, timeout=10)
                assert run.stdout.splitlines() == [f"{k}={expected[k]}" for k in FIELDS], (shell, name, run.stdout)
                assert run.stderr == "" and "PRIVATE_SERIAL" not in run.stdout
                assert [tuple(s.split("\t")) for s in calls.read_text().splitlines()] == EXPECTED_CALLS
                print(shell[0], name, "PASS")
                # Simulate the pasted command in an interactive shell with
                # a pre-existing r alias. Prove the alias really expands.
                calls.write_text("")
                env.update(PS1="", PS2="", HISTFILE="/dev/null", ENV="/dev/null")
                interactive = (["bash", "--noprofile", "--norc", "--posix", "-i"]
                               if shell[0] == "bash" else ["dash", "-i"])
                pasted = "alias r='echo ALIAS_ACTIVE'\nr\n" + line + "exit\n"
                run = subprocess.run(interactive, input=pasted, env=env, text=True,
                                     capture_output=True, check=True, timeout=10)
                assert run.stdout.splitlines() == ["ALIAS_ACTIVE"] + [f"{k}={expected[k]}" for k in FIELDS], (shell, name, run.stdout, run.stderr)
                assert "PRIVATE_SERIAL" not in run.stdout + run.stderr
                assert [tuple(s.split("\t")) for s in calls.read_text().splitlines()] == EXPECTED_CALLS
                print(shell[0], name, "interactive r alias PASS")
    print("16/16 fixture runs PASS; exact 10 allowlisted reads per run")


if __name__ == "__main__":
    main()
