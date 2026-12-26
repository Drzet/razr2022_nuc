// SPDX-License-Identifier: GPL-2.0-only
/* PID 1 of the simulation: loads the driver and the simulated chip, plays touches, checks the fingers. */
#include <fcntl.h>
#include <linux/input.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <unistd.h>
static int load(const char *f, const char *a) { int fd = open(f, O_RDONLY); return syscall(SYS_finit_module, fd, a, 0); }
static void touch(const char *t) { int fd = open("/sys/module/fake_gt9916/parameters/touch", O_WRONLY); if (write(fd, t, strlen(t)) < 0) perror("touch"); close(fd); }
static int id[16], x[16], y[16], cur, bad;
static void play(int fd, const char *what, const char *t)
{
	struct pollfd p = { fd, POLLIN }; struct input_event e; char got[256] = "";
	touch(t);
	while (poll(&p, 1, 200) > 0) while (read(fd, &e, sizeof e) == sizeof e) if (e.type == EV_ABS) {
		if (e.code == ABS_MT_SLOT) cur = e.value;
		if (e.code == ABS_MT_TRACKING_ID) id[cur] = e.value + 1;
		if (e.code == ABS_MT_POSITION_X) x[cur] = e.value;
		if (e.code == ABS_MT_POSITION_Y) y[cur] = e.value;
	}
	for (int i = 0; i < 16; i++) if (id[i]) sprintf(got + strlen(got), "%s%d,%d,%d", *got ? " " : "", i, x[i], y[i]);
	if (!*got) strcpy(got, "none");
	printf("T %-22s %s%s\n", what, got, strcmp(got, t) ? "  WRONG" : "");
	bad += !!strcmp(got, t);
}
int main(void)
{
	char args[256] = "", *a; struct input_absinfo ax, ay; int fd = -1;
	mount("p", "/proc", "proc", 0, 0); mount("s", "/sys", "sysfs", 0, 0); mount("d", "/dev", "devtmpfs", 0, 0);
	a = getenv("FAKE"); if (a) { strcpy(args, a); for (char *c = args; *c; c++) if (*c == '+') *c = ' '; }
	setvbuf(stdout, 0, _IONBF, 0);
	load("/regmap-i2c.ko", "");	/* built in on some configurations */
	if (load("/goodix_berlin_core.ko", "") || load("/goodix_berlin_i2c.ko", "")) perror("driver");
	if (load("/fake-gt9916.ko", args)) perror("fake");
	for (int i = 0; i < 10 && fd < 0; i++) { usleep(200000); fd = open("/dev/input/event0", O_RDONLY | O_NONBLOCK); }
	if (fd < 0) printf("T RESULT: no touch device\n");
	else {
		ioctl(fd, EVIOCGABS(ABS_MT_POSITION_X), &ax); ioctl(fd, EVIOCGABS(ABS_MT_POSITION_Y), &ay);
		printf("T x 0..%d y 0..%d, %.2f x %.2f mm\n", ax.maximum, ay.maximum, (double)ax.maximum / ax.resolution, (double)ay.maximum / ay.resolution);
		play(fd, "top left", "0,80,100"); play(fd, "bottom right", "0,8600,19100"); play(fd, "lifted", "none");
		play(fd, "two fingers", "0,100,200 1,4000,9000"); play(fd, "first lifted", "1,4000,9000");
		play(fd, "three", "0,1,2 1,4000,9001 2,8000,18000");
		play(fd, "ten", "0,10,10 1,20,20 2,30,30 3,40,40 4,50,50 5,60,60 6,70,70 7,80,80 8,90,90 9,8639,19199");
		play(fd, "all lifted", "none");
		for (int i = 0; i < 200; i++) { char t[32]; sprintf(t, "0,%d,%d", i, i); if (i % 50 == 49) play(fd, "still counting", t); else { touch(t); usleep(4000); } }
		play(fd, "end", "none");
		printf("T RESULT: %s\n", bad ? "FAULT" : "PASS");
	}
	reboot(RB_POWER_OFF);
}
