#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/mount.h>
#include <sys/reboot.h>
static void show(const char *path, const char *tag)
{
	char buf[128] = {0};
	int fd = open(path, O_RDONLY);
	ssize_t n = fd >= 0 ? read(fd, buf, sizeof(buf) - 1) : -1;
	printf("%s: %s", tag, n > 0 ? buf : "unavailable\n");
	if (fd >= 0) close(fd);
}
int main(void)
{
	mount("sysfs", "/sys", "sysfs", 0, NULL);
	show("/sys/firmware/oneli_splash_probe", "PROBE");
	show("/sys/firmware/oneli_fdt_reason", "N1");
	fflush(stdout);
	sync();
	reboot(RB_POWER_OFF);
	for (;;) pause();
}
