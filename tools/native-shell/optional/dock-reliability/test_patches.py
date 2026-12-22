#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host test: compile the real functions of a kernel tree against mocked hardware.

usage: test_patches.py CONTROL_TREE CANDIDATE_TREE
CONTROL is the default patch set, CANDIDATE has the dock patches on top. The
control must show each problem and the candidate must not. This models register
and mux state only. It says nothing about the phone.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def func(tree, path, name, optional=False):
    s = (Path(tree) / path).read_text()
    m = re.search(r"^(static |void |int |u32 )[^\n;]*\b" + name + r"\([^;{]*\)\n\{.*?^\}\n", s, re.M | re.S)
    if not m:
        if optional:
            return ""
        raise SystemExit(f"{name} not found in {path}")
    return m.group(0)


def run(src, defs=()):
    with tempfile.TemporaryDirectory() as d:
        c = Path(d) / "t.c"
        c.write_text(src)
        subprocess.run(["gcc", "-Wall", "-Wno-unused", "-Werror", "-o", d + "/t", str(c), *defs], check=True)
        return subprocess.run([d + "/t"], check=True, capture_output=True, text=True).stdout.split("\n")[:-1]


ROLE = r"""
#include <stdio.h>
#include <stdbool.h>
#include <errno.h>
#include <string.h>
typedef unsigned int u32;
struct work_struct { int x; };
struct phy; struct usb_phy { void *otg; };
struct dwc3 { struct work_struct drd_work; int mutex, lock; void *dev; u32 desired_dr_role, current_dr_role;
 int desired_otg_role; void *edev; struct usb_phy *usb2_phy; int num_usb2_ports, num_usb3_ports;
 struct phy *usb2_generic_phy[1], *usb3_generic_phy[1]; bool dis_split_quirk; };
#define work_to_dwc(w) ((struct dwc3 *)(w))
#define DWC3_GCTL_PRTCAP_HOST 1
#define DWC3_GCTL_PRTCAP_DEVICE 2
#define DWC3_GCTL_PRTCAP_OTG 3
#define DWC3_OTG_ROLE_IDLE 0
#define DWC3_DSTS 1
#define DWC3_GCTL 2
#define DWC3_GUCTL3 3
#define DWC3_DSTS_DEVCTRLHLT (1u << 22)
#define DWC3_GCTL_CORESOFTRESET 1
#define DWC3_GUCTL3_SPLITDISABLE 1
#define DWC3_IP_IS(x) 0
#define DWC3_VER_IS_PRIOR(a, b) 0 /* DWC_usb31 1.90a or later: no GCTL reset */
#define PHY_MODE_USB_HOST 0
#define PHY_MODE_USB_DEVICE 1
#define dev_dbg(...) do { } while (0)
#define dev_warn(...) puts("warn")
#define dev_err(...) puts("err")
#define mutex_lock(x)
#define mutex_unlock(x)
#define spin_lock_irqsave(a, b) ((void)(b))
#define spin_unlock_irqrestore(a, b)
#define msleep(x)
static int stuck, reset_ok, running;
static u32 dwc3_readl(struct dwc3 *d, int r) { return r == DWC3_DSTS && !running ? DWC3_DSTS_DEVCTRLHLT : 0; }
static void dwc3_writel(struct dwc3 *d, int r, u32 v) { }
static int pm_runtime_get_sync(void *d) { return 1; }
static void pm_runtime_put_autosuspend(void *d) { }
static void dwc3_otg_update(struct dwc3 *d, int i) { }
static void dwc3_otg_exit(struct dwc3 *d) { }
static void dwc3_otg_init(struct dwc3 *d) { }
static void otg_set_vbus(void *o, bool b) { }
static void phy_set_mode(struct phy *p, int m) { }
static void dwc3_host_exit(struct dwc3 *d) { puts("host-exit"); }
static void dwc3_gadget_exit(struct dwc3 *d) { puts("gadget-exit"); running = stuck; }
static void dwc3_event_buffers_cleanup(struct dwc3 *d) { }
static void dwc3_event_buffers_setup(struct dwc3 *d) { }
static int dwc3_core_soft_reset(struct dwc3 *d) { puts("device-reset"); if (!reset_ok) return -ETIMEDOUT; running = 0; return 0; }
static void dwc3_set_prtcap(struct dwc3 *d, u32 m, bool b) { d->current_dr_role = m; }
static int dwc3_host_init(struct dwc3 *d) { puts(running ? "HOST-WHILE-DEVICE-RUNS" : "host-init"); return 0; }
static int dwc3_gadget_init(struct dwc3 *d) { puts("gadget-init"); running = 1; return 0; }
"""

ROLE_MAIN = r"""
static void go(struct dwc3 *d, u32 m) { d->desired_dr_role = m; __dwc3_set_mode(&d->drd_work); printf("role=%u\n", d->current_dr_role); }
int main(void) { struct dwc3 d; memset(&d, 0, sizeof(d)); stuck = STUCK; reset_ok = 1;
 go(&d, DWC3_GCTL_PRTCAP_DEVICE); reset_ok = RESET_OK; go(&d, DWC3_GCTL_PRTCAP_HOST);
 if (AGAIN) { go(&d, DWC3_GCTL_PRTCAP_HOST); reset_ok = 1; go(&d, DWC3_GCTL_PRTCAP_DEVICE); stuck = 0; go(&d, DWC3_GCTL_PRTCAP_HOST); }
 return 0; }
"""


def role(tree, stuck, reset_ok, again=0):
    core = "drivers/usb/dwc3/core.c"
    src = ROLE + func(tree, core, "dwc3_quiesce_device", True) + func(tree, core, "__dwc3_set_mode") + ROLE_MAIN
    out = run(src, [f"-DSTUCK={stuck}", f"-DRESET_OK={reset_ok}", f"-DAGAIN={again}"])
    return out[3:]  # drop the initial device role


MUX = r"""
#include <stdio.h>
#include <stdbool.h>
enum usb_role { USB_ROLE_NONE, USB_ROLE_HOST, USB_ROLE_DEVICE };
struct u { int version, quirks; void *dev; };
struct ucsi_connector { struct u *ucsi; void *port, *partner, *usb_role_sw; int num; };
static int CONNECTED, PARTNER_TYPE, PARTNER_FLAG_USB, PARTNER_FLAG_ALT_MODE, PARTNER_FLAG_USB4_GEN3, PARTNER_FLAG_USB4_GEN4;
#define UCSI_CONSTAT(con, f) (f)
#define UCSI_CONSTAT_PARTNER_TYPE_DFP 1
#define UCSI_CONSTAT_PARTNER_TYPE_UFP 2
#define UCSI_CONSTAT_PARTNER_TYPE_CABLE 3
#define UCSI_CONSTAT_PARTNER_TYPE_CABLE_AND_UFP 4
#define UCSI_CONSTAT_PARTNER_TYPE_DEBUG 5
#define UCSI_CONSTAT_PARTNER_TYPE_AUDIO 6
#define UCSI_VERSION_3_0 0x300
#define UCSI_VERSION_2_0 0x200
#define UCSI_USB4_IMPLIES_USB 1
enum { TYPEC_HOST, TYPEC_DEVICE, TYPEC_MODE_DEBUG, TYPEC_MODE_AUDIO, TYPEC_STATE_USB, USB_MODE_USB4 };
#define IS_ERR_OR_NULL(x) (!(x))
#define dev_dbg(...) do { } while (0)
#define dev_err(...) do { } while (0)
#define fallthrough __attribute__((__fallthrough__))
static bool aux_on;
static void typec_set_data_role(void *p, int r) { }
static void typec_partner_set_usb_mode(void *p, int m) { }
/* gpio-sbu-mux: TYPEC_STATE_USB switches the SBU (AUX) path off */
static int typec_set_mode(void *p, int m) { if (m == TYPEC_STATE_USB) { aux_on = false; puts("mux-usb"); } return 0; }
static int ucsi_oneli_set_role(struct ucsi_connector *c, enum usb_role r) { printf("usb-role=%d\n", r); return 0; }
"""


def mux(tree, usb, alt):
    src = MUX + func(tree, "drivers/usb/typec/ucsi/ucsi.c", "ucsi_partner_change") + """
int main(void) { struct u u = { 0x100 }; struct ucsi_connector c = { &u, &u, &u, &u, 1 };
 CONNECTED = 1; PARTNER_TYPE = UCSI_CONSTAT_PARTNER_TYPE_UFP; PARTNER_FLAG_USB = USB; PARTNER_FLAG_ALT_MODE = ALT;
 aux_on = ALT; /* pmic_glink_altmode came first */ ucsi_partner_change(&c); printf("aux=%d\\n", aux_on); return 0; }
"""
    return run(src, [f"-DUSB={usb}", f"-DALT={alt}"])


LANES = r"""
#include <stdio.h>
#include <stdbool.h>
#include <errno.h>
enum phy_mode { PHY_MODE_DP = 1 };
enum qmpphy_mode { QMPPHY_MODE_USB3DP, QMPPHY_MODE_DP_ONLY, QMPPHY_MODE_USB3_ONLY };
struct qmp_combo { int phy_mutex; enum qmpphy_mode qmpphy_mode, typec_mode; bool typec_mode_valid; };
struct phy { struct qmp_combo *q; bool op; };
union phy_configure_opts { struct { unsigned int lanes; } dp; };
#define phy_get_drvdata(p) ((p)->q)
#define guard(x) (void)
typedef unsigned int u32;
struct msm_dp_ctrl { int x; };
struct msm_dp_ctrl_private { struct msm_dp_ctrl msm_dp_ctrl; struct phy *phy; };
#define container_of(p, t, m) ((t *)(p))
"""


def lanes(tree, hw, asked, valid, op=1):
    src = LANES + func(tree, "drivers/phy/qualcomm/phy-qcom-qmp-combo.c", "qmp_combo_dp_validate") + """
static int phy_validate(struct phy *p, enum phy_mode m, int s, union phy_configure_opts *o)
{ return p->op ? qmp_combo_dp_validate(p, m, s, o) : -EOPNOTSUPP; }
""" + func(tree, "drivers/gpu/drm/msm/dp/dp_ctrl.c", "msm_dp_ctrl_phy_dp_lanes") + f"""
int main(void) {{ struct qmp_combo q = {{ 0, {hw}, {asked}, {valid} }}; struct phy p = {{ &q, {op} }};
 struct msm_dp_ctrl_private c = {{ {{ 0 }}, &p }}; printf("%u\\n", msm_dp_ctrl_phy_dp_lanes(&c.msm_dp_ctrl)); return 0; }}
"""
    return int(run(src)[0])


def main(control, cand):
    def check(what, got, want):
        ok = got == want
        print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"\n  got  {got}\n  want {want}"))
        return ok

    healthy = ["gadget-exit", "host-init", "role=1"]
    r = [
        check("control: halted controller, host starts", role(control, 0, 1), healthy),
        check("candidate: halted controller, same sequence", role(cand, 0, 1), healthy),
        check("control: running controller, host starts next to it", role(control, 1, 1),
              ["gadget-exit", "HOST-WHILE-DEVICE-RUNS", "role=1"]),
        check("candidate: running controller is reset first", role(cand, 1, 1),
              ["gadget-exit", "warn", "device-reset", "host-init", "role=1"]),
        check("candidate: reset fails, refused twice, then PC and dock work", role(cand, 1, 0, 1),
              ["gadget-exit", "warn", "device-reset", "err", "role=0",
               "warn", "device-reset", "err", "role=0",
               "device-reset", "gadget-init", "role=2", "gadget-exit", "host-init", "role=1"]),
        check("control: partner change cuts AUX for USB + alt mode", mux(control, 1, 1), ["mux-usb", "usb-role=1", "aux=0"]),
        check("candidate: AUX stays on", mux(cand, 1, 1), ["usb-role=1", "aux=1"]),
        check("candidate: plain USB partner unchanged", mux(cand, 1, 0), mux(control, 1, 0)),
        check("candidate: alt mode only partner unchanged", mux(cand, 0, 1), mux(control, 0, 1)),
    ]
    dp, both, usb = "QMPPHY_MODE_DP_ONLY", "QMPPHY_MODE_USB3DP", "QMPPHY_MODE_USB3_ONLY"
    r += [
        check("lanes: pin C/E gives 4", lanes(cand, dp, dp, 1), 4),
        check("lanes: pin D gives 2", lanes(cand, both, both, 1), 2),
        check("lanes: dock asked for while the PHY still has DP only gives 2", lanes(cand, dp, both, 1), 2),
        check("lanes: adapter asked for while the PHY still has USB gives 2", lanes(cand, both, dp, 1), 2),
        check("lanes: USB only gives 2", lanes(cand, usb, usb, 1), 2),
        check("lanes: no Type-C mux events, devicetree decides", lanes(cand, both, both, 0), 4),
        check("lanes: PHY without the operation, devicetree decides", lanes(cand, both, both, 1, 0), 0),
    ]
    print(f"{sum(r)}/{len(r)}")
    return 0 if all(r) else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    sys.exit(main(*sys.argv[1:]))
