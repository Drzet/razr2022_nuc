#!/usr/bin/env python3
"""Exercise exact kernel function bodies under deterministic host mocks.
Not a DRM, clock, IRQ, or physical sink simulation.
"""
import pathlib, subprocess, sys, tempfile
root = pathlib.Path(sys.argv[1])
msm = root / "drivers/gpu/drm/msm"
def extract(path, signature, next_signature):
    text = (msm/path).read_text()
    start = text.index(signature)
    return text[start:text.index(next_signature, start)]
panel = extract("dp/dp_panel.c", "static int msm_dp_panel_read_dpcd(", "static u32 msm_dp_panel_get_supported_bpp(")
bpp = extract("dp/dp_panel.c", "static u32 msm_dp_panel_get_supported_bpp(", "int msm_dp_panel_read_link_caps(") + extract("dp/dp_panel.c", "u32 msm_dp_panel_get_mode_bpp(", "static u8 msm_dp_panel_get_edid_checksum(")
mode = extract("dp/dp_display.c", "enum drm_mode_status msm_dp_display_mode_valid(", "int msm_dp_display_get_modes(")
phys = extract("disp/dpu1/dpu_encoder_phys_vid.c", "static void dpu_encoder_phys_vid_disable(", "static void dpu_encoder_phys_vid_handle_post_kickoff(")
virt = extract("disp/dpu1/dpu_encoder.c", "static void dpu_encoder_virt_atomic_disable(", "static struct dpu_hw_intf *dpu_encoder_get_intf(")
mock = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint8_t u8;
typedef uint32_t u32;
typedef uint16_t __le16;
#define ARRAY_SIZE(x) (sizeof(x)/sizeof((x)[0]))
#define container_of(p,t,m) ((t *)((char *)(p)-offsetof(t,m)))
#define DP_MAX_SUPPORTED_RATES 8
#define DP_DPCD_REV 0
#define DP_EDP_CONFIGURATION_CAP 1
#define DP_EDP_DPCD_REV 2
#define DP_EDP_14 3
#define DP_SUPPORTED_LINK_RATES 4
#define DP_LINK_BW_SET 5
#define DP_LINK_CAP_ENHANCED_FRAMING 1
#define DP_MAX_PIXEL_CLK_KHZ 675000
#define le16_to_cpu(x) (x)
static void log_noop(const char *fmt, ...) { (void)fmt; }
#define drm_dbg_dp(dev, ...) log_noop(__VA_ARGS__)
#define DPU_DEBUG(...) log_noop(__VA_ARGS__)
#define DPU_DEBUG_ENC(enc,...) log_noop(__VA_ARGS__)
#define DPU_ERROR(...) log_noop(__VA_ARGS__)
#define DRM_ERROR(...) log_noop(__VA_ARGS__)
struct msm_dp_link_info {
    unsigned char revision;
    unsigned int rate, supported_rates[8], rate_set;
    bool use_rate_set;
    unsigned int num_lanes;
    unsigned long capabilities;
};
struct msm_dp_link { unsigned max_dp_lanes, max_dp_link_rate;
    int lttpr_common_caps[2]; struct msm_dp_link_info link_params; struct {int test_bit_depth;} test_video; };
struct msm_dp_panel { u8 dpcd[16]; bool vsc_sdp_supported, video_test; struct msm_dp_link_info link_info; };
struct msm_dp_panel_private { struct msm_dp_panel msm_dp_panel; void *aux, *drm_dev; struct msm_dp_link *link; };
static unsigned rate, lanes; static bool enhanced, edp, fail_caps, fail_table;
static int drm_dp_read_dpcd_caps(void *aux,u8 *d) {
    if(fail_caps) return -EIO;
    memset(d,0,16); d[0]=0x14; d[1]=edp; return 0;
}
static bool drm_dp_vsc_sdp_supported(void *a,u8 *d) { return true; }
static int drm_dp_lttpr_max_lane_count(int *x) { return x[0]; }
static int drm_dp_lttpr_max_link_rate(int *x) { return x[1]; }
static int drm_dp_dpcd_read_byte(void*a,int reg,u8 *v) { *v=reg==DP_EDP_DPCD_REV?DP_EDP_14:0; return 0; }
static int drm_dp_dpcd_read_data(void*a,int reg,void *x,size_t n) {
    if(fail_table)return -EIO;
    __le16 tab[8]={8100,13500,27000}; memcpy(x,tab,n); return 0;
}
static unsigned drm_dp_max_link_rate(u8*d) { return rate; }
static unsigned drm_dp_max_lane_count(u8*d) { return lanes; }
static bool drm_dp_enhanced_frame_cap(u8*d) { return enhanced; }
static void msm_dp_panel_read_psr_cap(struct msm_dp_panel_private*p) {}
struct drm_display_info {unsigned bpc;};
struct drm_connector {struct drm_display_info display_info;};
struct drm_display_mode {int clock; const char *name; bool yuv;};
struct msm_dp {struct drm_connector *connector;};
struct msm_dp_display_private {struct msm_dp msm_dp_display; struct msm_dp_panel *panel; struct msm_dp_link *link; bool wide_bus_supported; void *drm_dev;};
enum drm_mode_status {MODE_OK,MODE_BAD,MODE_NO_420,MODE_CLOCK_HIGH};
static bool drm_mode_is_420_only(const struct drm_display_info *i,const struct drm_display_mode*m){return m->yuv;}
#define min(a,b) ((a)<(b)?(a):(b))
static unsigned msm_dp_link_bit_depth_to_bpp(int d){return d;}
struct drm_encoder {struct {unsigned id;} base; void *dev;};
struct dpu_hw_intf_status {bool is_en;};
struct dpu_hw_intf {int idx; struct {void(*enable_timing)(struct dpu_hw_intf*,int);void(*get_status)(struct dpu_hw_intf*,struct dpu_hw_intf_status*);}ops;};
struct dpu_encoder_phys {struct drm_encoder *parent; struct dpu_hw_intf *hw_intf; void *hw_ctl,*enc_spinlock; int enable_state,pending_kickoff_cnt; bool master; struct {void(*disable)(struct dpu_encoder_phys*);}ops;};
struct drm_atomic_commit {int dummy;};
struct drm_crtc {int dummy;};
struct drm_crtc_state {bool self_refresh_active;};
struct dpu_encoder_virt {struct drm_encoder base; bool enabled; int enc_lock,frame_done_timeout_ms,frame_done_timer,num_phys_encs;struct dpu_encoder_phys *phys_encs[2];void *connector;};
#define DRMID(e) ((e)->base.id)
#define DPU_ENC_DISABLED 0
#define INTF_0 0
#define WARN_ON(x) (x)
#define spin_lock_irqsave(lock,f) ((f)=0)
#define spin_unlock_irqrestore(lock,f) ((void)(f))
#define atomic_read(p) (*(p))
#define atomic_set(p,v) (*(p)=(v))
static int atomic_xchg(int*p,int v){int old=*p;*p=v;return old;}
static unsigned waits,cleanups,disable_timing,deleted,order,rc_events;
static bool timeout,latched_on,self_refresh;
static bool dpu_encoder_phys_vid_is_master(struct dpu_encoder_phys*p){return p->master;}
static void dpu_encoder_phys_inc_pending(struct dpu_encoder_phys*p){p->pending_kickoff_cnt++;}
static int dpu_encoder_phys_vid_wait_for_tx_complete(struct dpu_encoder_phys*p){waits++; if(timeout)return -ETIMEDOUT; p->pending_kickoff_cnt=0;return 0;}
static void dpu_encoder_helper_phys_cleanup(struct dpu_encoder_phys*p){assert(order==2);cleanups++;}
static void enable_timing(struct dpu_hw_intf*i,int enable){assert(!enable);disable_timing++;}
static void get_status(struct dpu_hw_intf*i,struct dpu_hw_intf_status*s){s->is_en=latched_on;}
static struct dpu_encoder_virt*to_dpu_encoder_virt(struct drm_encoder *e){return container_of(e,struct dpu_encoder_virt,base);}
static struct drm_crtc *drm_atomic_get_old_crtc_for_encoder(struct drm_atomic_commit*s,struct drm_encoder*e){static struct drm_crtc c;return &c;}
static struct drm_crtc_state *drm_atomic_get_old_crtc_state(struct drm_atomic_commit*s,struct drm_crtc*c){static struct drm_crtc_state st;st.self_refresh_active=self_refresh;return &st;}
static void mutex_lock(int*p){assert(!*p);*p=1;}
static void mutex_unlock(int*p){assert(*p);*p=0;}
static void trace_dpu_enc_disable(unsigned id){assert(order==0);}
static void dpu_encoder_wait_for_tx_complete(struct drm_encoder*e){assert(order==0);order=1;}
#define DPU_ENC_RC_EVENT_PRE_STOP 1
#define DPU_ENC_RC_EVENT_STOP 2
static void dpu_encoder_resource_control(struct drm_encoder*e,int event){assert(order==event);order++;rc_events++;}
static void timer_delete_sync(int*p){deleted++;}
'''
cases = r'''
int main(void){
    struct msm_dp_link link={.max_dp_lanes=2,.max_dp_link_rate=540000};
    struct msm_dp_panel_private p={.link=&link};
    struct msm_dp_panel *panel=&p.msm_dp_panel;
    struct drm_connector connector={.display_info={.bpc=8}};
    struct msm_dp_display_private dp={.msm_dp_display={.connector=&connector},.panel=panel,.link=&link,.wide_bus_supported=true};
    struct drm_display_mode modes[]={{74250,"720p",0},{148500,"1080p",0},{241500,"1440p",0}};
    for(int cycle=0;cycle<100;cycle++){
        rate=162000;lanes=2;enhanced=false;
        assert(!msm_dp_panel_read_dpcd(panel));
        assert(panel->link_info.rate==162000 && !panel->link_info.capabilities);
        assert(msm_dp_display_mode_valid(&dp.msm_dp_display,NULL,&modes[0])==MODE_OK);
        assert(msm_dp_display_mode_valid(&dp.msm_dp_display,NULL,&modes[2])==MODE_BAD);
        rate=810000;lanes=4;enhanced=true;
        assert(!msm_dp_panel_read_dpcd(panel));
        assert(panel->link_info.rate==540000 && panel->link_info.num_lanes==2 && panel->link_info.capabilities);
        for(int i=0;i<3;i++)assert(msm_dp_display_mode_valid(&dp.msm_dp_display,NULL,&modes[i])==MODE_OK);
    }
    link.lttpr_common_caps[0]=1;link.lttpr_common_caps[1]=270000;
    assert(!msm_dp_panel_read_dpcd(panel));
    assert(panel->link_info.rate==270000 && panel->link_info.num_lanes==1);
    link.lttpr_common_caps[0]=link.lttpr_common_caps[1]=0;
    edp=true;
    assert(!msm_dp_panel_read_dpcd(panel));
    assert(panel->link_info.use_rate_set && panel->link_info.supported_rates[2]==540000);
    fail_table=true;assert(msm_dp_panel_read_dpcd(panel)==-EIO);
    assert(panel->link_info.use_rate_set);fail_table=false;
    edp=false;rate=270000;enhanced=false;
    assert(!msm_dp_panel_read_dpcd(panel));
    assert(!panel->link_info.use_rate_set && !panel->link_info.rate_set && !panel->link_info.supported_rates[2] && !panel->link_info.capabilities);
    fail_caps=true;assert(msm_dp_panel_read_dpcd(panel)==-EIO);
    assert(panel->link_info.rate==270000);
    puts("PASS: 100 alternating sink cycles, DT/LTTPR clamps, eDP table reset, AUX failures, three mode bandwidth checks");
    for(int cycle=0;cycle<100;cycle++)for(int scenario=0;scenario<4;scenario++){
        waits=cleanups=disable_timing=deleted=order=rc_events=0;
        timeout=(scenario&1);latched_on=(scenario&2);
        struct dpu_encoder_virt v={.base={.base={1},.dev=&v},.enabled=true,.frame_done_timeout_ms=timeout?50:0,.num_phys_encs=1,.connector=&v};
        struct dpu_hw_intf intf={.ops={enable_timing,get_status}};
        struct dpu_encoder_phys p={.parent=&v.base,.hw_intf=&intf,.enable_state=1,.master=true,.ops={dpu_encoder_phys_vid_disable}};
        v.phys_encs[0]=&p;
        dpu_encoder_virt_atomic_disable(&v.base,NULL);
        assert(!v.enabled && !v.enc_lock && !v.connector && !v.frame_done_timeout_ms);
        assert(!p.enable_state && !p.pending_kickoff_cnt && order==3 && rc_events==2 && cleanups==1 && disable_timing==1);
        assert(waits==(latched_on?2u:1u) && deleted==(timeout?1u:0u));
    }
    self_refresh=true;order=0;
    struct dpu_encoder_virt v={.enabled=true};
    dpu_encoder_virt_atomic_disable(&v.base,NULL);assert(v.enabled && order==0);
    puts("PASS: 400 teardown cycles, success/timeout x latch on/off, cleanup ordering and self-refresh bypass");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    source = pathlib.Path(tmp)/"test.c"
    source.write_text(mock+panel+bpp+mode+phys+virt+cases)
    for opts in ([], ["-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-no-pie"]):
        exe = pathlib.Path(tmp)/"test"
        subprocess.run(["cc","-std=gnu11","-O1","-g","-Wall","-Wextra","-Wno-unused-parameter","-Wno-sign-compare",*opts,str(source),"-o",str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
