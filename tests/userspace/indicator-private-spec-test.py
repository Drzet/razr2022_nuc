#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Private combination: audit exact text patch; compile ONLY fake gate/readback.
No enabled production executable, real backend, USB, image or hardware access.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/"userspace/n1-indicator"
PATCH=ROOT/"docs/boot/evidence/indicator-private-enable.patch"
PINS={
    "contract.h":"161d576c3afa7246f56fcd5bdab1bfceebb711779d96d5876f3307a731714090",
    "init.c":"8c3506c1106228cd5bfbdd5d3046e98708a30a89733c9fdf720acd41269cd49c",
    "kernel.release":"25d6f93afc7152d0ef4c2124a7f8529157b9a067d3f22521b24507671044f739",
    "linux.h":"e427b831d9df3ed8e71637388f75318a8a2244be6afbc0dd53512016a115cdc8",
    "milestone.h":"9c4a7189ce1f050089b5a9310656d5e4447f5392fb76104e675d4be0a3072337",
    "transport.h":"cf2322040b4b90046626a57780460f223b977f07da5ce229cc8b99e2b65b832e",
}
PATCH_SHA="40b34609fc06fe8f401dc4c2f066d57a9cfb2f9dfc9c5b61b186130d55801bd5"
ENABLED_SHA="3ad95b01e957dd76100b9a656c9a9b7f1cd273aa4cbda3c481c2c0f4ce0cc1c1"
REL="7.3.0-rc6-uartdiag-g839fbb81db10"
PRODUCT="ONELI_NATIVE_PRIVATE_026dc943_V1"
PROFILE="N1_INDICATOR_DESCRIPTOR_PRIVATE_1209_0001_026DC943_V1"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    for path,digest in PINS.items():
        assert sha(DIR/path)==digest,path
    assert sha(PATCH)==PATCH_SHA
    old=(DIR/"contract.h").read_text()
    changes={
        "#define DESCRIPTOR_LAB_APPROVED 0":"#define DESCRIPTOR_LAB_APPROVED 1",
        '#define DESC_VID "0xffff"':'#define DESC_VID "0x1209"',
        '#define DESC_PID "0xfffe"':'#define DESC_PID "0x0001"',
        '#define DESC_PRODUCT "ONELI_NATIVE_INDICATOR_FIXTURE_V1"':f'#define DESC_PRODUCT "{PRODUCT}"',
        '#define DESC_MARKER "N1_INDICATOR_DESCRIPTOR_FIXTURE_V1"':f'#define DESC_MARKER "{PROFILE}"',
    }
    expected=old
    for before,after in changes.items():
        assert expected.count(before)==1
        expected=expected.replace(before,after)
    assert f'#define DESCRIPTOR_RELEASE "{REL}"' in expected
    observer=(ROOT/"tools/oneli-indicator-private-observer.py").read_text()
    for key,value in (("PROFILE",PROFILE),("RELEASE",REL),("PRODUCT",PRODUCT),("SHARED","1209:0001")):
        assert f'{key} = "{value}"' in observer
    transport=(DIR/"transport.h").read_text()
    launch=transport[transport.index("static void descriptor_launch("):]
    assert launch.rstrip().endswith("}")
    block=transport.split("    case CHECK_BIND:{\n",1)[1].split("    case OBSERVE_UNTIL:",1)[0]
    assert block.rstrip().endswith("}")
    assert "OBSERVE_MS = 10000" in (ROOT/"userspace/adapter-status/init.c").read_text()
    with tempfile.TemporaryDirectory(prefix="indicator-spec-") as tmp:
        tmp=Path(tmp)
        target=tmp/"userspace/n1-indicator/contract.h"
        target.parent.mkdir(parents=True)
        target.write_text(old)
        subprocess.run(["git","apply","--check",str(PATCH)],cwd=tmp,check=True)
        subprocess.run(["git","apply",str(PATCH)],cwd=tmp,check=True)
        assert target.read_text()==expected and sha(target)==ENABLED_SHA
        subprocess.run(["git","apply","--reverse",str(PATCH)],cwd=tmp,check=True)
        assert target.read_bytes()==(DIR/"contract.h").read_bytes()
        target.unlink() # No private-enabled contract enters a compiler.
        print("PASS exact five-define patch, reverse, release, all six bound pins")
        # Only the two isolated functions with fake dependencies. No
        # production headers/backend, device identity or hardware syscall.
        harness=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
enum result { SELECTED, INVALID, OTHER_RELEASE };
enum {OBSERVE_MS=10000};
static unsigned forks,stage,reads;
static int64_t tick;
static pid_t fork_result;
static int64_t now_ms(void){return tick;}
static pid_t fake_fork(void){++forks;return fork_result;}
static void descriptor_helper(int64_t start){(void)start;assert(0);}
static void fake_exit(int rc){(void)rc;assert(0);}
#define fork fake_fork
#define _exit fake_exit
#define DESC_G "/synthetic"
#define DESC_CONFIGFS_MAGIC 0x62656570L
struct descriptor_context { char udc[128]; uint64_t cid; };
static const char *readback;
static bool desc_equals(const char *p,long type,uint64_t id,bool ro,const void *v,size_t n){
    ++reads;
    assert(!strcmp(p,"/synthetic/UDC")&&type==DESC_CONFIGFS_MAGIC&&id==77&&!ro);
    return readback&&strlen(readback)==n&&!memcmp(v,readback,n);
}
static void indicator_bound(void){++stage;}
'''
        harness+=launch+"\nstatic bool check_bind(struct descriptor_context *c){\n"+block+r'''
int main(void){
    unsigned cases=0;
    const int64_t ticks[]={999,1000,10999,11000,-1};
    const int64_t deadlines[]={41999,42000,42001};
    for(int i=0;i<3;i++)for(int r=0;r<3;r++)
    for(unsigned d=0;d<3;d++)for(unsigned t=0;t<5;t++)
    for(int f=0;f<2;f++){
        forks=0;tick=ticks[t];fork_result=f?-1:123;
        descriptor_launch((enum result)i,(enum result)r,1000,deadlines[d]);
        assert(forks==(unsigned)(DESCRIPTOR_LAB_APPROVED&&i==SELECTED&&r==SELECTED&&d==1&&(t==1||t==2)));
        ++cases;
    }
    struct descriptor_context c={.udc="fake.udc",.cid=77};
    const char *values[]={NULL,"","fake.udc","wrong\n","fake.udc\nextra","fake.udc\n"};
    for(unsigned i=0;i<6;i++){
        readback=values[i];reads=stage=0;
        assert(check_bind(&c)==(i==5));
        assert(reads==1&&stage==(unsigned)(i==5));
        ++cases;
    }
    printf("PASS isolated synthetic gate=%d cases=%u (no real backend)\n",DESCRIPTOR_LAB_APPROVED,cases);
}
'''
        src=tmp/"synthetic.c";src.write_text(harness)
        assert PRODUCT not in harness and PROFILE not in harness
        for flag in (0,1):
            exe=tmp/"synthetic"
            subprocess.run(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror",
                            f"-DDESCRIPTOR_LAB_APPROVED={flag}",str(src),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True,timeout=5)
            exe.unlink()
    assert sha(DIR/"contract.h")==PINS["contract.h"]
    print(json.dumps({"release":REL,"profile":PROFILE,"product":PRODUCT,
        "patch_sha256":PATCH_SHA,"enabled_contract_text_sha256":ENABLED_SHA,
        "production_fixture_usb_disabled":True,"private_executable_built":False,
        "bound_source_sha256":PINS},sort_keys=True))
if __name__=="__main__":main()
