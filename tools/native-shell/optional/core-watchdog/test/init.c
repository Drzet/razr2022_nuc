/* PID 1 in the emulator. The kernel command line says which case. Static, no shell */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/watchdog.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static void put(const char *f, const char *s) { int d = open(f, O_WRONLY); if (d < 0 || write(d, s, strlen(s)) < 0) printf("  %s: %s\n", f, strerror(errno)); if (d >= 0) close(d); }
static char *get(const char *f) { static char b[256]; int d = open(f, O_RDONLY), n = d < 0 ? 0 : read(d, b, 255); if (d >= 0) close(d); b[n > 0 ? n : 0] = 0; b[strcspn(b, "\n")] = 0; return b; }
static int ins(const char *f, const char *a) { int d = open(f, O_RDONLY), r = syscall(SYS_finit_module, d, a, 0); int e = errno; close(d); errno = e; return r; }
static void end(const char *s) { printf("END %s t=%.1f\n", s, now()); sync(); usleep(200000); reboot(RB_POWER_OFF); for (;;) pause(); }
static int on1(void) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(1, &s); int r = sched_setaffinity(0, sizeof s, &s); volatile unsigned long x = 0; for (unsigned long i = 0; i < 20000000; i++) x += i; int c = sched_getcpu(); CPU_ZERO(&s); for (int i = 0; i < 8; i++) CPU_SET(i, &s); sched_setaffinity(0, sizeof s, &s); return !r && c == 1; }
static int arm(int s) { int d = open("/dev/watchdog0", O_WRONLY); if (d < 0) { printf("  open: %s\n", strerror(errno)); return -1; } ioctl(d, WDIOC_SETTIMEOUT, &s); return d; }
static void feed(int d) { if (write(d, "x", 1) != 1) printf("  FEED FAILED: %s\n", strerror(errno)); }
static void off(int d) { write(d, "V", 1); close(d); }
int main(void)
{
	char c[64] = "", *p, args[64] = ""; int d, i; double t;
	mount("p", "/proc", "proc", 0, 0); mount("s", "/sys", "sysfs", 0, 0); mount("d", "/dev", "devtmpfs", 0, 0);
	setvbuf(stdout, NULL, _IONBF, 0); d = open("/dev/console", O_RDWR); dup2(d, 0); dup2(d, 1); dup2(d, 2);
	p = strstr(get("/proc/cmdline"), "CASE="); if (p) sscanf(p + 5, "%63[^ ]", c); p = strstr(get("/proc/cmdline"), "ARGS="); if (p) sscanf(p + 5, "%63[^ ]", args);
	printf("CASE %s, cores %s\n", c, get("/sys/devices/system/cpu/online"));
	if (!strcmp(c, "nowatch")) { printf("ARMED t=%.1f\n", now()); usleep(300000); ins("/freeze.ko", ""); end("still here"); }
	if (ins("/w.ko", args)) { printf("  load: %s\n", strerror(errno)); end("not loaded"); }
	if (!strcmp(c, "idle")) { sleep(20); printf("cores %s, state %s\n", get("/sys/devices/system/cpu/online"), get("/sys/module/oneli_core_wdt/refcnt")); syscall(SYS_delete_module, "oneli_core_wdt", 0); end("loaded only"); }
	d = arm(8); if (d < 0) { printf("cores %s\n", get("/sys/devices/system/cpu/online")); end(on1() ? "not armed, core 1 works" : "not armed, CORE 1 LOST"); }
	printf("ARMED t=%.1f cores %s\n", now(), get("/sys/devices/system/cpu/online"));
	if (!strcmp(c, "feed")) {
		for (t = now(); now() - t < 40;) { feed(d); sleep(2); }
		i = 20; ioctl(d, WDIOC_SETTIMEOUT, &i); sleep(14); feed(d); printf("longer limit held\n");
		put("/sys/devices/system/cpu/cpu1/online", "1"); feed(d); printf("cores %s\n", get("/sys/devices/system/cpu/online"));
		put("/sys/power/state", "freeze"); feed(d);
		if (!syscall(SYS_delete_module, "oneli_core_wdt", O_NONBLOCK)) printf("UNLOADED WHILE OPEN\n");
		off(d); printf("cores %s\n", get("/sys/devices/system/cpu/online")); sleep(25);
		for (i = 0; i < 25; i++) { d = arm(8); if (d < 0) end("AGAIN FAILED"); feed(d); usleep(50000); off(d); if (!on1()) end("CORE 1 LOST"); }
		if (syscall(SYS_delete_module, "oneli_core_wdt", 0)) printf("unload: %s\n", strerror(errno)); if (ins("/w.ko", "")) printf("load again: %s\n", strerror(errno));
		d = arm(8); feed(d); off(d); end(on1() ? "all good" : "CORE 1 LOST"); }
	if (!strcmp(c, "reboot")) { sync(); reboot(RB_AUTOBOOT); }
	for (i = 0; i < 3; i++) { sleep(2); feed(d); }
	printf("LAST t=%.1f\n", now()); usleep(300000);
	if (!strcmp(c, "freeze")) ins("/freeze.ko", "");
	else if (!strcmp(c, "panic")) put("/proc/sysrq-trigger", "c");
	else if (!strcmp(c, "closed")) close(d);      /* the feeder died: closed without the V */
	else if (!strcmp(c, "alone")) { put("/proc/sys/kernel/printk", "8"); for (i = 0; i < 60; i++) { sleep(1); printf("  Linux lives, %d s\n", i + 1); } }
	sleep(60); end("NO RESTART");
}
