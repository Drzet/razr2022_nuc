#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Isolated apply/check and host regression. Never uses the phone.
Optional prepared ARM64 output: compile only both changed objects.
"""
import argparse
import pathlib
import re
import shutil
import subprocess
import tempfile

D = pathlib.Path(__file__).resolve().parent
P = D.parent
DIR = pathlib.Path("drivers/power/supply")
WD = pathlib.Path("drivers/watchdog")
INPUTS = {
    "oneli_watchcat.inc": "9d7061a09f132dea2e61b3a99a68fbb310b30e92",
    "oneli_flip.c": "dbe65dfa37ff96536ad2431f4a3d70d4d04544d2",
    "oneli_policy.h": "24eaa4f851404dc5bc95bbba2c9456fa3daba6c1",
    "oneli_auto.h": "2b03903c153d2563ae359b1f9ef2101a886ba1da",
    "oneli_control.h": "e59047a5305cd01dfc1ab61cd88a17735406a621",
}

def run(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True)

def extract(text, signature):
    start = text.index(signature)
    return text[start:text.index("\n}", start)+2] + "\n"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()
    src = args.source.resolve()
    out = args.out.resolve() if args.out else None
    with tempfile.TemporaryDirectory(prefix="oneli-wdt-check-") as tmp:
        t = pathlib.Path(tmp)
        stage = t / DIR
        stage.mkdir(parents=True)
        (t / WD).mkdir(parents=True)
        (t / "include/linux").mkdir(parents=True)
        for name, sha in {"Kconfig": "f7d0a0c2c0ef1686754727bad0ba69883e2fc83e", "Makefile": "9ac406677aba590538e1c9aa1d833df9cd116399"}.items():
            original = src / WD / name
            got = subprocess.check_output(["git", "hash-object", str(original)], text=True).strip()
            if got != sha:
                raise RuntimeError(f"unreviewed watchdog {name}: {got}")
            shutil.copyfile(original, t / WD / name)
        for f, sha in INPUTS.items():
            original = src / DIR / f
            got = subprocess.check_output(["git", "hash-object", str(original)], text=True).strip()
            if got != sha:
                raise RuntimeError(f"unreviewed input {f}: {got}")
            shutil.copyfile(original, stage / f)
        patch = D / "0001-shared-watchdog-flip-heat-retry.patch"
        run("git", "apply", "--check", "--whitespace=error", str(patch), cwd=t)
        run("git", "apply", "--whitespace=error", str(patch), cwd=t)
        run("git", "apply", "--check", "--reverse", str(patch), cwd=t)
        for p in stage.iterdir():
            shutil.copyfile(p, t / p.name)

        # Real backend, with includes replaced by explicit host mocks.
        system = (t / WD / "oneli_gunyah_watchdog.c").read_text()
        backend = system[system.index("#define WDT_CALL"):system.index("static int feeder_thread")]
        for signature in ("static int watch_pm_event(", "static int watch_reboot(",
                          "static int watch_panic(", "static ssize_t enabled_show(",
                          "static ssize_t enabled_store("):
            backend += "\n" + extract(system, signature)
        (t/"backend.inc").write_text(backend)
        shutil.copyfile(P/"upstream-shared-gunyah-watchdog/test-backend.c", t/"test-backend.c")
        run("cc", "-std=gnu11", "-Wall", "-Wextra", "-Werror",
            "-Wno-unused-parameter", "-Wno-unused-function", "-Wno-unused-variable",
            "-o", "test-backend", "test-backend.c", cwd=t)
        run("./test-backend", cwd=t)

        # Reuse the repository's existing flip gauge/paired policy model,
        # with the actual current driver extracted from the patched source
        # rather than replaying obsolete Margay4 patch chains.
        f = (t/"oneli_flip.c").read_text()
        driver = f[f.index("#define SAMPLE_MS"):f.index("static int max_cooling")]
        driver = driver.replace('#include "oneli_watchcat.inc"\n', "")
        for sig in ("static irqreturn_t chip_irq(", "static int set_enabled(",
                    "static const char *pack_state(", "static int quiesce(",
                    "static ssize_t surface_cooling_state_show(",
                    "static ssize_t surface_cooling_state_store("):
            driver += "\n" + extract(f, sig)
        (t/"driver.inc").write_text(driver)
        (t/"getter.inc").write_text(extract(f, "static int flip_property("))
        sim = (P/"margay4-paired/sim.c").read_text()
        sim = re.sub(r"^(enum power_supply_property \{.*)$",
                     r"\1\n POWER_SUPPLY_PROP_SCOPE, POWER_SUPPLY_PROP_STATUS, POWER_SUPPLY_PROP_CAPACITY, POWER_SUPPLY_PROP_HEALTH, POWER_SUPPLY_PROP_CHARGE_FULL, POWER_SUPPLY_PROP_CHARGE_NOW, POWER_SUPPLY_PROP_CHARGE_FULL_DESIGN,", sim, flags=re.M)
        sim = sim.replace("static int i2c_smbus_read_word_data",
                          "static int rm = 498, fcc = 630, fcc_delay;\nstatic int i2c_smbus_read_word_data")
        sim = sim.replace("case 0x1c: return (int)soc_f;",
                          "case 0x1c: return (int)soc_f;\n case 0x0c: return rm; case 0x0e: tick += fcc_delay; fcc_delay = 0; return fcc;")
        sim = sim.replace("int main(void)", "static void paired_tests(void)")
        # Add exact independent fixture knobs, not changes to the old model.
        sim = sim.replace("#include <assert.h>", "#include <assert.h>\n#include <limits.h>")
        sim = sim.replace("static int phase_ms, limit = 3000;", """
static int phase_ms, limit = 3000;
static int usb_uv = 8800000, online_override = -1;
static bool fail_ce_off;
static unsigned int weak_lines, giveups;
static int sysfs_emit(char *buf, const char *fmt, ...)
{
    va_list ap; int n;
    va_start(ap, fmt); n = vsnprintf(buf, 32, fmt, ap); va_end(ap);
    return n;
}
static int kstrtouint(const char *s, unsigned int base, unsigned int *v)
{
    char *end; unsigned long n;
    if (*s == '-') return -EINVAL;
    errno = 0; n = strtoul(s, &end, base);
    if (errno || n > UINT_MAX) return -ERANGE;
    if (end == s || (*end && strcmp(end, "\\n"))) return -EINVAL;
    *v = n; return 0;
}
""")
        sim = sim.replace("g->val = v; return 0;", "if (fail_ce_off && g == &line[0] && !v) return -EIO; g->val = v; return 0;")
        sim = sim.replace("v->intval = vbus; break;", "v->intval = online_override < 0 ? vbus : online_override; break;")
        sim = sim.replace(": 8800000; break;", ": usb_uv; break;")
        sim = sim.replace("if (!strncmp(buf, \"flip-pause\", 10))", """if (strstr(buf, "wait=180s")) weak_lines++;
    if (strstr(buf, "flip-usb waiting for unplug")) giveups++;
    if (!strncmp(buf, "flip-pause", 10))""")
        sim = sim.replace("vbus = gauge_dead = false;", """vbus = gauge_dead = fail_ce_off = false;
    usb_uv = 8800000; online_override = -1; weak_lines = giveups = 0;""")
        sim += "\n" + (P/"margay4-gauges/test.inc").read_text().replace("int main(void)", "static int gauge_tests(void)")
        sim += "\n" + (D/"test-flip.inc").read_text()
        (t/"sim.c").write_text(sim)
        run("cc", "-std=gnu11", "-O2", "-Wall", "-Werror",
            "-Wno-unused-function", "-Wno-declaration-after-statement",
            "sim.c", "-lm", "-o", "sim", cwd=t)
        run("./sim", cwd=t)

        if out:
            shutil.copyfile(t / WD / "oneli_gunyah_watchdog.c", t / "oneli_gunyah_watchdog.c")
            (t/"Makefile").write_text("obj-m := oneli_flip.o oneli_gunyah_watchdog.o\nccflags-y += -I$(src)/include -DCONFIG_ONELI_GUNYAH_WATCHDOG=1\n")
            run("make", "-C", str(out), "M="+str(t), "ARCH=arm64",
                "W=1", "KCFLAGS=-Werror", "oneli_flip.o", "oneli_gunyah_watchdog.o")
            print("PASS prepared-kernel isolated objects (not built-in link or modpost)")
        else:
            print("No prepared kernel output supplied; no kernel compile attempted")

if __name__ == "__main__":
    main()
