#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Run the actual ADC7 conversion and IIO read functions against fake I/O."""
import argparse
import re
from pathlib import Path
import subprocess
import tempfile

def extract(s, name):
    start = s.index("static int " + name + "(")
    brace = s.index("{", start)
    depth = 1
    end = brace + 1
    while depth:
        depth += (s[end] == "{") - (s[end] == "}")
        end += 1
    return s[start:end]

def run(source, fixed):
    src = Path(source).read_text()
    functions = "\n".join(extract(src, name) for name in
                          ("adc7_do_conversion", "adc_read_raw_common",
                           "adc7_read_raw"))
    timeout = re.search(r"^#define ADC7_CONV_TIMEOUT\s+msecs_to_jiffies\((\d+)\)", src, re.M).group(1)
    preamble = f"#define ADC7_CONV_TIMEOUT {timeout}\n" + r"""
#include <assert.h>
#include <stdint.h>
#include <errno.h>
#include <stdio.h>
typedef uint8_t u8;
typedef uint16_t u16;
struct adc5_channel_prop { const char *channel_name; int scale_fn_type, prescale; };
struct adc5_chip { int lock, complete, dev, data; struct adc5_channel_prop chan_props[1]; };
struct iio_chan_spec { int address; };
struct iio_dev { struct adc5_chip adc; };
#define ADC5_USR_STATUS1 8
#define ADC5_USR_STATUS1_CONV_FAULT 0x80
#define ADC5_USR_STATUS1_EOC 1
#define IIO_CHAN_INFO_PROCESSED 1
#define IIO_VAL_INT 7
#define iio_priv(p) (&(p)->adc)
#define dev_err(...) ((void)0)
#define dev_err_ratelimited(...) ((void)0)
static int configure_error, completion, status_error, status, data_error, scale_error;
static int waits, reads, data_reads, scales, locks, unlocks;
static void mutex_lock(int *p) { assert(!*p); *p=1; locks++; }
static void mutex_unlock(int *p) { assert(*p); *p=0; unlocks++; }
static int adc7_configure(struct adc5_chip *a, struct adc5_channel_prop *p)
{ assert(a->lock); return configure_error; }
static unsigned long wait_for_completion_timeout(int *p, unsigned long t)
{ assert(t==ADC7_CONV_TIMEOUT); waits++; return completion > 0 && (unsigned)completion <= t; }
static int adc5_read(struct adc5_chip *a, int reg, u8 *p, int n)
{ assert(a->lock && reg==ADC5_USR_STATUS1 && n==1); reads++; *p=status; return status_error; }
static int adc5_read_voltage_data(struct adc5_chip *a,u16 *p)
{ assert(a->lock); data_reads++; *p=1234; return data_error; }
static int qcom_adc5_hw_scale(int a,int b,int c,u16 raw,int *out)
{ scales++; *out=raw; return scale_error; }
typedef int (*adc_do_conversion)(struct adc5_chip *, struct adc5_channel_prop *,
                        const struct iio_chan_spec *, u16 *, u16 *);
"""
    cases = r"""
static void test(int completed, int ce, int se, int st, int de, int sce,
                 int want, int w, int r, int d, int s, int sample)
{
    struct iio_dev dev = {0};
    struct iio_chan_spec chan = {0};
    int val=-999, val2=0;
    completion=completed; configure_error=ce; status_error=se; status=st;
    data_error=de; scale_error=sce;
    waits=reads=data_reads=scales=locks=unlocks=0;
    int ret=adc7_read_raw(&dev,&chan,&val,&val2,IIO_CHAN_INFO_PROCESSED);
    assert(ret==want && waits==w && reads==r && data_reads==d && scales==s);
    assert(locks==1 && unlocks==1 && !dev.adc.lock);
    assert(val==sample);
}
int main(void)
{
#if FIXED
    test(0,0,0,1,0,0,-ETIMEDOUT,1,0,0,0,-999);
    test(16,0,0,1,0,0,IIO_VAL_INT,1,1,1,1,1234);
    test(128,0,0,1,0,0,IIO_VAL_INT,1,1,1,1,1234);
    test(500,0,0,1,0,0,IIO_VAL_INT,1,1,1,1,1234);
    test(502,0,0,1,0,0,-ETIMEDOUT,1,0,0,0,-999);
    test(1,0,0,0,0,0,-EIO,1,1,0,0,-999);
#else
    /* Reproduces old silent read/scale of existing register data on timeout. */
    test(0,0,0,1,0,0,IIO_VAL_INT,1,1,1,1,1234);
    test(1,0,0,0,0,0,IIO_VAL_INT,1,1,1,1,1234);
#endif
    test(1,0,0,1,0,0,IIO_VAL_INT,1,1,1,1,1234);
    test(1,-EIO,0,0,0,0,-EIO,0,0,0,0,-999);
    test(1,0,-EIO,0,0,0,-EIO,1,1,0,0,-999);
    test(1,0,0,0x80,0,0,-EIO,1,1,0,0,-999);
    test(1,0,0,1,-ERANGE,0,-ERANGE,1,1,1,0,-999);
    test(1,0,0,1,0,-EINVAL,-EINVAL,1,1,1,1,1234);
    puts(FIXED ? "PASS: timeout, >501ms and missing EOC refused; 16/128/500ms completion accepted; six success/error paths unchanged" :
                 "PASS: baseline reproduces stale sample; six other paths unchanged");
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp)/"test.c"
        x = Path(tmp)/"test"
        c.write_text(preamble + functions + cases)
        subprocess.run(["cc", "-Wall", "-Wextra", "-Werror",
                        "-Wno-unused-parameter", f"-DFIXED={int(fixed)}",
                        str(c), "-o", str(x)], check=True)
        subprocess.run([str(x)], check=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", required=True)
    p.add_argument("--candidate", required=True)
    args = p.parse_args()
    run(args.baseline, False)
    run(args.candidate, True)
