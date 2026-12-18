#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline metadata and byte verification, no device or kernel actions."""
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tarfile
import zipfile

RELEASE = "7.3.0-rc6-dpdiag-g6ae444199945"
KERNEL = "6ae444199945eae07c5e3dccec9b9e6ed33e8dd1"
PINNED = {
    "boot-corrected.zip": "86dbcdd3b1e024eed86277475fd37ae1b27924c9cd4112575fc51a669033f4bc",
    "boot-evidence.zip": "fa9a032dc95907f7e09a6abe2203fa8d6d42a68518fd9689826221367867f0b4",
    "dp-toolkit.zip": "f1a62694ce4ce816d8a238943db8ae4047acb49165b8ab79474a8d2998606627",
}
GROUPS = {
    "storage_prerequisites": ["phy-qcom-qmp-ufs", "ufs-qcom"],
    "pas_and_transport": ["qrtr", "qrtr-smd", "qcom_pd_mapper", "qcom_q6v5_pas", "pmic_glink"],
    "display": ["phy-qcom-qmp-combo","dispcc-sm8450","ps5169","gpio-sbu-mux","pmic_glink_altmode","ucsi_glink","typec_ucsi","ubwc_config","msm"],
    "dock_network_drivers": ["r8152","cdc_ether","cdc_ncm","ax88179_178a"],
    "existing_acm_and_ncm_reference": ["libcomposite","u_serial","usb_f_acm","u_ether","usb_f_ncm"],
}

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def order(dep, roots):
    done = set()
    visiting = set()
    result = []
    def visit(node):
        require(node in dep, "missing dependency " + node)
        require(node not in visiting, "dependency cycle at " + node)
        if node in done:
            return
        visiting.add(node)
        for child in dep[node]:
            visit(child)
        visiting.remove(node)
        done.add(node)
        result.append(node)
    for root in roots:
        visit(root)
    return result

def verify(base):
    for filename, digest in PINNED.items():
        require(sha(base / filename) == digest, "archive pin mismatch " + filename)
    for filename, dirname in [("boot-corrected.zip","boot"), ("boot-evidence.zip","evidence"), ("dp-toolkit.zip","toolkit")]:
        with zipfile.ZipFile(base/filename) as z:
            require(z.testzip() is None, "ZIP CRC " + filename)
            for info in z.infolist():
                if info.is_dir():
                    continue
                p = base/dirname/info.filename
                require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to((base/dirname).resolve()), "invalid extracted file")
                require(hashlib.sha256(z.read(info)).hexdigest()==sha(p), "extracted file mismatch " + info.filename)
    boot = base / "boot"
    for sub in ("boot", "toolkit"):
        d = base / sub
        subprocess.run(["sha256sum","-c","SHA256SUMS"], cwd=d, check=True, stdout=subprocess.DEVNULL)
    require((boot/"kernel.release").read_text().strip() == RELEASE, "producer release mismatch")
    require("kernel="+KERNEL in (boot/"source-identity.txt").read_text().splitlines(), "producer source mismatch")
    require(sha(boot/"modules.tar.zst") == "bce36c9ca3db9578b17e69aefb77510255eedc5b5f71ad048485e4e7b2bf2c5b", "module archive mismatch")
    require((boot/"kernel.config").read_bytes() == (base/"evidence/resolved.config").read_bytes(), "config mismatch")
    modroot = base/"modules/lib/modules"/RELEASE
    dep = {}
    for line in (modroot/"modules.dep").read_text().splitlines():
        key, vals = line.split(":", 1)
        require(key not in dep, "duplicate module " + key)
        dep[key] = vals.split()
    byname = {}
    for key in dep:
        byname.setdefault(pathlib.PurePosixPath(key).stem, []).append(key)
    def resolve(name):
        require(len(byname.get(name, [])) == 1, "missing/ambiguous module " + name)
        return byname[name][0]
    groups = {key: order(dep,[resolve(x) for x in names]) for key, names in GROUPS.items()}
    closure = order(dep,[resolve(x) for names in GROUPS.values() for x in names])
    require(closure.index(resolve("ubwc_config")) < closure.index(resolve("msm")), "UBWC order")
    soft = (modroot/"modules.softdep").read_text().splitlines()
    softnames = {line.split()[1] for line in soft if line.startswith("softdep ")}
    require(not softnames.intersection(pathlib.PurePosixPath(p).stem.replace("-","_") for p in closure), "closure requires softdep handling")
    entries = []
    for rel in closure:
        p = modroot/rel
        require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(modroot.resolve()), "invalid module file " + rel)
        hdr = subprocess.check_output(["readelf","-h",str(p)], text=True)
        require("AArch64" in hdr and re.search(r"Type:\s+REL",hdr), "not ARM64 module " + rel)
        info = subprocess.check_output(["readelf","-p",".modinfo",str(p)], text=True)
        vermagic = re.findall(r"\bvermagic=(.*)",info)
        require(len(vermagic)==1 and vermagic[0].split()[0]==RELEASE and "aarch64" in vermagic[0].split(), "module vermagic " + rel)
        entries.append({"path": rel, "bytes": p.stat().st_size, "sha256":sha(p), "vermagic":vermagic[0], "dependencies":dep[rel]})
    # Check every selected module and modules.dep directly against immutable compressed producer.
    wanted = {str(pathlib.PurePosixPath("lib/modules")/RELEASE/e["path"]):e["sha256"] for e in entries}
    wanted[str(pathlib.PurePosixPath("lib/modules")/RELEASE/"modules.dep")] = sha(modroot/"modules.dep")
    wanted[str(pathlib.PurePosixPath("lib/modules")/RELEASE/"modules.softdep")] = sha(modroot/"modules.softdep")
    seen = set()
    with subprocess.Popen(["zstd","-dc",str(boot/"modules.tar.zst")], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
            for member in tar:
                if member.name not in wanted:
                    continue
                require(member.isfile() and member.name not in seen, "invalid module archive member " + member.name)
                f = tar.extractfile(member)
                require(f is not None and hashlib.sha256(f.read()).hexdigest() == wanted[member.name], "module archive mismatch " + member.name)
                seen.add(member.name)
        # Drain any trailing compressor output and check process exit.
        proc.stdout.read()
        require(proc.wait() == 0, "zstd decompression failed")
    require(seen == set(wanted), "module archive closure incomplete")
    return {"schema":"oneli-dock-dependency-evidence-v1", "release":RELEASE, "kernel":KERNEL,
            "producer_artifact":17211909316,"producer_zip_sha256":PINNED["boot-corrected.zip"],
            "modules_archive_sha256":sha(boot/"modules.tar.zst"),
            "modules_dep_sha256":sha(modroot/"modules.dep"),
            "config_sha256":sha(boot/"kernel.config"),
            "groups":groups,"modules":entries,
            "note":"Dependency evidence only; module paths refer to the unchanged complete Boot producer. No runtime activation is performed."}

if __name__ == "__main__":
    result=verify(pathlib.Path(sys.argv[1]).resolve())
    pathlib.Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+"\n")
    print("RELEASE_CLOSURE_PASS", result["release"], len(result["modules"]), "ARM64 modules; UBWC before MSM")
