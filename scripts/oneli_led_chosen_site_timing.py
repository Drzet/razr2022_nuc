#!/usr/bin/env python3
"""Pure offline comparison against two provisional timing hypotheses.

No host observation or device access. No calibrated or direct site claim.
"""
import argparse
import json

LABELS=("observation failure/non-CHOSEN","CHOSEN structure","property whitelist",
        "mmi,bootconfig","bootargs string shape","bootargs token syntax",
        "forbidden bootargs prefix","linux,stdout-path present","stock console",
        "template console","KASLR width","RNG length","initrd endpoint shape",
        "initrd range/order","kernel/initrd placement window","release/uname failure")
ASSUMPTIONS={
    "historical_reporting_control":22515,
    "conditional_grouped_slot8_first_restart":22692,
}
def classify(ms,overhead):
    if type(ms) is not int or ms<0:raise ValueError("nonnegative integer milliseconds")
    hits=[]
    for slot,label in enumerate(LABELS):
        delay=15000+26000*slot
        for phase,shift in (("normal",0),("nominal_retry",15000)):
            center=delay+overhead+shift
            if abs(ms-center)<=5000:
                hits.append(dict(slot=slot,site=slot if 1<=slot<=14 else None,label=label,
                                 phase=phase,center_ms=center,residual_ms=ms-center))
    if len(hits)!=1:return dict(match="no_match" if not hits else "ambiguous",site=None)
    hit=hits[0]
    if hit["phase"]=="nominal_retry":
        hit.update(match="retry_window_inconclusive",site=None)
    elif hit["site"] is None:
        hit.update(match="non_site_window")
    else:hit.update(match="conditional_normal_site_window")
    return hit
def compare(ms,clean):
    if type(ms) is not int or ms<0:raise ValueError("nonnegative integer milliseconds")
    if clean is not True:
        return dict(elapsed_ms=ms,status="invalid_observation",calibrated=False,site=None)
    rows={k:classify(ms,o) for k,o in ASSUMPTIONS.items()}
    a,b=rows.values()
    same=all(a.get(k)==b.get(k) for k in ("match","slot","site"))
    return dict(elapsed_ms=ms,status="provisional_only",calibrated=False,
                direct_site_read=False,assumptions_ms=ASSUMPTIONS,comparisons=rows,
                agreement=same,site=None)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--elapsed-ms",type=int,required=True)
    p.add_argument("--verified-clean-endpoints",action="store_true",
                   help="Attest the exact-image single same-port departure/stock return with no observation gap or intervention; not proof of restart cause.")
    a=p.parse_args()
    try:print(json.dumps(compare(a.elapsed_ms,a.verified_clean_endpoints),sort_keys=True))
    except ValueError as e:p.error(str(e))
if __name__=="__main__":main()
