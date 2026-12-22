#!/usr/bin/env python3
"""Metadata-only fingerprint inventory of the pinned public Oneli stock package.

Runs on an ephemeral CI host. Input is mounted read-only file trees. Output is
file names, sizes, SHA-256, ELF class, matched identifier tokens and matching
lines of plain-text config. No stock binary or raw string dump is written.
"""
import argparse, hashlib, json, os, re
from pathlib import Path

NAME = re.compile(r"(?i)(fpc|goodix|gfp|gf_|finger|biometric|egis|ets_|fps|silead|focal|cdfinger|"
                  r"gatekeeper|keymaster|keymint|km41|smcinvoke|qseecom|QSEECom|minkdescriptor|"
                  r"fido|widevine|soter|qbt|hwauth|secure_element|strongbox)")
FP = re.compile(r"(?i)(fpc|goodix|gfp|gf_|finger|biometric|egis|ets_|silead|focal|cdfinger|qbt)")
TOKEN = re.compile(rb"(?i)(fpc[ _-]?1[0-9]{3}[a-z]?|fpc_?bep|fpctzapp\w*|gf_?chip_?\w{3,12}|gf[39]\d{3}\w{0,4}|"
                   rb"goodixfp\w*|gfp\d{4}|et[57]\d{2}\w?|egis\w{0,8}|"
                   rb"/dev/(?:fpc|goodix|esfp|gf)[\w/]*|/sys/[\w./:,-]*(?:fpc|goodix|finger)[\w./:,-]*|"
                   rb"/dev/(?:smcinvoke|qseecom)|libQSEEComAPI\.so|libminkdescriptor\.so|libqtee\w*\.so|"
                   rb"QSEECom_\w+|qseecom_compat\w*|IQSEEComCompat\w*|CAppLoader\w*|"
                   rb"QC_IMAGE_VERSION_STRING=[\w.\-]{1,80}|OEM_IMAGE_VERSION_STRING=[\w.\-]{1,80})")
TEXT = re.compile(r"\.(rc|xml|prop|load|dep|alias|blocklist|sh|txt|conf|te|cil)$|(^|/)(modules\.\w+|\w+_contexts|build\.prop)$")
LINE = re.compile(r"(?i)(fpc|goodix|finger|egis|ets_|fps[_ ./]|qseecom|smcinvoke|gatekeeper|keymint|keymaster)")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--tree", action="append", required=True, metavar="LABEL=DIR")
    a.add_argument("--json-out", type=Path, required=True)
    a = a.parse_args()
    out = {"trees": {}, "note": "names, hashes and matched tokens only; public package, not the handset"}
    for spec in a.tree:
        label, root = spec.split("=", 1)
        root = Path(root)
        n, hits, text, images = 0, [], [], []
        for d, dirs, names in os.walk(root, followlinks=False):
            dirs.sort()
            for name in sorted(names):
                p = Path(d) / name
                rel = p.relative_to(root).as_posix()
                n += 1
                if re.search(r"(?i)\.(mdt|mbn)$", name):
                    images.append(rel)
                if p.is_symlink():
                    if NAME.search(rel):
                        hits.append({"path": rel, "symlink": os.readlink(p)})
                    continue
                if not p.is_file():
                    continue
                if NAME.search(rel):
                    row = {"path": rel, "bytes": p.stat().st_size, "sha256": sha(p)}
                    data = p.read_bytes() if p.stat().st_size < 64 << 20 else b""
                    if data[:4] == b"\x7fELF":
                        row["elf_class"] = {1: 32, 2: 64}.get(data[4])
                    if FP.search(rel) or b"\x7fELF" != data[:4]:
                        row["tokens"] = sorted({m.decode("ascii", "replace") for m in TOKEN.findall(data)})[:120]
                    hits.append(row)
                if TEXT.search(rel) and p.stat().st_size < 4 << 20:
                    for i, line in enumerate(p.read_text("utf-8", "replace").splitlines(), 1):
                        if LINE.search(line) and "build.fingerprint" not in line:
                            text.append({"path": rel, "line": i, "text": line.strip()[:220]})
        out["trees"][label] = {"files": n, "matches": hits, "text_matches": text[:1500],
                               "text_match_total": len(text), "firmware_images": images}
        print(label, n, "files", len(hits), "matches", len(text), "text lines", flush=True)
    a.json_out.parent.mkdir(parents=True, exist_ok=True)
    a.json_out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")

if __name__ == "__main__":
    main()
