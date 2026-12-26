# SPDX-License-Identifier: GPL-2.0-only
"""stock-facts.py ETC_FOLDER > facts.json      stock-facts.py --say facts.json

From Motorola's mixer files only what matters here: for each sound path the amplifiers it switches on, and
for each recording path the microphone inputs it takes. Decides only if all files agree.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

AMP = re.compile(r"(Spkr\w*) SWR DAC_Port Switch")
MUX = re.compile(r"(TX|VA) DMIC MUX(\d)")
DEC = re.compile(r"(TX|VA)_AIF\d_CAP Mixer DEC(\d)")


def flat(paths, name, seen=()):
    out = {}
    for e in paths.get(name, ()):
        if e.tag == "ctl":
            out[e.get("name")] = e.get("value")
        elif e.tag == "path" and e.get("name") not in (*seen, name):
            out.update(flat(paths, e.get("name"), (*seen, name)))
    return out


def one(file):
    root = ET.parse(file).getroot()
    paths = {p.get("name"): list(p) for p in root.findall("path")}
    amps, mics = {}, {}
    for name in paths:
        c = flat(paths, name)
        a = sorted({m[1] for k, v in c.items() if (m := AMP.fullmatch(k)) and v == "1"})
        used = {(m[1], m[2]) for k, v in c.items() if (m := DEC.fullmatch(k)) and v == "1"}
        d = {(m[1], m[2]): v for k, v in c.items() if (m := MUX.fullmatch(k))}
        i = sorted({v for k, v in d.items() if v.startswith("DMIC") and (k in used or not used)})
        if a:
            amps[name] = a
        if i:
            mics[name] = i
    ear = set(amps.get("handset", ()))
    speaker = set(amps.get("speaker-mono", ())) or set(amps.get("speaker", ()))
    rest = speaker | set(amps.get("speaker", ()))
    rest -= ear
    decided = len(ear) == 1 and len(rest) == 1
    return {"earpiece": min(ear) if decided else None, "loudspeaker": min(rest) if decided else None,
            "amplifiers_by_path": amps, "microphones_by_path": mics, "microphones": sorted({x for v in mics.values() for x in v})}


def main(a):
    if len(a) == 2 and a[0] == "--say":
        j = json.load(open(a[1]))
        print(f"mixer files read: {len(j['files'])}")
        for k in ("earpiece", "loudspeaker"):
            print(f"  {k:12s} {j[k] or 'NOT DECIDED, no tone may be played on the strength of this'}")
        print(f"  microphones  {' '.join(j['microphones']) or 'none named'}")
        for p in ("handset", "speaker", "speaker-mono", "speaker-mono-2"):
            for f, v in j["files"].items():
                if p in v["amplifiers_by_path"]:
                    print(f"  path {p:15s} {' '.join(v['amplifiers_by_path'][p]):22s} {f}")
        return
    if len(a) != 1:
        sys.exit(__doc__)
    etc = Path(a[0])
    files = {str(p.relative_to(etc)): one(p) for p in sorted(etc.rglob("mixer_paths*.xml"))}
    files = {k: v for k, v in files.items() if v["amplifiers_by_path"] or v["microphones"]}
    if not files:
        sys.exit("STOP: no mixer file with digital amplifiers or microphones")
    same = lambda k: next(iter(s)) if len(s := {v[k] for v in files.values()}) == 1 else None  # noqa: E731
    print(json.dumps({"earpiece": same("earpiece"), "loudspeaker": same("loudspeaker"),
                      "microphones": sorted({x for v in files.values() for x in v["microphones"]}), "files": files}, indent=1))


main(sys.argv[1:])
