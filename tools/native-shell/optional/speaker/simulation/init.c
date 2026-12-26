// SPDX-License-Identifier: GPL-2.0-only
/* PID 1 in QEMU: the steps of the loudspeaker run with the real modules, pins, macros, SoundWire, amplifier driver, topology and player. */
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>
#define CARD "/sys/devices/platform/sound/sound/card0"
#define P "/sys/bus/platform/drivers/"
static int bad;
static int load(const char *n, const char *a) { char f[140]; int fd, r; snprintf(f, sizeof(f), "/%s.ko", n); fd = open(f, O_RDONLY); r = syscall(SYS_finit_module, fd, a, 0) ? -errno : 0; close(fd); return r; }
static int put(const char *f, const char *t) { int fd = open(f, O_WRONLY), r; if (fd < 0) return -errno; r = write(fd, t, strlen(t)) < 0 ? -errno : 0; close(fd); return r; }
static void show(const char *f) { char b[900]; int fd = open(f, O_RDONLY), n = fd < 0 ? 0 : read(fd, b, sizeof(b) - 1); b[n > 0 ? n : 0] = 0; printf("T %s: %s\n", f, b); if (fd >= 0) close(fd); }
static void want(const char *what, int got, int exp) { printf("T %-34s %d%s\n", what, got, got == exp ? "" : "  WRONG"); bad += got != exp; }
static int play(const char *amps, const char *what, const char *variant, const char *last) { int s; pid_t p = fork(); if (!p) { execl("/play", "play", "0", amps, what, variant, last, (char *)0); _exit(99); } waitpid(p, &s, 0); return WIFEXITED(s) ? WEXITSTATUS(s) : -1; }
/* the same looks as phone takes them: pin of the earpiece, who answers on the bus, temperature */
static void pin(const char *n)
{
	char l[200]; int in = 0; FILE *f = fopen("/sys/kernel/debug/gpio", "r");

	while (f && fgets(l, sizeof(l), f)) { char *p = l + strspn(l, " "); size_t k = strlen(n); if (!strncmp(l, "gpiochip", 8)) { in = !!strstr(l, "f100000.pinctrl"); if (strstr(l, "pinctrl")) printf("T %s", l); } if (in && !strncmp(p, n, k) && (p[k] == ' ' || p[k] == ':')) printf("T pin %s", p); }
	if (f) fclose(f);
}
static int bus(void)
{
	DIR *d = opendir("/sys/bus/soundwire/devices"); struct dirent *e; char f[300], b[40]; int fd, k, n = 0;

	while (d && (e = readdir(d))) {
		if (strncmp(e->d_name, "sdw:", 4)) continue;
		snprintf(f, sizeof(f), "/sys/bus/soundwire/devices/%s/status", e->d_name); fd = open(f, O_RDONLY); k = read(fd, b, 39); b[k > 0 ? k : 0] = 0; close(fd);
		printf("T bus %s %s", e->d_name, b);
		if (!strcmp(b, "Attached\n")) n |= strstr(e->d_name, ":0217:0202:00:1") ? 1 : 2;
	}
	if (d) closedir(d);
	return n;
}
static void warm(void) { char b[20] = ""; int fd = open("/sys/class/hwmon/hwmon0/temp1_input", O_RDONLY), k = read(fd, b, 19); if (k < 0) k = 0; b[k] = 0; close(fd); printf("T temperature %s\n", k ? b : "none"); }
#define ADD "/sys/module/oneli_speaker/parameters/add"
int main(void)
{
	static const char *first[] = { "apr", "snd-q6dsp-common", "snd-q6apm", "q6apm-dai", "q6apm-lpass-dais", "q6prm", "q6prm-clocks", "oneli-speaker" };
	static const char *last[] = { "snd-soc-qcom-common", "snd-soc-qcom-sdw", "snd-soc-sc8280xp" };
	char line[100], *a = getenv("FAKE"), *k; int noclock = 0, l, amps, r; FILE *f; const char *side, *found = NULL; unsigned i;

	mount("p", "/proc", "proc", 0, 0); mount("s", "/sys", "sysfs", 0, 0); mount("d", "/dev", "devtmpfs", 0, 0); mount("g", "/sys/kernel/debug", "debugfs", 0, 0);
	setvbuf(stdout, 0, _IONBF, 0); noclock = a && strstr(a, "refuse_clock") && !strstr(a, "needs");
	for (k = a; k && *k; k++) if (*k == ',') *k = ' ';
	for (f = fopen("/needs", "r"); fgets(line, sizeof(line), f);) { line[strcspn(line, "\n")] = 0; want(line, load(line, ""), 0); }
	want("simulated hardware", load("fake-adsp", a ? a : ""), 0); want("simulated pins", load("fake-tlmm", ""), 0); sleep(1); pin("gpio1"); pin("gpio88");
	put("/sys/module/firmware_class/parameters/path", "/fw");
	for (i = 0; i < 8; i++) { want(first[i], load(first[i], ""), 0); usleep(600000); }
	want("order is kept", put(ADD, "swr-on"), -EINVAL); want("parts", put(ADD, "parts"), 0); sleep(1); pin("gpio1"); pin("gpio88");
	if (noclock) { /* a refused clock ends it, no register is touched */
		want("clock refused", put(ADD, "clocks") < 0, 1); want("then no pins", put(ADD, "pins-on"), -EINVAL); want("and no SoundWire", put(ADD, "swr-on"), -EINVAL);
		load("pinctrl-lpass-lpi", ""); load("pinctrl-sm8450-lpass-lpi", ""); load("snd-soc-lpass-macro-common", ""); load("snd-soc-lpass-va-macro", ""); load("snd-soc-lpass-wsa-macro", ""); load("soundwire-qcom", ""); sleep(1);
	} else {
		want("clocks", put(ADD, "clocks"), 0); want("pins on", put(ADD, "pins-on"), 0); load("pinctrl-lpass-lpi", ""); want("pin driver", load("pinctrl-sm8450-lpass-lpi", ""), 0); sleep(1);
		want("frame clock on", put(ADD, "va-on"), 0); load("snd-soc-lpass-macro-common", ""); want("its driver", load("snd-soc-lpass-va-macro", ""), 0); sleep(1);
		want("loudspeaker part on", put(ADD, "wsa-on"), 0); want("its driver", load("snd-soc-lpass-wsa-macro", ""), 0); sleep(1);
		want("SoundWire driver", load("soundwire-qcom", ""), 0); want("SoundWire on", put(ADD, "swr-on"), 0); sleep(1);
		want("SoundWire bound", access(P "qcom-soundwire/3250000.soundwire-oneli", F_OK) == 0, 1);
		want("amplifier driver", load("snd-soc-wsa883x", ""), 0); sleep(4);
		pin("gpio1"); pin("gpio88"); warm(); amps = bus(); printf("T amplifiers that answer: %d\n", amps);
		if (amps & 2) {
			side = amps == 3 ? "both" : "right"; want("sound link", put(ADD, amps == 3 ? "link-both" : "link-right"), 0); want("only one link", put(ADD, "link-both"), -EINVAL);
			for (i = 0; i < 3; i++) { want(last[i], load(last[i], ""), 0); sleep(1); }
			sleep(1); want("card", access(CARD, F_OK) == 0, 1); show("/proc/asound/cards"); show("/proc/asound/pcm");
			static const char *way[] = { "ordinary", "startfirst", NULL, "short", "recording", "clear", "older" };
			for (i = 0; i < 7 && !found; i++) { printf("T variant %s\n", way[i] ?: "recordalone"); r = play(side, way[i] ? "flow" : "record", way[i], "/state"); printf("T ended with %d\n", r); if (way[i] && !r) found = way[i]; }
			printf("T found: %s\n", found ?: "none");
			for (l = 1; found && l <= 3; l++) { char n[2] = { '0' + l, 0 }; printf("T level %d\n", l); want("tone", play(side, "tone", found, n), 0); sleep(5); want("still there", bus(), amps); warm(); }
		}
	}
	show("/sys/kernel/debug/devices_deferred"); printf("T RESULT: %s\n", bad ? "FAULT" : "PASS"); tcdrain(1); sleep(1); reboot(RB_POWER_OFF);
}
