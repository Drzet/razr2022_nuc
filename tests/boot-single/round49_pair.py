#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Round 49: compose one nonbootable serialized pair and check USB ownership.

No kernel, firmware, device, deployable output, or runtime UDC inference.
Keep the accepted R48 helpers unchanged; consume the actual composed bytes
using USB's exact accepted predicate and its exact parser prefix.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile

import round48_pair as r48

USB_SHA = "d2e14ae5f106d061202c5df2a8b4a9ee689a54a1dbf30f0296b0e38d9572c29c"
USB_REF = "6e0bf288420a49d8fc9f96488dae34538520f342"
PARSER_REF = "c35c4249bdd6b6353446f12505a4d2c7e693a5a8"
MK_REF = "a64ae44a1b04346271632e3779799f3a17dc3d9a"
COORD = "85b44173b1e23281aa18240953bd3296fdda34ca"
KERNEL = "87a3382fb72119e68536469e615ea9bc8d94f3e0"

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def usb_module(path):
    need(sha(path.read_bytes()) == USB_SHA, "wrong USB predicate source")
    spec = importlib.util.spec_from_file_location("round48_usb", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def input_report(path):
    raw = path.read_bytes()
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
         == r48.REPORT_BLOB, "PVT3 report Git blob")
    return json.loads(raw)

def inputs(a, tmp):
    if a.kernel_zip is not None:
        need(a.tools_zip is not None and a.fdtoverlay is None,
             "archive input pair required")
        return r48.load_inputs(a.kernel_zip,a.tools_zip,a.report,tmp)
    need(a.tools_zip is None and a.fdtoverlay is not None,
         "extracted input pair required")
    raw = a.dtb.read_bytes()
    need(len(raw)==108326 and sha(raw)==r48.DTB, "exact diagnostic DTB")
    binary = a.fdtoverlay.read_bytes()
    need(sha(binary)==r48.TOOL, "pinned fdtoverlay identity")
    exe = tmp/"fdtoverlay"
    exe.write_bytes(binary)
    exe.chmod(0o700)
    return raw,exe,input_report(a.report)

def pinctrl_projection(original, usb, api):
    # The only R49 delta: new child under the correct GPIO controller,
    # and two consumer properties. Existing reset GPIO cells are unchanged.
    base = r48.build_base(original)
    nodes = api["parse_fdt"](r48.make_fdt(base))
    ptn = nodes[usb.PTN]
    need(usb.STATE not in nodes and "pinctrl-0" not in ptn.props and
         "pinctrl-names" not in ptn.props, "unexpected prior pad state")
    used = set()
    for node in nodes.values():
        for key in ("phandle","linux,phandle"):
            if key in node.props:
                words=api["u32"](node.props[key])
                need(len(words)==1 and words[0] not in (0,0xffffffff),"bad original phandle")
                used.add(words[0])
    ph = max(used)+1
    need(ph < 0xffffffff and ph not in used, "no fresh state phandle")
    base[usb.STATE] = usb.state_props(ph)
    base[usb.PTN].update({"pinctrl-names":b"default\0","pinctrl-0":usb.cells(ph)})
    return base,ph

def exact_delta(original, corrected, usb, ph):
    reference = r48.build_base(original)
    need(set(corrected)-set(reference)=={usb.STATE} and not set(reference)-set(corrected),
         "unrelated nodes changed")
    for path, props in reference.items():
        expected = dict(props)
        if path == usb.PTN:
            expected.update({"pinctrl-names":b"default\0","pinctrl-0":usb.cells(ph)})
        need(corrected[path]==expected, "unrelated property changed: "+path)
    need(corrected[usb.STATE]==usb.state_props(ph), "pad state differs")
    need(corrected[usb.PTN]["reset-gpios"]==original[usb.PTN]["reset-gpios"],
         "reset ownership changed")
    return reference

def integrated(base, table, report, tool, tmp, usb, api, expected):
    vendor = r48.vendor_fixture(r48.make_fdt(base))
    # Original R48 serialized bounds, selection, provenance, coverage and
    # whole-graph comparisons are unchanged. Expected is fixed for the
    # positive case; negative USB fixtures explicitly supply the injected
    # graph as oracle so that USB, rather than a graph-delta gate, rejects.
    evidence = r48.pair(vendor,table,expected,report,tool,tmp)
    raw = (tmp/"composed.dtb").read_bytes()
    need(sha(raw)==evidence["composed_sha256"], "composed artifact identity")
    r48.strict_fdt(raw)
    nodes = api["parse_fdt"](raw)
    state = usb.check(nodes,api)
    need(state==usb.STATE, "wrong selected reset state")
    return evidence,nodes

def main():
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--kernel-zip",type=Path)
    source.add_argument("--dtb",type=Path)
    for k in ("tools-zip","fdtoverlay"):
        p.add_argument("--"+k,type=Path)
    for k in ("report","mkdtboimg","usb-test","usb-parser"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    usb=usb_module(a.usb_test.resolve())
    api=usb.load_parser(a.usb_parser)
    need(usb.MARKERS == {r48.BASE_KEY:r48.BASE_MARK,r48.OVERLAY_KEY:r48.OVERLAY_MARK},
         "frozen marker contract mismatch")
    cases=[]
    def record(label,outcome,reason=None):
        d={"name":label,"outcome":outcome}
        if reason is not None:d["reason"]=reason
        cases.append(d)
    def reject(label,reason,action):
        try:
            action()
        except ValueError as exc:
            need(reason in str(exc),label+": expected "+reason+", got "+str(exc))
        else:
            raise AssertionError("unexpected acceptance: "+label)
        record(label,"expected-rejection",reason)
    with tempfile.TemporaryDirectory(prefix="round49-host-only-") as name:
        tmp=Path(name)
        original,tool,report=inputs(a,tmp)
        orig=r48.projection(original)
        corrected,ph=pinctrl_projection(orig,usb,api)
        reference=exact_delta(orig,corrected,usb,ph)
        table=r48.create_table(a.mkdtboimg.resolve(),tmp,[r48.make_fdt(r48.overlay_nodes())])
        def go(base=corrected,dt_table=table,expected=corrected):
            return integrated(base,dt_table,report,tool,tmp,usb,api,expected)
        result,nodes=go()
        record("serialized-pair-usb-ownership","pass")
        need(go()[0]==result,"nondeterministic readback")
        record("deterministic-repeat","pass")
        # Same unmodified R48 projected base, now composed through the
        # serialized pair and checked by the actual USB predicate.
        reject("round48-base-gap","missing reset pinctrl",
               lambda:go(base=reference,expected=reference))
        def usb_bad(label,path,key,value,reason):
            mutated=copy.deepcopy(corrected)
            if value is None:del mutated[path][key]
            else:mutated[path][key]=value
            reject(label,reason,lambda:go(base=mutated,expected=mutated))
        pm=api["onecell"](nodes[usb.PMIC],"phandle")
        tlmm=api["onecell"](nodes[usb.TLMM],"phandle")
        usb_bad("missing-pin-link",usb.PTN,"pinctrl-0",None,"missing reset pinctrl")
        usb_bad("wrong-reset-provider",usb.PTN,"reset-gpios",usb.cells(tlmm,7,1),"wrong reset provider")
        usb_bad("wrong-pinctrl-owner",usb.PTN,"pinctrl-0",usb.cells(tlmm),"wrong pinctrl provider")
        usb_bad("wrong-reset-polarity",usb.PTN,"reset-gpios",usb.cells(pm,7,0),"wrong reset polarity")
        usb_bad("disabled-provider",usb.PMIC,"status",b"disabled\0","inactive/missing "+usb.PMIC)
        usb_bad("disabled-pin-state",usb.STATE,"status",b"disabled\0","disabled reset pinctrl")
        usb_bad("forced-reset-level",usb.STATE,"output-high",b"","unexpected reset pad property/child")
        usb_bad("wrong-hs-link",usb.HS,"phys",usb.cells(api["onecell"](nodes[usb.HS],"phandle")),"wrong link phys "+usb.HS)
        for label,path,props,reason in (
            ("competing-gpio-owner","/round49-gpio",{"reset-gpios":usb.cells(pm,7,1)},"conflicting GPIO consumer"),
            ("competing-pinctrl-owner","/round49-pinctrl",{"pinctrl-0":usb.cells(ph)},"conflicting pinctrl consumer"),
            ("competing-gpio-hog",usb.PMIC+"/round49-hog",{"gpio-hog":b"","gpios":usb.cells(7,0),"output-high":b""},"conflicting GPIO hog")):
            b=copy.deepcopy(corrected);b[path]=props
            reject(label,reason,lambda:go(base=b,expected=b))
        for path in r48.MISSING:
            b=copy.deepcopy(corrected);del b[path]
            reject("lost-exclusion-"+path.rsplit("/",1)[1],"missing/altered exclusion",
                   lambda:go(base=b))
        o=r48.overlay_nodes(board=(69,45488))
        wrong=r48.create_table(a.mkdtboimg.resolve(),tmp,[r48.make_fdt(o)])
        reject("crossed-board-overlay","overlay selection not unique",lambda:go(dt_table=wrong))
        o=r48.overlay_nodes()
        o["/fragment@0/__overlay__"][r48.OVERLAY_KEY]=r48.BASE_MARK
        wrong=r48.create_table(a.mkdtboimg.resolve(),tmp,[r48.make_fdt(o)])
        reject("crossed-marker-overlay","overlay marker provenance",lambda:go(dt_table=wrong))
        b=copy.deepcopy(corrected);b["/"][r48.BASE_KEY]=r48.OVERLAY_MARK
        reject("crossed-base-marker","base marker provenance",lambda:go(base=b))
        b=copy.deepcopy(corrected);b[usb.DWC]["round49,unrelated"]=b"changed\0"
        reject("unrelated-graph-change","base graph changed beyond planned delta",lambda:go(base=b))
        # Restore the positive pair before publishing fields. Static identity
        # comes only from the actual composed tree, not the loose projection.
        again,nodes=go()
        need(again==result and sha(original)==r48.DTB,"original/result changed")
        record("original-and-positive-result-preserved","pass")
        ptn=nodes[usb.PTN]
        controller=nodes[usb.DWC]
        state=nodes[usb.STATE]
        need(len([n for n in nodes.values() if n.path==usb.DWC])==1,"controller identity")
        summary={
            "scope":"host-only serialized synthetic pair; not OEM selection or runtime",
            "inputs":{"coordinator":COORD,"kernel_comparison":KERNEL,"dtb_sha256":r48.DTB,
                      "usb_ref":USB_REF,"usb_test_sha256":USB_SHA,"usb_parser_ref":PARSER_REF,
                      "usb_parser_prefix_sha256":usb.PARSER_PREFIX,"pvt3_git_blob":r48.REPORT_BLOB,
                      "mkdtboimg_ref":MK_REF,"mkdtboimg_sha256":sha(a.mkdtboimg.read_bytes()),
                      "fdtoverlay_sha256":r48.TOOL},
            "serialized":result,
            "markers":{k:{"bytes_hex":nodes["/"].props[k].hex(),"bytes":len(nodes["/"].props[k])}
                       for k in usb.MARKERS},
            "usb":{"controller_path":controller.path,
                   "controller_compatible_hex":controller.props["compatible"].hex(),
                   "controller_dr_mode_hex":controller.props["dr_mode"].hex(),
                   "hs_phy_path":usb.HS,"repeater_path":ptn.path,
                   "reset_provider_path":usb.PMIC,"reset_state_path":state.path,
                   "reset_gpios_cells":api["u32"](ptn.props["reset-gpios"]),
                   "pinctrl_0_cells":api["u32"](ptn.props["pinctrl-0"]),
                   "state_properties_hex":{k:v.hex() for k,v in sorted(state.props.items())},
                   "reset_owner_path":ptn.path,"driver_active_low":True},
            "runtime":{"kernel_release":None,"udc":None,"driver_binding":None,
                       "acm":None,"pmic_selection":None,"overlay_selection":None,
                       "ram":None,"firmware_reservations":"unresolved"},
            "tests":{"passed":len(cases),"cases":cases},
            "deployable_images":False}
    print(json.dumps(summary,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
