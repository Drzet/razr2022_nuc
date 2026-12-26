// SPDX-License-Identifier: GPL-2.0-only
/* PID 1 in QEMU: loads the real modules in the order of the run and plays the real tone. */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#define CARD "/sys/devices/platform/sound/sound/card0"
static int bad;
static int load(const char *f, const char *a) { int fd = open(f, O_RDONLY), r = syscall(SYS_finit_module, fd, a, 0); r = r ? -errno : 0; close(fd); return r; }
static void show(const char *f) { char b[400]; int fd = open(f, O_RDONLY), n = fd < 0 ? 0 : read(fd, b, sizeof(b) - 1); b[n > 0 ? n : 0] = 0; printf("T %s: %s\n", f, b); if (fd >= 0) close(fd); }
static void want(const char *what, int got, int exp) { printf("T %-34s %d%s\n", what, got, got == exp ? "" : "  WRONG"); bad += got != exp; }
static int tone(void) { int s; pid_t p = fork(); if (!p) { execl("/tone", "tone", "0", (char *)0); _exit(99); } waitpid(p, &s, 0); return WIFEXITED(s) ? WEXITSTATUS(s) : -1; }
int main(void)
{
	static const char *own[] = { "apr", "snd-q6dsp-common", "snd-q6apm", "q6apm-dai", "q6apm-lpass-dais", "snd-soc-qcom-common", "snd-soc-qcom-sdw", "snd-soc-sc8280xp" };
	char line[100], f[140], *a = getenv("FAKE"), *c = getenv("CASE"); FILE *l; unsigned i; int fd, card, heard;

	mount("p", "/proc", "proc", 0, 0); mount("s", "/sys", "sysfs", 0, 0); mount("d", "/dev", "devtmpfs", 0, 0); mount("g", "/sys/kernel/debug", "debugfs", 0, 0);
	setvbuf(stdout, 0, _IONBF, 0); if (!c) c = "good";
	card = strcmp(c, "nofile") && strcmp(c, "badfile"); heard = !strcmp(c, "good") || !strcmp(c, "unnoticed");
	for (l = fopen("/needs", "r"); fgets(line, sizeof(line), l);) { line[strcspn(line, "\n")] = 0; snprintf(f, sizeof(f), "/%s.ko", line); want(f, load(f, ""), 0); }
	want("simulated ADSP", load("/fake-adsp.ko", a ? a : ""), 0);
	fd = open("/sys/module/firmware_class/parameters/path", O_WRONLY); if (write(fd, "/fw", 3) != 3) bad++; close(fd);
	for (i = 0; i < 8; i++) { snprintf(f, sizeof(f), "/%s.ko", own[i]); want(f, load(f, ""), 0); sleep(1); }
	sleep(1); want("card", access(CARD, F_OK) == 0, card);
	show("/proc/asound/cards"); show("/proc/asound/pcm"); show("/sys/kernel/debug/devices_deferred");
	if (card) { want("tone", tone() == 0, heard); if (heard) want("tone again", tone(), 0); }
	printf("T RESULT: %s\n", bad ? "FAULT" : "PASS");
	reboot(RB_POWER_OFF);
}
