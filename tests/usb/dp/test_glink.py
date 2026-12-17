#!/usr/bin/env python3
"""Exercise actual GLINK parser and worker with synchronous mocked providers."""
import pathlib,re,subprocess,sys,tempfile
src=(pathlib.Path(sys.argv[1])/"drivers/soc/qcom/pmic_glink_altmode.c").read_text()
def extract(name):
    p=re.search(r"^static [^\n]+\b"+name+r"\(",src,re.M)
    assert p,name
    start=src.index("{",p.start())
    level=1
    end=start+1
    while level:
        level+=(src[end]=="{")-(src[end]=="}")
        end+=1
    return src[p.start():end]+"\n"
pre=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef u16 __le16;
typedef u32 __le32;
#define BIT(n) (1U<<(n))
#define ARRAY_SIZE(x) (sizeof(x)/sizeof((x)[0]))
#define container_of(p,t,m) ((t*)((char*)(p)-offsetof(t,m)))
#define le32_to_cpu(x) (x)
#define dev_err(...) ((void)0)
#define dev_warn(...) ((void)0)
#define dev_dbg(...) ((void)0)
#define PMIC_GLINK_OWNER_USBC 32779
#define USB_TYPEC_DP_SID 0xff01
#define USB_TYPEC_TBT_SID 0x8087
#define TYPEC_MODAL_STATE(x) ((x)+2)
#define TYPEC_STATE_SAFE 0
#define TYPEC_STATE_USB 1
#define DP_PIN_ASSIGN_MAX 6
#define DP_STATUS_ENABLED BIT(3)
#define DP_STATUS_HPD_STATE BIT(7)
#define DP_STATUS_IRQ_HPD BIT(8)
#define DP_CONF_SET_PIN_ASSIGN(x) ((x)<<8)
struct pmic_glink_hdr {u32 owner,type,opcode;};
struct device {int dummy;};
struct auxiliary_device {struct device dev;};
struct work_struct {int queued;};
struct mutex {int dummy;};
struct completion {int done;};
struct typec_switch {int dummy;};
struct typec_mux {int dummy;};
struct typec_retimer {int dummy;};
struct typec_altmode {u16 svid;};
struct typec_mux_state {struct typec_altmode *alt; void *data; unsigned long mode;};
struct typec_retimer_state {struct typec_altmode *alt; void *data; unsigned long mode;};
struct typec_displayport_data {u32 status,conf;};
enum typec_orientation {TYPEC_ORIENTATION_NONE,TYPEC_ORIENTATION_NORMAL,TYPEC_ORIENTATION_REVERSE};
enum drm_connector_status {connector_status_connected=1,connector_status_disconnected=2};
static int fault,orientation,mm,rm,hpd,nhpd,acks,sw_calls,mux_calls,rt_calls;
static u32 dp_status,dp_conf;
static void schedule_work(struct work_struct *w){w->queued=1;}
static void complete(struct completion *c){c->done++;}
static int typec_switch_set(struct typec_switch *s,enum typec_orientation o){
 (void)s; sw_calls++; if(fault==1){fault=0;return -EIO;} orientation=o;return 0;
}
static int typec_mux_set(struct typec_mux *s,struct typec_mux_state *v){
 (void)s; mux_calls++; if(fault==2){fault=0;return -EIO;}mm=v->mode;
 if(v->alt && v->alt->svid==USB_TYPEC_DP_SID){struct typec_displayport_data*d=v->data;dp_status=d->status;dp_conf=d->conf;}return 0;
}
static int typec_retimer_set(struct typec_retimer *s,struct typec_retimer_state *v){
 (void)s;rt_calls++;if(fault==3){fault=0;return -EIO;}rm=v->mode;return 0;
}
static void drm_aux_hpd_bridge_notify(struct device*d,enum drm_connector_status s){(void)d;hpd=s;nhpd++;}
'''
decl=src[src.index("#define PMIC_GLINK_MAX_PORTS"):src.index("static int pmic_glink_altmode_request")]
stub=r'''
static int pmic_glink_altmode_request(struct pmic_glink_altmode*a,u32 cmd,u32 port){(void)a;assert(cmd==ALTMODE_PAN_ACK&&port==0);acks++;return 0;}
static void pmic_glink_altmode_enable_tbt(struct pmic_glink_altmode*a,struct pmic_glink_altmode_port*p){(void)a;(void)p;assert(0);}
static void pmic_glink_altmode_enable_usb4(struct pmic_glink_altmode*a,struct pmic_glink_altmode_port*p){(void)a;(void)p;assert(0);}
static void pmic_glink_altmode_sc8180xp_notify(struct pmic_glink_altmode*a,const void*d,size_t l){(void)a;(void)d;(void)l;assert(0);}
'''
names=["pmic_glink_altmode_enable_dp","pmic_glink_altmode_enable_usb","pmic_glink_altmode_safe","pmic_glink_altmode_worker","pmic_glink_altmode_orientation","pmic_glink_altmode_sc8280xp_notify","pmic_glink_altmode_callback"]
cases=r'''
static struct pmic_glink_altmode a;
static struct auxiliary_device bridge;
static struct pmic_glink_altmode_port*p=&a.ports[0];
static void send(int svid,int port,int o,int mux,int pin,int bits,int len,int expected){
 struct usbc_notify m={0};
 assert(sizeof(m)==32);
 m.hdr.opcode=((u32)svid<<16)|0x16;
 unsigned char*b=(unsigned char*)&m;
 b[12]=port;b[13]=o;b[14]=mux;b[20]=pin|bits;
 int old=acks;
 pmic_glink_altmode_callback(&m,len,&a);
 assert(p->work.queued==expected);
 if(expected){p->work.queued=0;pmic_glink_altmode_worker(&p->work);assert(acks==old+1);}
 else assert(acks==old);
}
#define MSG(s,o,m,p,b) send(s,0,o,m,p,b,32,1)
#define DP USB_TYPEC_DP_SID
int main(void){
 a.owner_id=32780;p->altmode=&a;p->bridge=&bridge;p->dp_alt.svid=DP;
 MSG(0,0,1,0,0);assert(mm==1&&rm==1&&nhpd==0);
 MSG(DP,0,2,3,64);assert(mm==4&&rm==4&&orientation==TYPEC_ORIENTATION_NORMAL&&hpd==1);
 assert(dp_conf==2*256&&dp_status==(BIT(3)|BIT(7)));
 MSG(DP,0,2,3,192);assert(hpd==1&&(dp_status&BIT(8)));
 MSG(DP,0,2,3,0);assert(hpd==2);
 MSG(DP,1,3,4,64);assert(mm==5&&rm==5&&orientation==TYPEC_ORIENTATION_REVERSE&&hpd==1);
 MSG(0,2,0,0,0);assert(mm==0&&rm==0&&hpd==2&&!p->hpd_connected);
 int n=nhpd;MSG(0,2,0,0,0);assert(nhpd==n);
 MSG(DP,1,2,5,64);assert(mm==6&&rm==6&&hpd==1);
 MSG(DP,2,0,0,64);assert(hpd==2&&mm==0&&rm==0);
 for(int f=1;f<=3;f++){
  fault=f;MSG(DP,0,2,3,64);assert(hpd==2&&mm==0&&rm==0&&!p->hpd_connected);
  MSG(DP,0,2,3,64);assert(hpd==1&&mm==4&&rm==4);
 }
 MSG(DP,2,2,3,64);assert(hpd==2&&mm==0);
 MSG(DP,0,2,0,64);assert(hpd==2&&mm==0);
 MSG(DP,0,1,3,64);assert(hpd==2&&mm==0);
 send(DP,0,0,2,3,64,11,0);send(DP,0,0,2,3,64,31,0);send(DP,3,0,2,3,64,32,0);
 n=nhpd;MSG(0,0,1,0,0);assert(nhpd==n&&mm==1);
 fault=1;MSG(0,1,1,0,0);assert(nhpd==n&&mm==0);
 /* Legacy 0x13 path does not set mux_ctrl; preserve prior level behavior. */
 a.owner_id=32779;p->svid=DP;p->mux_ctrl=0;p->hpd_state=1;
 pmic_glink_altmode_worker(&p->work);assert(hpd==1);
 printf("PASS GLINK production parser/worker: %d ACKed notifications, malformed packets, C/D/E, HPD/IRQ data, detach, retry, USB-only\n",acks);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)/"test.c";p.write_text(pre+decl+stub+"".join(extract(n) for n in names)+cases)
 subprocess.run(["cc","-std=gnu11","-Wall","-Wextra","-Werror","-Wno-unused-parameter","-fsanitize=undefined",str(p),"-o",d+"/test"],check=True)
 subprocess.run([d+"/test"],check=True)
