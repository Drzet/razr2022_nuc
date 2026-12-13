#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Round 48 host-only serialized differential. No deployable images.

Uses the accepted *DTB only*, a deliberately non-bootable ramdisk sentinel,
the existing v4 inspector, R39/41 FDT fixture serializer, R9 metadata
predicates, pinned AOSP-derived mkdtboimg and retained fdtoverlay.
All generated blobs are in memory or a disposable temporary directory.
The selection predicate is a conservative reference-fixture check, NOT ABL.
"""
import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import oneli_boot_v4_layout as layout
from native_run import make_fdt, cells, num, string
from run import dt

selection = runpy.run_path(str(ROOT / "tests/scripts/test-oneli-dt-selection-compat.py"))
KZIP = "a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279"
TZIP = "f3de63821f1cfea68906990ed92c44e6227bb352565cd30ded077d88da349d1d"
DTB = "a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2"
TOOL = "9b10d3ee6dd1724951b4aad1ecb78d4bd1a1b1fba07dfae0fe4fb70fff4218e6"
REPORT_BLOB = "daf106300b923a55f9d7c03cde0af7c2508e44c1"
BASE_KEY, OVERLAY_KEY = "oneli,native-base", "oneli,native-overlay"
BASE_MARK, OVERLAY_MARK = b"round47-native-base-v1\0", b"round47-pvt-c000-v1\0"
MSM, BOARD = "qcom,msm-id", "qcom,board-id"
BASE_ID, PVT_ID = (530, 65536), (69, 49152)
PVT_MSM = (531, 65536, 540, 65536, 530, 65536)
COMPAT = b"motorola,oneli\0qcom,sm8475\0"
RM = "/reserved-memory"
MISSING = {
    RM+"/splash_region": (0xb8000000, 0x2b00000, False),
    RM+"/mmi_annotate_mem_region": (0xadfff000, 0x1000, True),
    RM+"/ramoops_mem": (0xae000000, 0x60000, True),
}
# Explicitly a test sentinel, NOT a valid ramdisk. There is no boot Image.
RAM = b"ROUND48-INVALID-RAMDISK-HOST-ONLY\0"
PAGE = layout.PAGE
# AOSP version 0, explicit 4096-byte fixture page metadata; not a claim
# about the live Motorola table's version/page preference.
TABLE_PAGE = 4096
MAX_FIXTURE = 2 << 20

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def verified_zip(path, digest):
    raw = path.read_bytes()
    need(sha(raw) == digest, "artifact hash mismatch")
    z = zipfile.ZipFile(io.BytesIO(raw))
    need(len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None,
         "artifact CRC/duplicate member")
    return z

def load_inputs(kpath, tpath, report, tmp):
    with verified_zip(kpath, KZIP) as k:
        raw = k.read("release/sm8475-motorola-oneli.dtb")
    need(len(raw) == 108326 and sha(raw) == DTB, "exact diagnostic DTB")
    with verified_zip(tpath, TZIP) as t:
        bundle = t.read("oneli-firmware-check.pyz")
    with zipfile.ZipFile(io.BytesIO(bundle)) as z:
        need(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())),
             "tool bundle CRC/duplicate")
        tool = z.read("dtc/fdtoverlay")
        man = json.loads(z.read("manifest.json"))
        need(man["dtc"] == "2d10aa2afe35527728db30b35ec491ecb6959e5c" and
             man["sha256"]["dtc/fdtoverlay"] == TOOL and sha(tool) == TOOL,
             "pinned fdtoverlay identity")
    exe = tmp/"fdtoverlay"
    exe.write_bytes(tool)
    exe.chmod(0o700)
    evidence = report.read_bytes()
    need(hashlib.sha1(b"blob "+str(len(evidence)).encode()+b"\0"+evidence).hexdigest()
         == REPORT_BLOB, "PVT3 report Git blob")
    return raw, exe, json.loads(evidence)

def strict_fdt(raw):
    """Bounded preflight for duplicate properties/nodes, which the reused
    parser's dict projection would otherwise silently collapse."""
    need(40 <= len(raw) <= MAX_FIXTURE, "FDT size")
    magic, total, so, st, ro, ver, last, _, sl, sz = struct.unpack_from(">10I", raw)
    need(magic == 0xd00dfeed and total == len(raw) and ver == 17 and last == 16,
         "FDT header")
    need(ro >= 40 and ro % 8 == 0 and so % 4 == 0 and
         ro+16 <= so <= so+sz <= st <= st+sl <= total, "FDT section bounds")
    # Accepted comparison DTB and synthetic fixtures have no header reserves.
    # Do not silently drop nonempty header reserves or infer a live map.
    need(raw[ro:ro+16] == bytes(16), "unexpected header reservation")
    strings = raw[st:st+sl]
    pos, end, stack, paths = so, so+sz, [], set()
    seen_end = False
    while pos+4 <= end:
        op = struct.unpack_from(">I", raw, pos)[0]
        pos += 4
        if op == 1:
            stop = raw.find(b"\0", pos, end)
            need(stop >= pos, "FDT node name bounds")
            name = raw[pos:stop].decode("ascii")
            need((not stack and name == "" and not paths) or
                 (stack and name and "/" not in name), "FDT node shape")
            path = stack[-1][0].rstrip("/")+"/"+name if stack else "/"
            need(path not in paths, "duplicate FDT node")
            paths.add(path)
            stack.append((path, set()))
            pos = layout.align(stop+1, 4)
        elif op == 3:
            need(stack and pos+8 <= end, "FDT property header")
            size, offset = struct.unpack_from(">II", raw, pos)
            pos += 8
            stop = strings.find(b"\0", offset)
            need(0 <= offset < len(strings) and stop >= offset and
                 pos+size <= end, "FDT property bounds")
            key = strings[offset:stop].decode("ascii")
            need(key not in stack[-1][1], "duplicate FDT property: "+key)
            stack[-1][1].add(key)
            pos = layout.align(pos+size, 4)
        elif op == 2:
            need(stack, "FDT end node")
            stack.pop()
        elif op == 4:
            pass
        elif op == 9:
            need(not stack and paths and pos == end, "FDT terminal bounds")
            seen_end = True
            break
        else:
            raise ValueError("FDT token")
    need(seen_end, "missing FDT end")
    return dt["parse_fdt"](raw)

def projection(raw):
    return {p: dict(n.props) for p,n in strict_fdt(raw).items()}

def build_base(original):
    out = copy.deepcopy(original)
    root = out["/"]
    need(not any(k in root for k in (BASE_KEY, OVERLAY_KEY, MSM, BOARD, "qcom,pmic-id")),
         "baseline unexpected marker/selector")
    root.update({BASE_KEY: BASE_MARK, MSM: cells(*BASE_ID), BOARD: cells(0,0)})
    for path, (start,size,nomap) in MISSING.items():
        need(path not in out, "baseline unexpected exclusion")
        out[path] = {"reg":num(start,size)}
        if nomap:
            out[path]["no-map"] = b""
    return out

def overlay_nodes(board=PVT_ID, msm=PVT_MSM):
    return {"/": {MSM:cells(*msm), BOARD:cells(*board)},
            "/fragment@0":{"target-path":b"/\0"},
            "/fragment@0/__overlay__":{OVERLAY_KEY:OVERLAY_MARK}}

def vendor_fixture(fdt):
    # Reuse v4 constants/padding from layout helper. Non-bootable, no
    # actual vendor ramdisk, no kernel, no AVB/footer, no output API.
    h = bytearray(PAGE)
    h[:8] = layout.VENDOR_MAGIC
    struct.pack_into("<5I", h, 8, 4, PAGE, 32768, 16777216, len(RAM))
    struct.pack_into("<I", h, 2076, 256)
    struct.pack_into("<IIQIIII", h, 2096, layout.VENDOR_HDR, len(fdt),
                     32505856, layout.TABLE_ENTRY, 1, layout.TABLE_ENTRY, 0)
    entry = struct.pack("<III32s16I", len(RAM),0,1,bytes(32),*([0]*16))
    return bytes(h)+b"".join(layout.padded(x,PAGE) for x in (RAM,fdt,entry))

def read_vendor(blob):
    need(len(blob) <= MAX_FIXTURE, "vendor fixture limit")
    report = layout.inspect_vendor(blob)
    need(report["page_size"] == PAGE and report["kernel_addr_raw"] == 32768
         and report["ramdisk_addr_raw"] == 16777216 and report["tags_addr_raw"] == 256
         and report["dtb_addr_raw"] == 32505856 and report["name"] == ""
         and report["cmdline"] == "", "vendor reference header fields")
    need(report["trailing_partition_padding"] == 0 and
         not any(blob[layout.VENDOR_HDR:PAGE]), "vendor trailing/header padding")
    need(report["ramdisk_table"] == [{"index":0,"bytes":len(RAM),"offset":0,
         "type":1,"name":"","board_id":[0]*16}], "vendor fixture fragment")
    parts = {s["name"]:s for s in report["sections"]}
    need(parts["ramdisk_table"]["bytes"] == 108 and parts["bootconfig"]["bytes"] == 0,
         "vendor fixture table/config")
    for s in report["sections"]:
        end = s["offset"]+s["bytes"]
        need(not any(blob[end:layout.align(end,PAGE)]), "vendor section padding")
    r = parts["vendor_ramdisk"]
    need(blob[r["offset"]:r["offset"]+r["bytes"]] == RAM, "nonbootable ramdisk sentinel")
    d = parts["dtb_region"]
    need(len(report["dtb_fdt_chunks"]) == 1 and report["dtb_unparsed_bytes"] == 0
         and report["dtb_fdt_chunks"][0]["bytes"] == d["bytes"], "one exact vendor DTB")
    return blob[d["offset"]:d["offset"]+d["bytes"]]

def create_table(tool, tmp, fdts):
    paths = []
    for i, data in enumerate(fdts):
        p = tmp/f"fixture-overlay-{i}.dtb"
        p.write_bytes(data)
        paths.append(str(p))
    out = tmp/"fixture-table.bin"
    subprocess.run([sys.executable,str(tool),"create",str(out),
                    "--version=0",f"--page_size={TABLE_PAGE}",*paths],
                   check=True,timeout=20,capture_output=True)
    return out.read_bytes()

def read_table(raw):
    # Independent strict subset of the Android v0 table, not a second
    # producer. Reuse AOSP mkdtboimg to serialize, check every byte range.
    need(32 <= len(raw) <= MAX_FIXTURE, "DT table length")
    magic,total,head,stride,count,offset,page,version = struct.unpack_from(">8I",raw)
    need(magic == 0xd7b7ab1e and total == len(raw) and
         head == stride == offset == 32 and page == TABLE_PAGE and version == 0,
         "DT table header")
    need(1 <= count <= 8 and offset+count*stride <= total, "DT table entry bounds")
    end = offset+count*stride
    entries = []
    for i in range(count):
        size,at,*ids = struct.unpack_from(">8I",raw,offset+i*stride)
        need(ids == [0]*6, "DT table IDs must remain zero")
        need(size >= 40 and at == end and at+size <= total, "DT entry payload bounds")
        payload = raw[at:at+size]
        strict_fdt(payload)
        entries.append(payload)
        end = at+size
    need(end == total, "DT table trailing bytes")
    return entries

def tuple_list(raw):
    need(raw and len(raw)%8 == 0, "selection tuple shape")
    result = list(struct.iter_unpack(">II",raw))
    need(len(result) == len(set(result)), "duplicate selection tuple")
    return result

def select(base, overlays, live=BASE_ID, board=PVT_ID):
    # Reference-only exact tuple comparison; the existing traced SoC
    # predicate also checks eligibility. No PMIC ranks or real hardware.
    b = base["/"]
    need(live is not None and board is not None, "unknown reference tuple")
    pairs = tuple_list(b.get(MSM))
    need(selection["soc_eligible"](b[MSM],live[0]) is True and live in pairs,
         "no base SoC match")
    need(tuple_list(b.get(BOARD)) == [(0,0)], "base board default mismatch")
    candidates = []
    for o in overlays:
        r = o["/"]
        pairs = tuple_list(r.get(MSM))
        boards = tuple_list(r.get(BOARD))
        if (selection["soc_eligible"](r[MSM],live[0]) is True and
                live in pairs and board in boards):
            candidates.append(o)
    need(len(candidates) == 1, "overlay selection not unique")
    return candidates[0]

def check_base(base, expected, report):
    r = base["/"]
    need(r.get(BASE_KEY) == BASE_MARK and OVERLAY_KEY not in r,
         "base marker provenance")
    need(r.get("compatible") == COMPAT and
         r.get(MSM) == cells(*BASE_ID) and r.get(BOARD) == cells(0,0)
         and not any(k in r for k in ("qcom,pmic-id","qcom,pmic-id-size")),
         "base metadata contract")
    for p,(start,size,nomap) in MISSING.items():
        props = {"reg":num(start,size)}
        if nomap:
            props["no-map"] = b""
        need(base.get(p) == props, "missing/altered exclusion: "+p)
    need(base == expected, "base graph changed beyond planned delta")
    nodes = strict_fdt(make_fdt(base))
    regions, overlaps = dt["memory_report"](nodes)
    active = [r for r in regions if r["active"]]
    need(len(active) == 42 and not overlaps, "static region count/overlap")
    # Check union, not one-node equality: XBL is intentionally split.
    def covered(a,b,nomap):
        for r in active:
            if nomap and not r["no_map"]:
                continue
            if r["start"] <= a < r["end"]:
                a = min(b,r["end"])
                if a == b:
                    return True
        return False
    fixed = [n for n in report["reserved_memory"][1:] if n["cells"].get("reg")]
    need(len(fixed) == 35 and sum(n["no_map"] for n in fixed) == 34,
         "static report counts")
    for n in fixed:
        a0,a1,s0,s1 = n["cells"]["reg"]
        a,size = (a0<<32)|a1,(s0<<32)|s1
        need(covered(a,a+size,n["no_map"]), "uncovered stock exclusion: "+n["path"])
    return len(active),len(fixed)

def check_overlay(o):
    need(BASE_KEY not in o["/"] and OVERLAY_KEY not in o["/"] and
         o.get("/fragment@0/__overlay__",{}).get(OVERLAY_KEY) == OVERLAY_MARK
         and BASE_KEY not in o.get("/fragment@0/__overlay__",{}), "overlay marker provenance")
    need(o == overlay_nodes(), "overlay contract (root metadata/path/payload)")
    
def composed(tool,tmp,base,overlay):
    b,o,d = (tmp/n for n in ("readback-base.dtb","readback-overlay.dtbo","composed.dtb"))
    b.write_bytes(base)
    o.write_bytes(overlay)
    if d.exists():
        d.unlink()
    p = subprocess.run([str(tool),"-i",str(b),"-o",str(d),str(o)],
                       capture_output=True,timeout=20)
    need(p.returncode == 0 and d.is_file(), "fdtoverlay composition")
    return d.read_bytes()

def pair(vendor,table,expected,report,tool,tmp,live=BASE_ID,board=PVT_ID):
    b = read_vendor(vendor)
    base = projection(b)
    payloads = read_table(table)
    overlays = [projection(x) for x in payloads]
    selected = select(base,overlays,live,board)
    check_base(base,expected,report)
    check_overlay(selected)
    idx = next(i for i,o in enumerate(overlays) if o is selected)
    raw = composed(tool,tmp,b,payloads[idx])
    result = projection(raw)
    want = copy.deepcopy(expected)
    want["/"][OVERLAY_KEY] = OVERLAY_MARK
    need(result.get("/",{}).get(BASE_KEY) == BASE_MARK and
         result["/"].get(OVERLAY_KEY) == OVERLAY_MARK, "composed marker identity")
    need(result == want, "unexpected merged graph/property change")
    # Compare complete typed reference edges/errors and all node properties,
    # including inherited disabled peripherals; no new phandle wiring.
    refs,errs = dt["phandle_report"](strict_fdt(b))
    newrefs,newerrs = dt["phandle_report"](strict_fdt(raw))
    canonical = lambda a: sorted(json.dumps(x,sort_keys=True) for x in a)
    need(canonical(refs)==canonical(newrefs) and sorted(errs)==sorted(newerrs),
         "phandle graph changed")
    return {"vendor_bytes":len(vendor),"table_bytes":len(table),"base_sha256":sha(b),
            "overlay_sha256":sha(payloads[idx]),"composed_sha256":sha(raw),
            "static_ranges":42,"stock_fixed_covered":35,"stock_nomap_covered":34,
            "nodes":len(result),"typed_edges":len(refs),"preexisting_reference_errors":len(errs)}

def change_u32(blob,offset,value,fmt=">I"):
    raw=bytearray(blob)
    struct.pack_into(fmt,raw,offset,value)
    return bytes(raw)

class Duplicate(dict):
    def items(self):
        return list(super().items())+[(BASE_KEY,BASE_MARK)]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("kernel-zip","tools-zip","report","mkdtboimg"):
        p.add_argument("--"+key,required=True,type=Path)
    a=p.parse_args()
    passed=[]
    with tempfile.TemporaryDirectory(prefix="round48-test-only-") as name:
        tmp=Path(name)
        original,tool,report=load_inputs(a.kernel_zip,a.tools_zip,a.report,tmp)
        orig=projection(original)
        expected=build_base(orig)
        base=make_fdt(expected)
        overlay=make_fdt(overlay_nodes())
        vendor=vendor_fixture(base)
        table=create_table(a.mkdtboimg.resolve(),tmp,[overlay])
        def good(v=vendor,t=table,**kw):
            return pair(v,t,expected,report,tool,tmp,**kw)
        result=good()
        passed.append("serialized-pair-positive")
        need(good() == result,"repeat composition differs")
        passed.append("deterministic-repeat")
        def bad(label,reason,fn):
            try:
                fn()
            except ValueError as e:
                need(reason in str(e),f"{label}: expected {reason!r}, got {e!s}")
            else:
                raise AssertionError("unexpected acceptance: "+label)
            passed.append(label)
        def bv(nodes):
            return vendor_fixture(make_fdt(nodes))
        def ot(nodes):
            return create_table(a.mkdtboimg.resolve(),tmp,[make_fdt(nodes)])
        for label,offset,value,reason in (
            ("vendor-version",8,3,"header version"),
            ("vendor-page",12,0,"page size"),
            ("vendor-dtb-bounds",2100,MAX_FIXTURE,"extends beyond image"),
            ("vendor-table-stride",2120,64,"table layout"),
            ("vendor-table-count",2116,2,"table layout")):
            bad(label,reason,lambda:good(v=change_u32(vendor,offset,value,"<I")))
        bad("vendor-truncated","extends beyond image",lambda:good(v=vendor[:-PAGE]))
        bad("vendor-extra-tail","trailing/header padding",lambda:good(v=vendor+b"x"))
        bad("vendor-two-dtbs","one exact vendor DTB",lambda:good(v=vendor_fixture(base+base)))
        for label,offset,value,reason in (
            ("table-magic",0,0,"DT table header"),
            ("table-total",4,len(table)+1,"DT table header"),
            ("table-stride",12,16,"DT table header"),
            ("table-count",16,99,"DT table entry bounds"),
            ("table-offset",20,64,"DT table header"),
            ("table-version",28,1,"DT table header"),
            ("entry-size",32,MAX_FIXTURE,"DT entry payload bounds"),
            ("entry-offset",36,32,"DT entry payload bounds"),
            ("table-id-not-root-id",40,69,"DT table IDs must remain zero"),
            ("table-rev-not-board-rev",44,49152,"DT table IDs must remain zero"),
            ("table-custom",48,1,"DT table IDs must remain zero")):
            bad(label,reason,lambda:good(t=change_u32(table,offset,value)))
        bad("table-truncated","DT table header",lambda:good(t=table[:-1]))
        bad("unknown-live-id","unknown reference tuple",lambda:good(live=None))
        bad("crossed-soc","no base SoC match",lambda:good(live=(540,65536)))
        bad("wrong-soc-revision","no base SoC match",lambda:good(live=(530,65537)))
        for other in selection["OVERLAY_BOARDS"][:3]:
            bad("wrong-board-"+str(other[1]),"overlay selection not unique",
                lambda:good(board=other))
        wrong=overlay_nodes(board=(69,45488))
        bad("wrong-overlay","overlay selection not unique",lambda:good(t=ot(wrong)))
        wrong=overlay_nodes(msm=(540,65536))
        bad("wrong-overlay-soc","overlay selection not unique",lambda:good(t=ot(wrong)))
        extra=overlay_nodes()
        extra["/"]["fixture,competitor"]=b"distinct\0"
        ambiguous=create_table(a.mkdtboimg.resolve(),tmp,[overlay,make_fdt(extra)])
        bad("ambiguous-overlay","overlay selection not unique",lambda:good(t=ambiguous))
        bad("overlapping-entries","DT entry payload bounds",
            lambda:good(t=change_u32(ambiguous,68,struct.unpack_from(">I",ambiguous,36)[0])))
        for val,label in ((None,"missing-base-msm"),(b"\0","malformed-base-msm"),
                          (cells(*BASE_ID,*BASE_ID),"duplicate-base-msm")):
            b=copy.deepcopy(expected)
            if val is None:b["/"].pop(MSM)
            else:b["/"][MSM]=val
            bad(label,"duplicate selection tuple" if label.startswith("duplicate") else "selection tuple shape",
                lambda:good(v=bv(b)))
        for path in MISSING:
            b=copy.deepcopy(expected);del b[path]
            bad("missing-"+path.rsplit("/",1)[1],"missing/altered exclusion",lambda:good(v=bv(b)))
        b=copy.deepcopy(expected);b[RM+"/splash_region"]["no-map"]=b""
        bad("changed-splash-no-map","missing/altered exclusion",lambda:good(v=bv(b)))
        b=copy.deepcopy(expected);del b[RM+"/ramoops_mem"]["no-map"]
        bad("changed-ramoops-no-map","missing/altered exclusion",lambda:good(v=bv(b)))
        for value,label in ((None,"missing"),(b"stale\0","stale"),
                            (OVERLAY_MARK,"swapped"),(BASE_MARK[:-1],"unterminated"),
                            (BASE_MARK+b"extra\0","multi-string")):
            b=copy.deepcopy(expected)
            if value is None:b["/"].pop(BASE_KEY)
            else:b["/"][BASE_KEY]=value
            bad(label+"-base-marker","base marker provenance",lambda:good(v=bv(b)))
            o=overlay_nodes()
            k=o["/fragment@0/__overlay__"]
            ov=BASE_MARK if label=="swapped" else OVERLAY_MARK[:-1] if label=="unterminated" else OVERLAY_MARK+b"extra\0" if label=="multi-string" else value
            if ov is None:k.pop(OVERLAY_KEY)
            else:k[OVERLAY_KEY]=ov
            bad(label+"-overlay-marker","overlay marker provenance",lambda:good(t=ot(o)))
        b=copy.deepcopy(expected);b["/"][OVERLAY_KEY]=OVERLAY_MARK
        bad("base-prefills-overlay-marker","base marker provenance",lambda:good(v=bv(b)))
        o=overlay_nodes();o["/fragment@0/__overlay__"][BASE_KEY]=BASE_MARK
        bad("overlay-overwrites-base-marker","overlay marker provenance",lambda:good(t=ot(o)))
        b=copy.deepcopy(expected);b["/"]=Duplicate(b["/"])
        bad("duplicate-base-marker","duplicate FDT property",lambda:good(v=bv(b)))
        # Serialize duplicate overlay marker, then patch its table payload
        # directly so the test is independent of writer acceptance rules.
        dup=overlay_nodes()
        class DupOverlay(dict):
            def items(self):return list(super().items())+[(OVERLAY_KEY,OVERLAY_MARK)]
        dup["/fragment@0/__overlay__"]=DupOverlay(dup["/fragment@0/__overlay__"])
        duplicate=make_fdt(dup)
        malformed=table[:64]+duplicate
        malformed=change_u32(change_u32(malformed,4,len(malformed)),32,len(duplicate))
        bad("duplicate-overlay-marker","duplicate FDT property",lambda:good(t=malformed))
        o=overlay_nodes();o["/fragment@0"]["target-path"]=b"/missing\0"
        bad("wrong-target-path","overlay contract",lambda:good(t=ot(o)))
        o=overlay_nodes();o["/fragment@0/__overlay__"][MSM]=cells(*PVT_MSM)
        bad("selector-leaks-into-fragment","overlay contract",lambda:good(t=ot(o)))
        b=copy.deepcopy(expected);b["/"]["qcom,pmic-id"]=cells(0)
        bad("invented-pmic-id","base metadata contract",lambda:good(v=bv(b)))
        need(not selection["exact_mask"](selection["FULL_MASK"] & ~selection["PMIC_BITS"]),
             "PMIC-free exact-mask suppression not justified")
        passed.append("pmic-free-full-match-not-proven")
        need(sha(original)==DTB,"original changed")
        passed.append("unchanged-comparison-input")
    print(json.dumps({"scope":"host-only synthetic paired container, conservative reference selection; no ABL or kernel execution",
          "result":result,"cases_passed":len(passed),"cases":passed,
          "live_pmic_match":None,"live_overlay_selection":None,"live_ram":None,
          "runtime_reservations":"unresolved, not imported or inferred",
          "ramdisk":"deliberately invalid fixture sentinel","deployable_images":False},indent=2))

if __name__ == "__main__":
    main()
