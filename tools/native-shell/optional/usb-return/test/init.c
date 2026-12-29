/* PID 1 in the emulator: plugs cables into the pretended firmware and prints what the USB controller was told */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <unistd.h>
#define P "/sys/module/ppm/parameters/"
static int get(const char *f) { char b[32] = ""; int d = open(f, O_RDONLY); read(d, b, 31); close(d); return atoi(b); }
static void put(const char *f, const char *s) { int d = open(f, O_WRONLY); if (d < 0 || write(d, s, strlen(s)) < 0) printf("  %s: %s\n", f, strerror(errno)); close(d); }
static int ins(const char *f, const char *a) { int d = open(f, O_RDONLY), r = syscall(SYS_finit_module, d, a, 0); close(d); return r; }
static const char *n[] = { "none", "host", "device" };
static void is(const char *what, int want, int ms) { int t = 0, r; while ((r = get(P "role")) != want && t < ms) { usleep(50000); t += 50; } r = get(P "role"); printf("%s %s: %s", r == want ? "GOOD" : "FAULT", what, r < 0 ? "never told" : n[r]); if (r == want) printf(", after %d ms", t); printf("\n"); }
static void stays(const char *what, int want, int s) { int bad = 0; for (int i = 0; i < s * 20; i++) { usleep(50000); if (get(P "role") != want) bad = 1; } printf("%s %s: stays %s\n", bad ? "FAULT" : "GOOD", what, n[want]); }
static void plug(const char *s) { put(P "plug", s); }
/* numbers: connected type flags change late notify. 4000 connect, 0004 power mode, 0800 partner */
static void out(void) { plug("0 0 0 4000 0 1"); is("unplugged", 0, 3000); usleep(300000); }
int main(void)
{
	char first[64] = "", a[128]; FILE *f;
	mount("p", "/proc", "proc", 0, 0); mount("s", "/sys", "sysfs", 0, 0); mount("d", "/dev", "devtmpfs", 0, 0); setvbuf(stdout, NULL, _IONBF, 0);
	int d = open("/dev/console", O_RDWR); dup2(d, 0); dup2(d, 1); dup2(d, 2);
	if (ins("/typec_ucsi.ko", "dyndbg=+p") && errno != ENOENT) printf("ucsi: %s\n", strerror(errno));
	f = fopen("/first", "r"); if (f) { fgets(first, 63, f); fclose(f); }
	snprintf(a, 128, first[0] ? "first=\"%s\"" : "", first); if (ins("/ppm.ko", a)) printf("ppm: %s\n", strerror(errno));
	sleep(3);
	if (first[0]) { plug("1 2 3 0 0 0"); is("dock there at the start, its type comes late and without an event", 1, 9000); goto end; }
	plug("1 1 1 4000 0 1"); is("computer, type at once", 2, 15000); out();
	plug("1 0 1 0004 0 1"); usleep(400000); plug("1 1 1 0800 0 1"); is("computer, type 0.4 s later with an event", 2, 15000); stays("computer", 2, 3); out();
	plug("1 1 0 4000 0 1"); is("wall charger", 2, 15000); out();
	plug("1 0 1 0004 1 1"); is("computer after the charger, type between reading and acknowledgment", 2, 15000); stays("computer", 2, 12); out();
	plug("1 1 0 4000 0 1"); is("wall charger again", 2, 15000); sleep(4); plug("0 0 0 0800 0 1"); is("unplugged, reported as a change of the partner only", 0, 3000); usleep(300000);
	plug("1 0 1 0004 1 1"); is("computer after that", 2, 15000); out();
	plug("1 0 1 0004 0 1"); sleep(6); plug("1 1 1 0 0 0"); is("computer, type 6 s later, no event", 2, 15000); out();
	plug("1 0 3 4000 2 1"); is("dock, type between reading and acknowledgment", 1, 15000); out();
	plug("1 0 1 0004 0 1"); sleep(1); plug("0 0 0 4000 0 1"); sleep(1); is("gone again before its type came", 0, 100); stays("nothing plugged in", 0, 12);
	put(P "forgets", "0"); plug("1 0 1 0004 1 1"); is("firmware that reports the change again", 2, 15000); d = get(P "sets"); sleep(4); printf("%s told once, not again and again\n", get(P "sets") == d ? "GOOD" : "FAULT"); out();
	plug("1 1 1 4000 0 0"); usleep(100000); is("connection never reported at all (not covered by the patch)", 2, 14000);
end:	printf("END\n"); usleep(200000); reboot(RB_POWER_OFF); for (;;) pause();
}
