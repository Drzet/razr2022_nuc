#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Write a new offline adapter-off config from the known baseline Image."""
import argparse
from pathlib import Path
from check_phone_inputs import embedded_config,config_values,verify_config,need,sha,HOOK

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline-image",required=True)
    p.add_argument("--baseline-sha256",required=True)
    p.add_argument("--out",required=True)
    a=p.parse_args()
    try:
        need(sha(a.baseline_image)==a.baseline_sha256,"baseline local reference hash mismatch")
        base=embedded_config(a.baseline_image); b=config_values(base)
        need(b.get(HOOK)=="y","baseline hook is not enabled")
        candidate=base.replace(HOOK+"=y","# "+HOOK+" is not set")
        verify_config(base,candidate,{"kernel_pa_bits":int(b["CONFIG_ARM64_PA_BITS"]),
                                      "cma_alignment":2<<20})
        with Path(a.out).open("x") as f: f.write(candidate)
        print("PASS: offline config copy written; no kernel build or release.")
    except (ValueError,OSError,KeyError) as e:
        raise SystemExit("STOP: "+str(e)) from e
if __name__=="__main__": main()
