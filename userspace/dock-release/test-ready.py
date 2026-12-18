#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import hashlib
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

source = Path(__file__).with_name("dp-ready")
release = "7.3.0-rc6-dpdiag-g6ae444199945"
with TemporaryDirectory() as tmp:
    r = Path(tmp)
    (r/"bin").mkdir()
    (r/"checks").mkdir()
    shutil.copy2(source,r/"bin/dp-ready")
    (r/"proc").mkdir()
    rp=r/"sys/class/remoteproc/remoteproc7";rp.mkdir(parents=True)
    (r/"release").write_text(release+"\n")
    moddir=r/"lib/modules"/release;moddir.mkdir(parents=True)
    (moddir/"sample.ko").write_bytes(b"fixture")
    h=hashlib.sha256(b"fixture").hexdigest()
    (r/"checks/modules.sha256").write_text(h+"  sample.ko\n")
    def check(code, marker):
        p=subprocess.run(["sh",str(r/"bin/dp-ready"),"--fixture",str(r)],capture_output=True,text=True)
        assert p.returncode==code and marker in p.stdout, (p.returncode,p.stdout,p.stderr)
    check(5,"ADSP_STATE_UNAVAILABLE")
    (rp/"firmware").write_text("adsp.mdt\n")
    (rp/"state").write_text("offline\n")
    check(5,"ADSP_NOT_RUNNING")
    (rp/"state").write_text("running\n")
    check(0,"ADSP_RUNNING_SOURCE_UNVERIFIED")
    (moddir/"sample.ko").write_bytes(b"corrupt")
    check(4,"MODULE_TREE_INVALID")
    (moddir/"sample.ko").unlink()
    check(4,"MODULE_TREE_INVALID")
    (r/"release").write_text("wrong\n")
    check(3,"RELEASE_MISMATCH")
    print("READINESS_FIXTURES_PASS missing/offline/running ADSP, corrupt/missing module, wrong release")
