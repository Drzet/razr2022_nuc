// SPDX-License-Identifier: GPL-2.0-only
/* PID 1 in QEMU: the steps of the microphone run with the real modules, pins, macro, topology and recorder. */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sound/asound.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#define CARD "/sys/devices/platform/sound/sound/card0"
#define P "/sys/bus/platform/drivers/"
static int bad;
static int load(const char *n, const char *a) { char f[140]; int fd, r; snprintf(f, sizeof(f), "/%s.ko", n); fd = open(f, O_RDONLY); r = syscall(SYS_finit_module, fd, a, 0) ? -errno : 0; close(fd); return r; }
static int put(const char *f, const char *t) { int fd = open(f, O_WRONLY), r; if (fd < 0) return -errno; r = write(fd, t, strlen(t)) < 0 ? -errno : 0; close(fd); return r; }
static void show(const char *f) { char b[900]; int fd = open(f, O_RDONLY), n = fd < 0 ? 0 : read(fd, b, sizeof(b) - 1); b[n > 0 ? n : 0] = 0; printf("T %s: %s\n", f, b); if (fd >= 0) close(fd); }
static void want(const char *what, int got, int exp) { printf("T %-34s %d%s\n", what, got, got == exp ? "" : "  WRONG"); bad += got != exp; }
static int run(void) { int s; pid_t p = fork(); if (!p) { execl("/record", "record", "0", "2", "/dev", "2", (char *)0); _exit(99); } waitpid(p, &s, 0); return WIFEXITED(s) ? WEXITSTATUS(s) : -1; }
/* what the highest level of a control is, and if a higher one is refused */
static void limit(const char *name, int max)
{
	struct snd_ctl_elem_info n; struct snd_ctl_elem_value v; int fd = open("/dev/snd/controlC0", O_RDWR), r;

	memset(&n, 0, sizeof(n)); n.id.iface = SNDRV_CTL_ELEM_IFACE_MIXER; strcpy((char *)n.id.name, name);
	r = ioctl(fd, SNDRV_CTL_IOCTL_ELEM_INFO, &n); if (r < 0) { printf("T no control %s  WRONG\n", name); bad++; close(fd); return; }
	want(name, n.value.integer.max, max);
	memset(&v, 0, sizeof(v)); v.id = n.id; ioctl(fd, SNDRV_CTL_IOCTL_ELEM_READ, &v); want("  level at the start not above", v.value.integer.value[0] <= max, 1);
	v.value.integer.value[0] = max + 1; r = ioctl(fd, SNDRV_CTL_IOCTL_ELEM_WRITE, &v) < 0; want("  one step more is refused", r, 1);
	ioctl(fd, SNDRV_CTL_IOCTL_ELEM_READ, &v); want("  and the level stays", v.value.integer.value[0] <= max, 1);
	v.value.integer.value[0] = max; want("  the limit itself is taken", ioctl(fd, SNDRV_CTL_IOCTL_ELEM_WRITE, &v) >= 0, 1); close(fd);
}
#define ADD "/sys/module/oneli_parts/parameters/add"
int main(void)
{
	static const char *first[] = { "apr", "snd-q6dsp-common", "snd-q6apm", "q6apm-dai", "q6apm-lpass-dais", "q6prm", "q6prm-clocks", "oneli-parts" };
	static const char *last[] = { "snd-soc-qcom-common", "snd-soc-qcom-sdw", "snd-soc-sc8280xp" };
	char line[100], *a = getenv("FAKE"), *c = getenv("CASE"), *k; FILE *l; unsigned i;

	mount("p", "/proc", "proc", 0, 0); mount("s", "/sys", "sysfs", 0, 0); mount("d", "/dev", "devtmpfs", 0, 0); mount("g", "/sys/kernel/debug", "debugfs", 0, 0);
	setvbuf(stdout, 0, _IONBF, 0); if (!c) c = "good";
	for (k = a; k && *k; k++) if (*k == ',') *k = ' ';
	for (l = fopen("/needs", "r"); fgets(line, sizeof(line), l);) { line[strcspn(line, "\n")] = 0; want(line, load(line, ""), 0); }
	want("simulated hardware", load("fake-adsp", a ? a : ""), 0);
	put("/sys/module/firmware_class/parameters/path", "/fw");
	if (!strcmp(c, "tooearly")) { /* what must never be done: parts on before their clocks exist. They have to wait */
		load("oneli-parts", ""); load("pinctrl-lpass-lpi", ""); load("pinctrl-sm8450-lpass-lpi", ""); load("snd-soc-lpass-macro-common", ""); load("snd-soc-lpass-va-macro", "");
		put(ADD, "parts"); want("no clocks yet", put(ADD, "clocks") < 0, 1); want("pins refused", put(ADD, "pins-on"), -EINVAL); sleep(1);
	} else if (!strcmp(c, "limit")) { /* loudspeaker link with the real controls of macro and amplifier */
		for (i = 0; i < 7; i++) want(first[i], load(first[i], ""), 0);
		load("snd-soc-lpass-macro-common", ""); want("va macro", load("snd-soc-lpass-va-macro", ""), 0); want("wsa macro", load("snd-soc-lpass-wsa-macro", ""), 0); want("amplifiers", load("fake-wsa", ""), 0); sleep(1);
		for (i = 0; i < 3; i++) want(last[i], load(last[i], ""), 0);
		sleep(2); want("card", access(CARD, F_OK) == 0, 1);
		limit("SpkrLeft PA Volume", 17); limit("SpkrRight PA Volume", 17); limit("WSA_RX0 Digital Volume", 81); limit("WSA_RX1 Digital Volume", 81);
	} else {
		for (i = 0; i < 8; i++) { want(first[i], load(first[i], ""), 0); usleep(600000); }
		want("order is kept", put(ADD, "va-on"), -EINVAL);
		want("parts", put(ADD, "parts"), 0); sleep(1); want("twice refused", put(ADD, "parts"), -EINVAL);
		show("/sys/kernel/debug/regulator/regulator_summary");
		if (!strcmp(c, "noclock")) { /* a refused clock ends it, no register is touched */
			i = put(ADD, "clocks"); want("clock refused", (int)i < 0, 1); want("then no pins", put(ADD, "pins-on"), -EINVAL); want("and no macro", put(ADD, "va-on"), -EINVAL);
			load("pinctrl-lpass-lpi", ""); load("pinctrl-sm8450-lpass-lpi", ""); load("snd-soc-lpass-macro-common", ""); load("snd-soc-lpass-va-macro", ""); sleep(1);
		} else {
			want("clocks", put(ADD, "clocks"), 0);
			want("pins on", put(ADD, "pins-on"), 0); load("pinctrl-lpass-lpi", ""); want("pin driver", load("pinctrl-sm8450-lpass-lpi", ""), 0); sleep(1);
			want("pins bound", access(P "qcom-sm8450-lpass-lpi-pinctrl/3440000.pinctrl", F_OK) == 0, 1);
			want("macro on", put(ADD, "va-on"), 0); load("snd-soc-lpass-macro-common", ""); want("macro driver", load("snd-soc-lpass-va-macro", ""), 0); sleep(1);
			want("macro bound", access(P "va_macro/33f0000.codec", F_OK) == 0, 1);
			for (i = 0; i < 3; i++) { want(last[i], load(last[i], ""), 0); sleep(1); }
			want("card", access(CARD, F_OK) == 0, 1); show("/proc/asound/cards"); show("/proc/asound/pcm");
			want("record", run() == 0, 1); sleep(1);
		}
	}
	show("/sys/kernel/debug/devices_deferred"); printf("T RESULT: %s\n", bad ? "FAULT" : "PASS"); reboot(RB_POWER_OFF);
}
