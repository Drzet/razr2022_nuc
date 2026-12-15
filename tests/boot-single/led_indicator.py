#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exact native indicator DT delta and source-derived flash policy fixtures.

No hardware, regmap access, or kernel execution. The C fixture compiles the
actual driver functions with recording stubs, not a second algorithm.
"""
import re
import struct
import subprocess as sp
import sys
import tempfile
from pathlib import Path

def config(old,new):
    def parse(path):
        d={}
        for l in path.read_text().splitlines():
            if l.startswith("CONFIG_"):
                k,v=l.split("=",1);d[k]=v
            elif l.startswith("# CONFIG_") and l.endswith(" is not set"):
                d[l.split()[1]]="n"
        return d
    a,b=map(parse,(old,new))
    allowed={"CONFIG_NEW_LEDS","CONFIG_LEDS_CLASS","CONFIG_LEDS_CLASS_FLASH","CONFIG_LEDS_QCOM_FLASH"}
    changed={k:(a.get(k,"n"),b.get(k,"n")) for k in a.keys()|b.keys()
             if a.get(k,"n")!=b.get(k,"n")}
    assert set(changed)<=allowed and all(b.get(k)=="y" for k in allowed),changed
    for k in ("CONFIG_MFD_SPMI_PMIC","CONFIG_SPMI","CONFIG_SPMI_MSM_PMIC_ARB",
              "CONFIG_REGMAP","CONFIG_REGMAP_SPMI","CONFIG_OF","CONFIG_USB_GADGET",
              "CONFIG_CONFIGFS_FS","CONFIG_USB_CONFIGFS_ACM","CONFIG_ARM64_ONELI_FDT_TEST"):
        assert b.get(k)=="y",k
    for k in ("CONFIG_USB_LIBCOMPOSITE","CONFIG_USB_U_SERIAL","CONFIG_USB_F_ACM","CONFIG_USB_CONFIGFS"):
        assert b.get(k)=="m",k
    for k in ("CONFIG_V4L2_FLASH_LED_CLASS","CONFIG_U_SERIAL_CONSOLE","CONFIG_USB_G_SERIAL",
              "CONFIG_MODULE_SIG","CONFIG_MODVERSIONS"):
        assert b.get(k,"n")=="n",k
    print("PASS exact enabled config delta",sorted(changed))

def dtb(old,new):
    from native_run import dt
    def nodes(p):return {k:dict(v.props) for k,v in dt["parse_fdt"](p.read_bytes()).items()}
    a,b=map(nodes,(old,new))
    parents=[k for k in a if k.endswith("/pmic@2/led-controller@ee00")]
    assert len(parents)==1,parents
    p=parents[0];child=p+"/led-0"
    assert a[p]["status"]==b"disabled\0"
    assert a[p]["compatible"]==b"qcom,pm8350c-flash-led\0qcom,spmi-flash-led\0"
    assert a[p]["reg"]==struct.pack(">I",0xee00)
    assert not any(k.startswith(p+"/") for k in a)
    expected=dict(a[p],status=b"okay\0")
    assert b[p]==expected
    assert set(b)-set(a)=={child} and not set(a)-set(b)
    assert all(a[k]==b[k] for k in a if k!=p)
    assert b[child]=={"function":b"flash\0","color":struct.pack(">I",0),
                     "led-sources":struct.pack(">I",1),
                     "led-max-microamp":struct.pack(">I",5000),
                     "flash-max-microamp":struct.pack(">I",100000),
                     "flash-max-timeout-us":struct.pack(">I",100000)},b[child]
    print("PASS exact whole-tree property delta: one controller status and one bounded child")

def extract(src,name):
    m=re.search(r"(?m)^static (?:int|void) "+re.escape(name)+r"\(.*?^\}",src,re.S|re.M)
    assert m,name
    return m.group()

def fixture(kernel):
    src=(kernel/"drivers/leds/flash/leds-qcom-flash.c").read_text()
    flash=(kernel/"drivers/leds/led-class-flash.c").read_text()
    assert "led->chan_id[i] = channels[i] - 1;" in src
    assert "led->timed_only = of_machine_is_compatible(\"motorola,oneli\")" in src
    assert 'device_property_match_string(dev, "compatible",' in src
    assert '"qcom,pm8350c-flash-led") >= 0;' in src
    assert src.index("if (led->timed_only && enable)")<src.index("rc = set_flash_strobe",src.index("if (led->timed_only && enable)"))
    assert "flash->led_cdev.brightness_set_blocking = qcom_flash_led_brightness_set;" in src
    assert "timeout->min = timeout->step = FLASH_TIMEOUT_STEP_US;" in src
    assert "brightness->min = brightness->step = FLASH_IRES_UA * led->chan_count;" in src
    assert "flash->led_cdev.flags |= LED_DEV_CAP_FLASH;" in src
    # Minimal exact constants from the pinned driver, no register addresses.
    names=("FLASH_TIMER_EN_BIT","FLASH_TIMER_VAL_MASK","FLASH_TIMER_STEP_MS",
           "FLASH_STROBE_HW_SW_SEL_BIT","SW_STROBE_VAL","HW_STROBE_VAL",
           "FLASH_HW_STROBE_TRIGGER_SEL_BIT","STROBE_LEVEL_TRIGGER_VAL",
           "FLASH_STROBE_POLARITY_BIT","STROBE_ACTIVE_HIGH_VAL",
           "FLASH_IRES_MASK_4CH","FLASH_IRES_MASK_3CH","FLASH_IRES_12P5MA_VAL",
           "FLASH_IRES_5MA_VAL_4CH","FLASH_IRES_5MA_VAL_3CH",
           "TORCH_IRES_UA","FLASH_IRES_UA","UA_PER_MA","FLASH_TIMEOUT_STEP_US")
    defines="\n".join(re.search(r"(?m)^#define\s+"+n+r"\s+[^\n]+",src).group() for n in names)
    pre=r"""
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <errno.h>
#include <stdio.h>
typedef uint8_t u8; typedef uint32_t u32;
#define BIT(n) (1u<<(n))
#define GENMASK(h,l) (((~0u)>>(31-(h))) & (~0u<<(l)))
#define FIELD_PREP(mask,val) (((val)<<__builtin_ctz(mask)) & (mask))
#define min_t(t,a,b) ((t)(a)<(t)(b)?(t)(a):(t)(b))
static u32 clamp_u32(u32 v,u32 l,u32 h) {return v<l?l:(v>h?h:v);}
#define clamp_t(t,v,l,h) ((t)clamp_u32((t)(v),(t)(l),(t)(h)))
#define clamp(v,l,h) ((v)<(l)?(l):((v)>(h)?(h):(v)))
#define USEC_PER_MSEC 1000
#define dev_err(...) ((void)0)
enum hw_type { QCOM_MVFLASH_3CH,QCOM_MVFLASH_4CH };
enum led_mode { FLASH_MODE,TORCH_MODE };
enum led_strobe { SW_STROBE,HW_STROBE };
enum led_brightness { LED_OFF=0,LED_FULL=255 };
enum { REG_CHAN_TIMER,REG_ITARGET,REG_IRESOLUTION,REG_CHAN_STROBE,REG_CHAN_EN,REG_MAX_COUNT };
struct led_classdev { int dev; };
struct led_classdev_flash { struct led_classdev led_cdev; };
struct led_flash_setting { u32 min,max,step,val; };
struct qcom_flash_data { int r_fields[REG_MAX_COUNT]; enum hw_type hw_type; };
struct qcom_flash_led { struct qcom_flash_data *flash_data; struct led_classdev_flash flash;
 u32 max_flash_current_ma,max_torch_current_ma,max_timeout_ms,flash_current_ma,flash_timeout_ms;
 u8 *chan_id,chan_count; bool enabled,timed_only; };
static struct qcom_flash_led *flcdev_to_qcom_fled(struct led_classdev_flash *p) {
 return (void *)((char *)p - offsetof(struct qcom_flash_led,flash)); }
static struct led_classdev_flash *lcdev_to_flcdev(struct led_classdev *p) {
 return (void *)((char *)p - offsetof(struct led_classdev_flash,led_cdev)); }
struct event {int field; unsigned index,mask,value;};
static struct event ev[64]; static unsigned ne;
static int record(int f,unsigned i,unsigned m,unsigned v) {
 assert(ne<64);ev[ne++]=(struct event){f,i,m,v};return 0; }
static int regmap_fields_write(int f,unsigned i,unsigned v) { return record(f,i,0,v); }
static int regmap_field_update_bits(int f,unsigned m,unsigned v) {return record(f,0,m,v);}
static int set_flash_module_en(struct qcom_flash_led *l,bool en) {
 (void)l;return record(99,0,0,en);}
static int update_allowed_flash_current(struct qcom_flash_led *l,u32 *ma,bool state) {
 (void)l;(void)ma;(void)state;return 0;}
"""
    funcs="\n".join(extract(src,n) for n in ("set_flash_current","set_flash_timeout","set_flash_strobe",
        "qcom_flash_brightness_set","qcom_flash_timeout_set","qcom_flash_strobe_set",
        "qcom_flash_led_brightness_set"))
    funcs+="\n"+extract(flash,"led_clamp_align")
    post=r"""
int main(void) {
 struct qcom_flash_data d={.hw_type=QCOM_MVFLASH_4CH};
 for(int i=0;i<REG_MAX_COUNT;i++)d.r_fields[i]=i;
 u8 channel=0;
 struct qcom_flash_led led={.flash_data=&d,.max_flash_current_ma=100,
 .max_torch_current_ma=5,.max_timeout_ms=100,.chan_id=&channel,.chan_count=1,.timed_only=true};
 struct led_flash_setting t={.min=10000,.max=100000,.step=10000,.val=0};
 led_clamp_align(&t);assert(t.val==10000);t.val=1000000;led_clamp_align(&t);assert(t.val==100000);
 assert(!qcom_flash_timeout_set(&led.flash,t.val));
 for(unsigned ma=25;ma<=100;ma+=25) {
  assert(!qcom_flash_brightness_set(&led.flash,ma*1000));
  ne=0;assert(!qcom_flash_strobe_set(&led.flash,true));
  assert(ne==8 && ev[1].field==REG_CHAN_EN && ev[1].value==0);
  assert(ev[2].field==REG_ITARGET && ev[2].index==0 && ev[2].value==ma*1000/12500-1);
  assert(ev[3].field==REG_IRESOLUTION && ev[3].mask==1 && ev[3].value==0);
  assert(ev[4].field==REG_CHAN_TIMER && ev[4].index==0 && ev[4].value==0x8a);
  assert(ev[5].field==99 && ev[5].value==1);
  assert(ev[7].field==REG_CHAN_EN && ev[7].mask==1 && ev[7].value==1);
  ne=0;assert(!qcom_flash_strobe_set(&led.flash,false));assert(!led.enabled && ev[7].value==0);
 }
 ne=0;assert(qcom_flash_led_brightness_set(&led.flash.led_cdev,LED_FULL)==-EOPNOTSUPP && !ne);
 assert(!qcom_flash_led_brightness_set(&led.flash.led_cdev,LED_OFF));
 assert(!led.enabled);
 /* Other boards retain ordinary torch semantics; the scoped quirk is not global. */
 led.timed_only=false;ne=0;
 assert(!qcom_flash_led_brightness_set(&led.flash.led_cdev,LED_FULL));
 assert(led.enabled);bool timer_off=false;
 for(unsigned i=0;i<ne;i++)if(ev[i].field==REG_CHAN_TIMER && ev[i].value==0)timer_off=true;
 assert(timer_off);
 puts("PASS source-extracted current/timeout/strobe ordering, off, timed-only rejection and unmodified other-board torch path");
}
"""
    with tempfile.TemporaryDirectory(prefix="oneli-led-fixture-") as td:
        p=Path(td);(p/"fixture.c").write_text(pre+defines+"\n"+funcs+post)
        for flags in ([],["-fsanitize=address,undefined","-fno-sanitize-recover=all"]):
            sp.run(["gcc","-O1","-Wall","-Wextra","-Werror","-no-pie",*flags,
                    str(p/"fixture.c"),"-o",str(p/"fixture")],check=True)
            sp.run([str(p/"fixture")],check=True)
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="config":config(*map(Path,sys.argv[2:]))
    elif mode=="dtb":dtb(*map(Path,sys.argv[2:]))
    elif mode=="fixture":fixture(Path(sys.argv[2]))
    else:raise SystemExit(2)
