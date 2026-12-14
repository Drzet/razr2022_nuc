// SPDX-License-Identifier: MIT
/*
 * PID 1 for the Oneli ABL-sink acceptance trial. Static, no libc beyond
 * syscalls wrappers. Reports through the reboot delay, the only channel
 * proven on the handset (Tests 5-9):
 *
 *   class A  90 s  our tree arrived (marker) and stock overlays wrote into the sink
 *   class B 150 s  our tree arrived, sink untouched (overlays skipped or none applied)
 *   class C 210 s  device tree readable but marker absent: the loader used another tree
 *   class D 270 s  /sys/firmware/devicetree unreadable
 *
 * Then reboot(RB_AUTOBOOT) back to stock Android on slot A. With
 * "abl_probe_test" on the command line every delay is 1 s (emulator tests).
 */
#include <dirent.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>

#define DT "/sys/firmware/devicetree/base"
#define SINK DT "/oneli-abl-overlay-sink"
#define MARKER DT "/oneli,abl-sink-marker"

static int read_file(const char *path, char *buf, size_t len)
{
	int fd = open(path, O_RDONLY | O_CLOEXEC);
	ssize_t n;

	if (fd < 0)
		return -1;
	n = read(fd, buf, len - 1);
	close(fd);
	if (n < 0)
		return -1;
	buf[n] = 0;
	return (int)n;
}

/* Entries in the sink other than the ones prepare created. */
static int sink_writes(void)
{
	DIR *d = opendir(SINK);
	struct dirent *e;
	int n = 0;

	if (!d)
		return -1;
	while ((e = readdir(d))) {
		if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, "..") ||
		    !strcmp(e->d_name, "name") || !strcmp(e->d_name, "phandle") ||
		    !strcmp(e->d_name, "linux,phandle"))
			continue;
		n++;
	}
	closedir(d);
	return n;
}

static void say(const char *msg)
{
	int fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);

	if (fd >= 0) {
		(void)!write(fd, msg, strlen(msg));
		close(fd);
	}
	fputs(msg, stdout);
	fflush(stdout);
}

int main(void)
{
	char buf[256], msg[128];
	struct stat st;
	unsigned int delay;
	char cls;
	int test = 0, writes;

	if (getpid() != 1)
		return 1;
	mount("proc", "/proc", "proc", 0, NULL);
	mount("sysfs", "/sys", "sysfs", 0, NULL);
	if (read_file("/proc/cmdline", buf, sizeof(buf)) > 0 && strstr(buf, "abl_probe_test"))
		test = 1;

	if (stat(DT, &st) != 0) {
		cls = 'D'; delay = 270;
	} else if (read_file(MARKER, buf, sizeof(buf)) == 3 && !memcmp(buf, "v1", 3)) {
		writes = sink_writes();
		if (writes > 0) {
			cls = 'A'; delay = 90;
		} else {
			cls = 'B'; delay = 150;
		}
	} else {
		cls = 'C'; delay = 210;
	}
	snprintf(msg, sizeof(msg), "abl-probe: class %c delay %u\n", cls, delay);
	say(msg);
	sleep(test ? 1 : delay);
	sync();
	reboot(RB_AUTOBOOT);
	for (;;)
		pause();
}
