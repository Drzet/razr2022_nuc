// SPDX-License-Identifier: GPL-2.0-only
/*
 * Read-only recorder for the Oneli flip pack: BQ27426 gauge (0x55) and
 * SGM41516D charger (0x6b). Runs from the ramdisk, before the ADSP starts.
 *
 *   flipdiag [--bus /dev/i2c-N] [--root DIR] [--samples N] [--screen FILE]
 *
 * Writes raw register values to stdout, one line per sample. flip-report
 * decodes them. The only bus operation in this file is an SMBus read, in xfer().
 *
 * Read-to-clear: charger register 0x09 keeps past faults until it is read. The
 * first sample reads it twice: f1 = history kept by the chip, f2 = faults that
 * are present now. After that it is read once a minute and always logged.
 * Registers 0x0c and 0x0e are left alone, no known driver relies on them.
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <linux/i2c.h>
#include <linux/i2c-dev.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

#define GAUGE 0x55
#define CHARGER 0x6b
#define FAULT 0x09

static const uint8_t gregs[] = { 0x02, 0x04, 0x06, 0x08, 0x0a, 0x0c, 0x0e, 0x10, 0x18, 0x1c, 0x1e, 0x20 };
static const uint8_t cregs[] = { 0x08, 0x0a, 0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x0b, 0x0d, 0x0f };
static const char *root = "";

static long long now_ms(void)
{
	struct timespec t;
	clock_gettime(CLOCK_BOOTTIME, &t);
	return t.tv_sec * 1000LL + t.tv_nsec / 1000000;
}

/* SMBus read of a byte (words = 0) or a little-endian word. Returns -errno on failure. */
static int xfer(int fd, uint8_t reg, int words)
{
	union i2c_smbus_data d;
	struct i2c_smbus_ioctl_data a = { .read_write = I2C_SMBUS_READ, .command = reg,
		.size = words ? I2C_SMBUS_WORD_DATA : I2C_SMBUS_BYTE_DATA, .data = &d };

	memset(&d, 0, sizeof(d));
	if (ioctl(fd, I2C_SMBUS, &a) < 0)
		return -errno;
	return words ? d.word : d.byte;
}

static int chip(const char *bus, int addr)
{
	int fd = open(bus, O_RDWR | O_CLOEXEC), e;

	if (fd < 0)
		return -errno;
	if (ioctl(fd, I2C_SLAVE, addr) < 0) {	/* refuses a chip that a driver owns */
		e = errno;
		close(fd);
		return -e;
	}
	return fd;
}

static int find_bus(char *out, size_t n)
{
	char p[PATH_MAX], l[PATH_MAX];
	DIR *d;
	struct dirent *e;
	int ok = 0;

	snprintf(p, sizeof(p), "%s/sys/bus/i2c/devices", root);
	d = opendir(p);
	while (d && !ok && (e = readdir(d))) {
		ssize_t k;

		if (strncmp(e->d_name, "i2c-", 4))
			continue;
		snprintf(p, sizeof(p), "%s/sys/bus/i2c/devices/%s/of_node", root, e->d_name);
		k = readlink(p, l, sizeof(l) - 1);
		if (k < 0)
			continue;
		l[k] = 0;
		if (!strcmp(strrchr(l, '/') ? strrchr(l, '/') + 1 : l, "i2c@988000")) {
			snprintf(out, n, "/dev/%s", e->d_name);
			ok = 1;
		}
	}
	if (d)
		closedir(d);
	return ok;
}

static int slurp(const char *path, char *b, size_t n)
{
	char p[PATH_MAX];
	int fd;
	ssize_t k;

	snprintf(p, sizeof(p), "%s%s", root, path);
	fd = open(p, O_RDONLY | O_CLOEXEC);
	if (fd < 0)
		return -errno;
	k = read(fd, b, n - 1);
	close(fd);
	if (k < 0)
		return -errno;
	while (k && (b[k - 1] == '\n' || b[k - 1] == ' '))
		k--;
	b[k] = 0;
	return k;
}

static void adsp(char *b, size_t n)
{
	char p[96], name[32];

	for (int i = 0; i < 8; i++) {
		snprintf(p, sizeof(p), "/sys/class/remoteproc/remoteproc%d/name", i);
		if (slurp(p, name, sizeof(name)) < 0 || strcmp(name, "adsp"))
			continue;
		snprintf(p, sizeof(p), "/sys/class/remoteproc/remoteproc%d/state", i);
		if (slurp(p, b, n) >= 0)
			return;
	}
	snprintf(b, n, "absent");
}

static void main_pack(void)
{
	static const char *const k[] = { "status", "capacity", "voltage_now", "current_now", "temp", "charge_counter",
		"charge_full", "charge_full_design", "cycle_count", "state_of_health", "model_name" };
	char p[128], v[96];

	printf("M t=%lld", now_ms());
	for (size_t i = 0; i < sizeof(k) / sizeof(*k); i++) {
		snprintf(p, sizeof(p), "/sys/class/power_supply/qcom-battmgr-bat/%s", k[i]);
		int r = slurp(p, v, sizeof(v));

		if (r < 0)
			printf("|%s=!%d", k[i], -r);
		else
			printf("|%s=%s", k[i], v);
	}
	snprintf(p, sizeof(p), "/sys/class/power_supply/qcom-battmgr-usb/online");
	printf("|usb_online=%s\n", slurp(p, v, sizeof(v)) < 0 ? "?" : v);
}

/* The two PMICs' own pin files. Never debug/gpio, which also reads the SoC pins. */
static void pins(void)
{
	static const struct { int pmic, pin; } w[] = { { 2, 2 }, { 3, 1 }, { 3, 3 } };
	static char b[8192];
	char p[PATH_MAX], tag[32];
	struct dirent *e;
	DIR *d;

	for (int i = 0; i < 3; i++) {
		snprintf(p, sizeof(p), "%s/sys/kernel/debug/pinctrl", root);
		snprintf(tag, sizeof(tag), ":pmic@%d:gpio@8800", w[i].pmic);
		d = opendir(p);
		p[0] = 0;
		while (d && !p[0] && (e = readdir(d)))
			if (strstr(e->d_name, tag))
				snprintf(p, sizeof(p), "/sys/kernel/debug/pinctrl/%s/pinconf-groups", e->d_name);
		if (d)
			closedir(d);
		snprintf(tag, sizeof(tag), "(gpio%d):", w[i].pin);
		int r = slurp(p, b, sizeof(b));
		char *s = r < 0 ? NULL : strstr(b, tag);

		if (s)
			s[strcspn(s, "\n")] = 0;
		printf("P t=%lld pmic@%d %s\n", now_ms(), w[i].pmic, s ? s : "unreadable");
	}
}

int main(int argc, char **argv)
{
	char bus[64] = "", st[32], line[160];
	const char *screen = NULL, *only = NULL;
	long samples = -1;
	int g, c, gv[sizeof(gregs)], cv[sizeof(cregs)];
	long long last_fault = 0, last_slow = -60000, last_screen = -60000, t0;

	for (int i = 1; i + 1 < argc; i += 2) {
		if (!strcmp(argv[i], "--bus")) only = argv[i + 1];
		else if (!strcmp(argv[i], "--root")) root = argv[i + 1];
		else if (!strcmp(argv[i], "--samples")) samples = atol(argv[i + 1]);
		else if (!strcmp(argv[i], "--screen")) screen = argv[i + 1];
		else return fprintf(stderr, "unknown option %s\n", argv[i]), 2;
	}
	setvbuf(stdout, NULL, _IOLBF, 0);
	t0 = now_ms();
	printf("V flipdiag 1 t=%lld\n", t0);
	pins();
	while (only ? !snprintf(bus, sizeof(bus), "%s", only) : !find_bus(bus, sizeof(bus))) {
		if (now_ms() - t0 > 10000) {
			printf("E t=%lld bus i2c@988000 not found\n", now_ms());
			return 1;
		}
		usleep(100000);
	}
	printf("B t=%lld %s\n", now_ms(), bus);

	for (long n = 0; samples < 0 || n < samples; n++) {
		long long t = now_ms();
		int f1 = -1, f2 = -1, bad = 0;

		adsp(st, sizeof(st));
		g = chip(bus, GAUGE);
		for (size_t i = 0; i < sizeof(gregs); i++)
			gv[i] = g < 0 ? g : xfer(g, gregs[i], 1);
		if (g >= 0)
			close(g);
		c = chip(bus, CHARGER);
		for (size_t i = 0; i < sizeof(cregs); i++)
			cv[i] = c < 0 ? c : xfer(c, cregs[i], 0);
		if (c >= 0 && (!n || t - last_fault >= 60000)) {
			f1 = xfer(c, FAULT, 0);
			if (!n)
				f2 = xfer(c, FAULT, 0);
			last_fault = t;
		}
		if (c >= 0)
			close(c);

		printf("S n=%ld t=%lld adsp=%s g=", n, t, st);
		for (size_t i = 0; i < sizeof(gregs); i++)
			printf(gv[i] < 0 ? "%s%02x:!%d" : "%s%02x:%04x", i ? "," : "", gregs[i], abs(gv[i]));
		printf(" c=");
		for (size_t i = 0; i < sizeof(cregs); i++)
			printf(cv[i] < 0 ? "%s%02x:!%d" : "%s%02x:%02x", i ? "," : "", cregs[i], abs(cv[i]));
		if (f1 >= 0) printf(" f1=%02x", f1);
		if (f2 >= 0) printf(" f2=%02x", f2);
		printf("\n");

		if (t - last_slow >= 30000) {
			main_pack();
			if (n)
				pins();
			last_slow = t;
		}

		/* One readable line for the phone's screen. Motorola's flip pack limits. */
		int mv = gv[1], ma = gv[7] < 0 ? 0 : (int16_t)gv[7], dc = gv[0] - 2731;
		const char *why = "";

		if (gv[1] < 0 || gv[7] < 0 || gv[0] < 0) why = "gauge not readable", bad = 1;
		else if (gv[2] >= 0 && (gv[2] & 0x20)) why = "gauge lost its setup", bad = 1;
		else if (mv > 4480) why = "voltage above 4.48 V", bad = 1;
		else if (ma > 1214) why = "current above 1214 mA", bad = 1;
		else if (ma > 0 && dc >= 450) why = "45 C or warmer", bad = 1;
		else if (ma > 0 && dc < 100) why = "colder than 10 C", bad = 1;
		snprintf(line, sizeof(line), "%s FLIP %d.%03d V %+d mA %d.%d C  %s", bad ? "*** UNPLUG NOW ***" : "ok",
			 mv < 0 ? 0 : mv / 1000, mv < 0 ? 0 : mv % 1000, ma, dc / 10, abs(dc % 10), why);
		if (screen && (bad || t - last_screen >= 10000) && t - last_screen >= 2000) {
			int fd = open(screen, O_WRONLY | O_APPEND | O_NOCTTY | O_CLOEXEC);

			if (fd >= 0) {
				dprintf(fd, "  %s\n", line);
				close(fd);
			}
			printf("L t=%lld %s\n", t, line);
			last_screen = t;
		}
		if (samples < 0 || n + 1 < samples)
			usleep((now_ms() - t0 < 60000 ? 1000 : 5000) * 1000);
	}
	return 0;
}
