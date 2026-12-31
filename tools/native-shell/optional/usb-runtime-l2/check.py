# SPDX-License-Identifier: GPL-2.0-only
"""Host only. Pass the path of dwc3-qcom.c with both optional groups applied."""
import pathlib
import subprocess
import sys
import tempfile

source = pathlib.Path(sys.argv[1]).read_text()
start = source.index('static void dwc3_qcom_disable_port_interrupts(')
end = source.index('static int dwc3_qcom_resume(', start)
# Compile the actual port helpers and suspend function with instrumented dependencies.
before = r"""
#include <stdbool.h>
#include <assert.h>
enum { USB_SPEED_UNKNOWN, USB_SPEED_LOW, USB_SPEED_FULL, USB_SPEED_HIGH };
enum { IRQ_TYPE_EDGE_RISING=1, IRQ_TYPE_EDGE_FALLING, PWR_EVNT_LPM_IN_L2_MASK=16 };
typedef unsigned u32;
struct dwc3_qcom_port { int usb2_speed, qusb2_phy_irq, dp_hs_phy_irq, dm_hs_phy_irq, ss_phy_irq; };
struct dwc3_qcom {
    bool is_suspended, has_eusb2_phy;
    int num_ports, qscratch_base, num_clocks, clks, dev;
    struct dwc3_qcom_port ports[1];
};
static int enabled[4], reads, errors, clocks, icc, host, event, pwr_evnt_irq_stat_reg[1];
static void dwc3_qcom_enable_wakeup_irq(int n, int edge) { assert(!enabled[n]); enabled[n]=edge+1; }
static void dwc3_qcom_disable_wakeup_irq(int n) { assert(enabled[n]); enabled[n]=0; }
static int readl(int addr) { assert(!addr && !clocks); reads++; return event; }
#define dev_err(...) (errors++)
#define dev_warn(...) assert(0)
#define dwc3_qcom_is_host(q) host
#define dwc3_qcom_read_usb2_speed(q,i) ((q)->ports[i].usb2_speed)
#define clk_bulk_disable_unprepare(n,c) (clocks++)
static int dwc3_qcom_interconnect_disable(struct dwc3_qcom *q) {
    assert(clocks==1 && !q->is_suspended); icc++; return 0;
}
"""
after = r"""
int main(void) {
    int cases=0;
    for(host=0;host<=1;host++)
    for(int wake=0;wake<=1;wake++)
    for(event=0;event<=16;event+=16)
    for(int eusb=0;eusb<=1;eusb++)
    for(int speed=0;speed<=3;speed++) {
        struct dwc3_qcom q={.num_ports=1,.has_eusb2_phy=eusb,.ports={{speed,0,1,2,3}}};
        reads=errors=clocks=icc=0;
        int armed=host && wake;
        assert(!dwc3_qcom_suspend(&q,wake));
        assert(!dwc3_qcom_suspend(&q,wake));
        assert(q.is_suspended && reads==armed && errors==(armed && !event));
        assert(clocks==1 && icc==1);
        if(armed) {
            assert(enabled[0]==1 && enabled[3]==1);
            int dp = speed==0 ? 2 : speed==1 ? (eusb?2:0) : (eusb?0:3);
            int dm = speed==0 ? 2 : speed==1 ? (eusb?0:3) : (eusb?2:0);
            assert(enabled[1]==dp && enabled[2]==dm);
            dwc3_qcom_disable_interrupts(&q);
        }
        for(int n=0;n<4;n++) assert(!enabled[n]);
        cases++;
    }
    assert(cases==64);
}
"""
with tempfile.TemporaryDirectory() as directory:
    binary = pathlib.Path(directory) / 'check'
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-x', 'c', '-', '-o', binary],
                   input=before + source[start:end] + after, text=True, check=True)
    subprocess.run([binary], check=True)
print('64 suspend and IRQ combinations passed with host stubs')
