#!/usr/bin/env python3
"""Public-source and synthetic tests only; never invoke local qualification."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import qualify_oneli_indicator_private as q
import package_oneli_indicator_combined as p

def reject(fn,reason):
    try:fn()
    except ValueError as e:assert reason in str(e),(reason,str(e))
    else:raise AssertionError(reason)

def main():
    tree=Path(sys.argv[1]).resolve()
    q.clean_tree(tree)
    files=q.fixture_rewrites(tree)
    assert set(files)=={"tests/userspace/indicator-run.py","tests/userspace/indicator-test.h","tests/userspace/descriptor-test.c"}
    compile(files["tests/userspace/indicator-run.py"],"fixture-rewrite","exec")
    assert "assert(fake_ipc);++indicator_fork_calls" in files["tests/userspace/indicator-run.py"]
    assert "return 12345;" in files["tests/userspace/indicator-run.py"]
    assert "indicator_fork_calls==2&&real_child==-1" in files["tests/userspace/indicator-test.h"]
    assert "private-identity-one-fake-fork" in files["tests/userspace/descriptor-test.c"]
    key="tests/userspace/descriptor-test.c"
    assert ('"'+key+'":"'+q.sha(files[key].encode())+'"') in files["tests/userspace/indicator-run.py"]
    reject(lambda:q.replace_once("x x","x","y"),"exact fixture rewrite")
    reject(lambda:q.replace_once("x","y","z"),"exact fixture rewrite")
    with tempfile.TemporaryDirectory(prefix="synthetic-binding-text-") as tmp:
        root=Path(tmp)
        f=root/q.CONTRACT;f.parent.mkdir(parents=True)
        f.write_bytes((tree/q.CONTRACT).read_bytes())
        subprocess.run(["git","apply","--check",str(tree/q.PATCH)],cwd=root,check=True)
        subprocess.run(["git","apply",str(tree/q.PATCH)],cwd=root,check=True)
        contract=f.read_bytes()
        assert q.sha(contract)==q.ENABLED_SHA
        report=b"synthetic report, not a qualified executable"
        b=dict(p.FIXED,qualified_source_commit=q.SOURCE,qualification_handoff_commit=q.HANDOFF,
               observer_commit=q.SOURCE,contract_sha256=q.ENABLED_SHA,
               qualification_report_sha256=q.sha(report),init_bytes=123456,init_sha256="1"*64,
               descriptor_vid="0x1209",descriptor_pid="0x0001",descriptor_product=q.PRODUCT,
               descriptor_marker=q.MARKER)
        raw=json.dumps(b).encode()
        assert p.validate_binding(raw,q.sha(raw),contract,report)==b
        reject(lambda:p.validate_binding(raw,q.sha(raw),contract+b"x",report),"qualification input identity")
        f.unlink() # No enabled production text passed to a compiler.
        with patch.dict("os.environ",{"CI":"true"}):
            reject(lambda:q.qualify(tree,root,root/"out"),"private local build prohibited in CI")
        assert not (root/"out").exists()
    # Exercise the transformed derivation itself, never its compile/run path.
    # Restore all public fixture source bytes immediately after the text audit.
    originals={k:(tree/k).read_bytes() for k in (*files,q.CONTRACT)}
    try:
        for k,s in files.items():(tree/k).write_text(s)
        (tree/q.CONTRACT).write_bytes(contract)
        derived=q.load(tree,"synthetic_private_derive","tests/userspace/indicator-run.py")
        parent,transport=derived.derive()
        assert "indicator_prepare" in parent and "indicator_bound" in transport
    finally:
        for k,b in originals.items():(tree/k).write_bytes(b)
    q.clean_tree(tree)
    print("PASS exact Userspace5 pins, private patch text and binding compatibility, wrapped rewrite anchors, CI prohibition; no enabled executable built")
if __name__=="__main__":main()
