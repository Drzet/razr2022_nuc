// SPDX-License-Identifier: GPL-2.0-only
/* PID 1 of the simulation: loads the driver and the simulated chip, plays touches, prints fingers. */
#include <dirent.h>
#include <fcntl.h>
#include <linux/input.h>
#include <linux/reboot.h>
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
static void touch(const char *t) { int fd = open("/sys/module/fake_tma525b/parameters/touch", O_WRONLY); write(fd, t, strlen(t)); close(fd); }
static int id[32], x[32], y[32], cur;
static void show(int fd, const char *what)
{
	struct pollfd p = { fd, POLLIN }; struct input_event e; int n = 0;
	while (poll(&p, 1, 200) > 0) while (read(fd, &e, sizeof e) == sizeof e) if (e.type == EV_ABS) {
		if (e.code == ABS_MT_SLOT) cur = e.value;
		if (e.code == ABS_MT_TRACKING_ID) id[cur] = e.value + 1;
		if (e.code == ABS_MT_POSITION_X) x[cur] = e.value;
		if (e.code == ABS_MT_POSITION_Y) y[cur] = e.value;
	}
	printf("T %-28s:", what);
	for (int i = 0; i < 32; i++) if (id[i]) n++, printf(" [%d] %d,%d", i, x[i], y[i]);
	printf("%s\n", n ? "" : " no finger");
}
int main(void)
{
	char args[256] = "", *a; struct input_absinfo ax, ay; int fd = -1;
	mount("p", "/proc", "proc", 0, 0); mount("s", "/sys", "sysfs", 0, 0); mount("d", "/dev", "devtmpfs", 0, 0);
	a = getenv("FAKE"); if (a) { strcpy(args, a); for (char *c = args; *c; c++) if (*c == '+') *c = ' '; }
	setvbuf(stdout, 0, _IONBF, 0);
	load("/crc-itu-t.ko", ""); load("/regmap-i2c.ko", "");
	if (load("/cyttsp5.ko", "")) perror("cyttsp5");
	if (load("/fake-tma525b.ko", args)) perror("fake");
	for (int i = 0; i < 40 && fd < 0; i++) { usleep(200000); fd = open("/dev/input/event0", O_RDONLY | O_NONBLOCK); }
	if (fd < 0) printf("T RESULT: no touch device\n");
	else {
		ioctl(fd, EVIOCGABS(ABS_MT_POSITION_X), &ax); ioctl(fd, EVIOCGABS(ABS_MT_POSITION_Y), &ay);
		printf("T RESULT: touch device, x 0..%d y 0..%d\n", ax.maximum, ay.maximum);
		touch("0,688,94,1,0"); show(fd, "top left"); touch("0,80,97,2,0"); show(fd, "top right"); touch("0,66,532,2,0"); show(fd, "bottom right"); touch("0,728,555,2,0"); show(fd, "bottom left"); touch("0,100,200,2,0"); show(fd, "one finger");
		touch("0,110,210,2,0 1,700,500,1,0"); show(fd, "second finger down");
		touch("0,120,220,2,0 1,700,500,3,0"); show(fd, "second finger lifted");
		touch("0,120,220,2,0 3,5,5,1,1"); show(fd, "hand near, not touching");
		touch("0,120,220,3,0"); show(fd, "last finger lifted");
		touch("none"); show(fd, "empty report");
	}
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
}
