#!/usr/bin/env python3
"""Verify qualified Oneli component bytes, never boot, mount or execute them.

Produces a data-only inventory. No PID1, login, firmware, carrier or activation
policy; not an initramfs or boot image.
"""
import argparse
import hashlib
import io
import json
import pathlib
import re
import stat
import struct
import subprocess
import tarfile
import zipfile

RELEASE = "7.3.0-rc6-dpdiag-g6ae444199945"
KERNEL = "6ae444199945eae07c5e3dccec9b9e6ed33e8dd1"
PRODUCER = 17211909316
PREFIX = "lib/modules/" + RELEASE + "/"
DIGESTS = {
    "producer": "86dbcdd3b1e024eed86277475fd37ae1b27924c9cd4112575fc51a669033f4bc",
    "diagnostics": "7871e4316ddf9afa93e7380edc483914819cb338865a4199669575342354b141",
    "stage": "759436fa8f4fd98a679f7430b82bc3dac3e585bf6aafc6e53bc0d5444c56cf22",
}
def check(pred, error):
    if not pred:
        raise ValueError(error)
def sha(data):
    return hashlib.sha256(data).hexdigest()
def path_ok(name):
    p = pathlib.PurePosixPath(name)
    check(name == p.as_posix() and not p.is_absolute() and p.parts and
          ".." not in p.parts and "\\" not in name and name != ".", "unsafe path")
    return name
def zip_data(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    names = [path_ok(x.filename) for x in z.infolist()]
    check(len(names) == len(set(names)), "duplicate ZIP member")
    for i in z.infolist():
        check(not i.is_dir() and stat.S_IFMT(i.external_attr >> 16) in
              (0, stat.S_IFREG), "unexpected ZIP member type")
    check(z.testzip() is None, "ZIP CRC failure")
    return z
def entries(items):
    result = {}
    for item in items:
        key = path_ok(item["path"])
        check(key not in result, "duplicate manifest path")
        result[key] = item
    return result
def match(data, item):
    check(len(data) == item["bytes"] and sha(data) == item["sha256"],
          "manifest mismatch: " + item["path"])
def check_id(m):
    check(m["release"] == RELEASE and m["kernel"] == KERNEL, "wrong identity")
def listed_sums(z, manifest, historical=()):
    pairs = {}
    for line in z.read(manifest).decode().splitlines():
        digest, name = line.split("  ", 1)
        name = path_ok(name.removeprefix("./"))
        check(name not in pairs and re.fullmatch("[0-9a-f]{64}", digest), "bad SHA256SUMS")
        check(sha(z.read(name)) == digest, "checksum mismatch: " + name)
        pairs[name] = digest
    check(set(z.namelist()) == set(pairs) | {manifest} | set(historical), "unlisted checksum member")
    return pairs
def verify(producer, diagnostics, stage):
    for label, payload in (("producer", producer), ("diagnostics", diagnostics), ("stage", stage)):
        check(sha(payload) == DIGESTS[label], "wrong " + label + " archive digest")
    with zip_data(producer) as p, zip_data(diagnostics) as d, zip_data(stage) as s:
        ps = listed_sums(p, "SHA256SUMS")
        ds = listed_sums(d, "SHA256SUMS", ("evidence/SHA256SUMS",))
        # Original toolkit checksum list is historical evidence, not a manifest
        # of this diagnostic ZIP. Its bytes are bound by the pinned ZIP digest.
        ds["evidence/SHA256SUMS"] = sha(d.read("evidence/SHA256SUMS"))
        check(len(ps) == 11 and p.read("kernel.release").decode().strip() == RELEASE, "producer release")
        check("kernel=" + KERNEL in p.read("source-identity.txt").decode().splitlines(), "producer kernel")
        check(s.read("accepted-diagnostics.zip") == diagnostics, "nested diagnostics differs")
        sm = json.loads(s.read("archive-manifest.json")); check_id(sm)
        check(sm["boot_producer"] == PRODUCER, "archive producer")
        stage_members = entries(sm["members"])
        check(set(s.namelist()) == set(stage_members) | {"archive-manifest.json"}, "stage membership")
        for name,item in stage_members.items():
            match(s.read(name), item)
        mm = json.loads(s.read("staged/module-stage-manifest.json")); check_id(mm)
        check(mm["producer_modules_sha256"] == ps["modules.tar.zst"], "module archive provenance")
        modules = entries(mm["files"])
        check(len(modules) == 1185 and all(x.startswith(PREFIX) for x in modules), "module stage scope")
        actual_stage = {n.removeprefix("staged/") for n in s.namelist() if n.startswith("staged/" + PREFIX)}
        check(actual_stage == set(modules), "module stage missing/extra file")
        for path,item in modules.items(): match(s.read("staged/" + path), item)
        # Compare every staged regular file to the original producer, without
        # extracting archive paths or opening devices.
        raw = subprocess.run(["zstd", "-dqc"], input=p.read("modules.tar.zst"), capture_output=True, check=True).stdout
        original = set()
        excluded = []
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as t:
            for info in t:
                name = path_ok(info.name)
                if info.isdir(): continue
                if info.issym() and name == PREFIX + "build":
                    excluded.append(name); continue
                check(info.isfile() and name in modules and name not in original, "unexpected producer member")
                data = t.extractfile(info).read()
                check(data == s.read("staged/" + name), "module producer byte mismatch: " + name)
                original.add(name)
        check(original == set(modules) and excluded == [PREFIX + "build"], "producer tree coverage")
        ko_count = 0
        for name in sorted(original):
            if not name.endswith(".ko"): continue
            data = s.read("staged/" + name)
            check(data[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", data, 16) == (1,183), "invalid ARM64 module")
            check(b"vermagic=" + RELEASE.encode() + b" " in data, "module release mismatch")
            ko_count += 1
        check(ko_count == 1172, "module count")
        dm = json.loads(d.read("manifest.json")); check_id(dm)
        check(dm["producer_artifact"] == PRODUCER and dm["producer_zip_sha256"] == DIGESTS["producer"], "diagnostic identity")
        closure_bytes = d.read("evidence/module-closure.json")
        check(closure_bytes == s.read("source/module-closure.json"), "closure differs")
        cm = json.loads(closure_bytes); check_id(cm)
        check(cm["modules_archive_sha256"] == ps["modules.tar.zst"], "closure archive mismatch")
        depdata = s.read("staged/" + PREFIX + "modules.dep")
        check(sha(depdata) == cm["modules_dep_sha256"], "dependency index digest")
        dependency = {}
        for line in depdata.decode().splitlines():
            path, deps = line.split(":",1)
            check(PREFIX + path in modules and path not in dependency, "invalid module index member")
            dependency[path] = deps.split()
        check(len(dependency) == ko_count, "dependency index count")
        closure = entries(cm["modules"])
        check(len(closure) == 50, "closure count")
        for path, item in closure.items():
            match(s.read("staged/" + PREFIX + path), item)
            check(dependency[path] == item["dependencies"] and all(dep in closure for dep in dependency[path]), "dependency mismatch/missing closure")
        members = entries(dm["entries"])
        check(len(members) == 14, "overlay count")
        tools = {}
        seen = set()
        with tarfile.open(fileobj=io.BytesIO(d.read("dock-overlay.tar")),mode="r:") as t:
            for info in t:
                name = path_ok(info.name)
                check(name == "opt" or name == "opt/oneli-dp" or name.startswith("opt/oneli-dp/"), "unexpected overlay path")
                check(name in members and name not in seen, "overlay membership")
                item = members[name]
                check(info.uid == item["uid"] == 0 and info.gid == item["gid"] == 0 and info.mode == int(item["mode"],8), "overlay metadata")
                if info.isdir(): check(item.get("type") == "directory", "overlay directory")
                else:
                    check(info.isfile() and item.get("type") != "directory", "overlay file type")
                    data = t.extractfile(info).read()
                    match(data,item)
                    tools[name] = data
                seen.add(name)
        check(seen == set(members) and len(tools) == 9, "overlay coverage")
        checks = {}
        for line in tools["opt/oneli-dp/checks/modules.sha256"].decode().splitlines():
            digest, name = line.split("  ", 1)
            name = path_ok(name)
            check(name not in checks and PREFIX + name in modules, "invalid diagnostic checksum entry")
            check(sha(s.read("staged/" + PREFIX + name)) == digest, "diagnostic module checksum mismatch")
            checks[name] = digest
        check(set(checks) == set(closure) | {"modules.dep"}, "diagnostic checksum coverage")
        inventory = {
            "release": RELEASE, "kernel": KERNEL, "producer_artifact": PRODUCER,
            "input_sha256": DIGESTS, "producer_members": ps, "diagnostic_checksums": ds,
            "stage_archive_members": len(stage_members), "module_regular_files": len(modules),
            "arm64_modules": ko_count, "closure_members": len(closure), "overlay_members": len(seen),
            "overlay_regular_files": len(tools),
            "status": "OFFLINE_COMPONENT_INTEGRITY_PASS",
            "scope": "Data inventory only; no init, authentication, firmware, boot carrier, or runtime acceptance."
        }
        return inventory
def main():
    a = argparse.ArgumentParser(description=__doc__)
    for key in ("producer","diagnostics","stage","report"):
        a.add_argument(key, type=pathlib.Path)
    x = a.parse_args()
    result = verify(x.producer.read_bytes(),x.diagnostics.read_bytes(),x.stage.read_bytes())
    x.report.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(result["status"], result["module_regular_files"], result["arm64_modules"], result["closure_members"], result["overlay_members"])
if __name__ == "__main__":
    main()
