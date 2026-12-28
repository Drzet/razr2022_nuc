// SPDX-License-Identifier: GPL-2.0-only
// The driver's own torch functions, cut out of its source by test-torch, with a pretended LED and clock.
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
typedef unsigned int u32; typedef unsigned char u8;
#define LED_FULL 255
#define HZ 100
#define READ_ONCE(x) (x)
#define dev_err(d, ...) (errors++)
#define container_of(p, t, m) ((t *)((char *)(p) - offsetof(t, m)))
#define cmpxchg(p, o, n) ({ unsigned int _o = (o); if (race) { *(p) = race_to; race = 0; } unsigned int _v = *(p); if (_v == _o) *(p) = (n); _v; })
#define guard(x) lock_once
enum led_brightness { LED_OFF };
enum { REG_CHAN_EN, REG_MODULE_EN };
struct mutex { int held; };
struct work_struct { int x; };
struct delayed_work { struct work_struct work; };
struct led_classdev { unsigned int brightness; void *dev; };
struct led_classdev_flash { struct led_classdev led_cdev; };
static int errors, race, race_to, fails, timers;
static long now, due = -1;
static void lock_once(struct mutex *m) { (void)m; }
static struct delayed_work *to_delayed_work(struct work_struct *w) { return container_of(w, struct delayed_work, work); }
static void schedule_delayed_work(struct delayed_work *w, long d) { (void)w; if (due < 0) due = now + d; timers++; }
enum led_mode { FLASH_MODE, TORCH_MODE };
enum led_strobe { SW_STROBE, HW_STROBE };
struct qcom_flash_data { bool shutdown; };
#include "types.inc"
static u32 set_ma, led_ma; static bool module, strobe;
static void light(void) { led_ma = module && strobe ? set_ma : 0; }
static int set_flash_strobe(struct qcom_flash_led *l, enum led_strobe s, bool on) { (void)l; (void)s; if (fails) return -EIO; strobe = on; light(); return 0; }
static int set_flash_module_en(struct qcom_flash_led *l, bool on) { (void)l; module = on; light(); return 0; }
static int update_allowed_flash_current(struct qcom_flash_led *l, u32 *c, bool s) { (void)l; (void)c; (void)s; return 0; }
static int set_flash_current(struct qcom_flash_led *l, u32 c, enum led_mode m) { (void)l; (void)m; set_ma = c; light(); return 0; }
static int set_flash_timeout(struct qcom_flash_led *l, u32 t) { (void)l; (void)t; return 0; }
static struct led_classdev_flash *lcdev_to_flcdev(struct led_classdev *c) { return container_of(c, struct led_classdev_flash, led_cdev); }
static struct qcom_flash_led *flcdev_to_qcom_fled(struct led_classdev_flash *f) { return container_of(f, struct qcom_flash_led, flash); }
#include "cut.inc"
static struct qcom_flash_data data; static struct qcom_flash_led led; static int bad;
static long high;   /* seconds above 200 mA */
static void run(int seconds) { long end = now + seconds * HZ; while (now < end) { now++; if (led_ma > 200) high++; if (due >= 0 && now >= due) { due = -1; qcom_flash_torch_work(&led.torch_work.work); } } }
static int write(int b) { led.flash.led_cdev.brightness = b; return qcom_flash_led_brightness_set(&led.flash.led_cdev, b); }
static void fresh(bool limit) { memset(&led, 0, sizeof(led)); memset(&data, 0, sizeof(data)); led.flash_data = &data; led.max_torch_current_ma = 500; led.limit_torch = limit; errors = race = fails = 0; due = -1; now = 0; high = 0; module = strobe = false; set_ma = 0; light(); }
static void is(const char *what, bool ok) { printf("%s %s (now %u mA, shows %u)\n", ok ? "ok   " : "WRONG", what, led_ma, led.flash.led_cdev.brightness); bad |= !ok; }
int main(void)
{
	fresh(true); write(102); run(3600); is("200 mA stays on for an hour", led_ma == 200 && high == 0);
	write(255); is("500 mA on request", led_ma == 500); run(179); is("  still 500 after 179 s", led_ma == 500);
	run(2); is("  200 after 181 s, and says so", led_ma == 200 && led.flash.led_cdev.brightness == 102);
	write(255); is("  500 again at once: stays at 200, and says so", led_ma == 200 && led.flash.led_cdev.brightness == 102);
	run(181); write(255); is("  allowed again after a rest of 180 s", led_ma == 500); write(0); is("  off is off", led_ma == 0);
	fresh(true); for (int i = 0; i < 3600; i++) { write(255); run(1); } is("500 written every second for an hour: at most half the time", high <= 1810L * HZ);
	fresh(true); for (int i = 0; i < 1800; i++) { write(255); run(1); write(0); run(1); } is("switched on and off every second for an hour: no way round it", high <= 910L * HZ);
	write(0);
	fresh(true); write(255); run(60); write(0); run(300); is("off before the time is up: stays off", led_ma == 0 && led.flash.led_cdev.brightness == 0);
	fresh(true); write(255); run(60); write(50); run(300); is("lower before the time is up: stays where it was put", led_ma == 98 && led.flash.led_cdev.brightness == 50);
	fresh(true); write(255); run(179); race = 1; race_to = 0; run(2); is("switched off in the same moment: does not show 102", led.flash.led_cdev.brightness == 0);
	fresh(true); write(255); run(179); fails = 1; run(10); is("the chip does not answer: tries again", led_ma == 500 && errors > 5); fails = 0; run(2); is("  and gets it down", led_ma == 200);
	fresh(true); fails = 1; write(255); is("an error when switching on: the end is set all the same", due >= 0);
	fresh(true); write(255); run(10); data.shutdown = true; module = strobe = false; light(); run(400); write(255); is("restart: stays off, whatever comes later", led_ma == 0);
	fresh(false); write(255); run(3600); is("other boards: as before", led_ma == 500 && timers >= 0 && due < 0);
	printf(bad ? "RESULT: FAIL\n" : "RESULT: pass\n"); return bad;
}
