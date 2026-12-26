// SPDX-License-Identifier: GPL-2.0-only
/*
 * state CARD NAME: what the sound hardware and the drivers are doing right now, while a sound runs or hangs. Reads only.
 * Registers come from oneli-speaker.ko, which gives them only with their clocks on. Those lines start with "state".
 */
#include <dirent.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define SPEAKER "/sys/module/oneli_speaker/parameters/"

static const char *name;
/* every line of a file that holds one of the words, all lines without words */
static void lines(const char *file, const char *label, const char * const *words)
{
	char l[4200]; FILE *f = fopen(file, "r"); int i, hit;

	if (!f) { printf("| %s: not readable\n", label); return; }
	while (fgets(l, sizeof(l), f)) {
		l[strcspn(l, "\n")] = 0;
		for (i = 0, hit = !words; words && words[i]; i++) hit |= !!strstr(l, words[i]);
		if (hit) printf("| %s: %s\n", label, l);
	}
	fclose(f);
}
static void registers(const char *part)
{
	char f[80], l[4200]; int fd, n;

	snprintf(f, sizeof(f), SPEAKER "%s", part); fd = open(f, O_RDONLY); n = fd < 0 ? -1 : read(fd, l, sizeof(l) - 1);
	l[n > 0 ? n : 0] = 0; l[strcspn(l, "\n")] = 0; printf("state %s %s: %s\n", name, part, n > 0 ? l : "not readable");
	if (fd >= 0) close(fd);
}
/* the power switches of the sound card: in every folder "dapm" one file each, its first line says On or Off */
static void powered(const char *dir, int depth, int in)
{
	char p[600], l[300]; struct dirent *e; struct stat s; FILE *f; DIR *d = opendir(dir);

	while (d && depth < 6 && (e = readdir(d))) {
		if (e->d_name[0] == '.') continue;
		snprintf(p, sizeof(p), "%s/%s", dir, e->d_name);
		if (lstat(p, &s)) continue;
		if (S_ISDIR(s.st_mode)) { powered(p, depth + 1, !strcmp(e->d_name, "dapm")); continue; }
		if (!in || !(f = fopen(p, "r"))) continue;
		if (fgets(l, sizeof(l), f) && strstr(l, ": On")) { l[strcspn(l, "\n")] = 0; printf("| on: %s\n", l); }
		fclose(f);
	}
	if (d) closedir(d);
}
int main(int c, char **v)
{
	static const char * const clocks[] = { "LPASS_HW_", "_MCLK", "fsgen", " mclk", NULL }, * const pins[] = { "f100000", " gpio1 ", " gpio88 ", NULL };
	static const char * const pm[] = { "33f0000.codec", "3240000.codec", "3250000.soundwire-oneli" };
	char f[300]; struct dirent *e; DIR *d; unsigned i;

	if (c != 3) return 2;
	name = v[2]; setvbuf(stdout, NULL, _IOLBF, 0);
	registers("va"); registers("wsa"); registers("swr");
	snprintf(f, sizeof(f), "/proc/asound/card%s/pcm0p/sub0/status", v[1]); lines(f, "output", NULL);
	snprintf(f, sizeof(f), "/proc/asound/card%s/pcm0p/sub0/hw_params", v[1]); lines(f, "output", NULL);
	for (i = 0; i < 3; i++) { snprintf(f, sizeof(f), "/sys/bus/platform/devices/%s/power/runtime_status", pm[i]); lines(f, pm[i], NULL); }
	d = opendir("/sys/bus/soundwire/devices");
	while (d && (e = readdir(d))) if (!strncmp(e->d_name, "sdw:", 4)) { snprintf(f, sizeof(f), "/sys/bus/soundwire/devices/%s/status", e->d_name); lines(f, e->d_name, NULL); }
	if (d) closedir(d);
	lines("/sys/kernel/debug/gpio", "pins", pins); lines("/sys/kernel/debug/clk/clk_summary", "clock", clocks);
	powered("/sys/kernel/debug/asoc", 0, 0); return 0;
}
