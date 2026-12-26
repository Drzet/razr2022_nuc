// SPDX-License-Identifier: GPL-2.0-only
/* PID 1 in QEMU: loads the two real modules against the simulated ADSP and does the steps. */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <unistd.h>
#define STEP "/sys/module/oneli_spf/parameters/step"
#define SVC "/sys/bus/aprbus/devices/gprsvc:service:2:1"
static int bad;
static int load(const char *f, const char *a) { int fd = open(f, O_RDONLY), r = syscall(SYS_finit_module, fd, a, 0); r = r ? -errno : 0; close(fd); return r; }
static int put(const char *f, const char *t) { int fd = open(f, O_WRONLY), r; if (fd < 0) return -errno; r = write(fd, t, strlen(t)) < 0 ? -errno : 0; close(fd); return r; }
static void want(const char *what, int got, int exp) { printf("T %-34s %d%s\n", what, got, got == exp ? "" : "  WRONG"); bad += got != exp; }
int main(void)
{
	char args[64], *a = getenv("ANSWER"); int q = 0;
	mount("p", "/proc", "proc", 0, 0); mount("s", "/sys", "sysfs", 0, 0); mount("d", "/dev", "devtmpfs", 0, 0);
	setvbuf(stdout, 0, _IONBF, 0); if (!a) a = "ready"; snprintf(args, sizeof args, "answer=%s", a);
	if (!strcmp(a, "none")) q = -ETIMEDOUT;
	if (!strcmp(a, "error")) q = -EPROTO;
	want("simulated ADSP", load("/fake-adsp.ko", args), 0);
	want("step 1, apr", load("/apr.ko", ""), 0); sleep(1);
	want("service device there", access(SVC, F_OK), 0);
	want("step 2, oneli-spf", load("/oneli-spf.ko", ""), 0);
	want("bound", access(SVC "/driver", F_OK), 0);
	want("step 2 by number refused", put(STEP, "2"), -EINVAL);
	want("step 3, query", put(STEP, "3"), q);
	want("step 3 again refused", put(STEP, "3"), -EALREADY);
	want("step 4, bedais", put(STEP, "4"), 0);
	want("step 5, dais", put(STEP, "5"), 0);
	want("unloading refused", syscall(SYS_delete_module, "oneli_spf", O_NONBLOCK) ? -errno : 0, -EBUSY);
	want("audio service goes away", put("/sys/module/fake_adsp/parameters/down", "1"), 0);
	want("step after that refused", put(STEP, "4"), -ENODEV);
	printf("T RESULT: %s\n", bad ? "FAULT" : "PASS");
	reboot(RB_POWER_OFF);
}
