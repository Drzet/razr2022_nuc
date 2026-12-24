// SPDX-License-Identifier: GPL-2.0-only
/*
 * Oneli ramdisk PID 1. USB is optional. rc.local starts oneli-up on
 * desktop images, which can request handoff to Debian via SIGHUP.
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

#define SAFETY_MIN 30
#define G "/cfg/usb_gadget/oneli"

static void klog(const char *fmt, ...)
{
	char b[256]; va_list ap; va_start(ap, fmt);
	int n = vsnprintf(b, sizeof(b), fmt, ap); va_end(ap);
	int fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
	if (fd >= 0) { (void)!write(fd, b, n > 0 && n < (int)sizeof(b) ? n : 0); close(fd); }
}

static int put(const char *path, const char *val)
{
	int fd = open(path, O_WRONLY | O_CLOEXEC);
	ssize_t n = fd < 0 ? -1 : write(fd, val, strlen(val));
	if (n != (ssize_t)strlen(val))
		klog("oneli-shell: write %s failed: %s\n", path, n < 0 ? strerror(errno) : "short write");
	if (fd >= 0) close(fd);
	return n == (ssize_t)strlen(val);
}

/* Find a module file anywhere under dir (ramdisk only). */
static int find(const char *dir, const char *name, char *out, size_t n, int depth)
{
	DIR *d = opendir(dir); struct dirent *e; int found = 0;
	if (!d || depth > 8) { if (d) closedir(d); return 0; }
	while (!found && (e = readdir(d))) {
		if (e->d_name[0] == '.') continue;
		char p[512]; snprintf(p, sizeof(p), "%s/%s", strcmp(dir, "/") ? dir : "", e->d_name);
		if (!strncmp(p, "/proc", 5) || !strncmp(p, "/sys", 4) || !strncmp(p, "/dev", 4) || !strncmp(p, "/cfg", 4)) continue;
		struct stat st; if (lstat(p, &st)) continue;
		if (S_ISDIR(st.st_mode)) found = find(p, name, out, n, depth + 1);
		else if (!strcmp(e->d_name, name)) { snprintf(out, n, "%s", p); found = 1; }
	}
	closedir(d); return found;
}

static void load(const char *name)
{
	char p[512];
	if (!find("/", name, p, sizeof(p), 0)) { klog("oneli-shell: module %s not found\n", name); return; }
	int fd = open(p, O_RDONLY | O_CLOEXEC);
	if (fd < 0 || syscall(SYS_finit_module, fd, "", 0)) {
		if (errno != EEXIST) klog("oneli-shell: load %s: %s\n", p, strerror(errno));
	} else klog("oneli-shell: loaded %s\n", p);
	if (fd >= 0) close(fd);
}

static int have_ncm, gadget_bound;

static int first_udc(char *out, size_t n)
{
	DIR *d = opendir("/sys/class/udc"); struct dirent *e; int ok = 0;
	while (d && (e = readdir(d))) if (e->d_name[0] != '.') { snprintf(out, n, "%s\n", e->d_name); ok = 1; break; }
	if (d) closedir(d);
	return ok;
}

static void gadget(void)
{
	mkdir("/cfg", 0755);
	if (mount("configfs", "/cfg", "configfs", 0, NULL) && errno != EBUSY) klog("oneli-shell: configfs: %s\n", strerror(errno));
	mkdir(G, 0755);
	put(G "/idVendor", "0x1209\n");
	put(G "/idProduct", "0x0001\n");
	put(G "/bcdUSB", "0x0200\n");
	mkdir(G "/strings/0x409", 0755);
	put(G "/strings/0x409/manufacturer", "oneli\n");
	put(G "/strings/0x409/product", "oneli native shell\n");
	put(G "/strings/0x409/serialnumber", "oneli-native\n");
	mkdir(G "/functions/acm.GS0", 0755);
	mkdir(G "/configs/c.1", 0755);
	mkdir(G "/configs/c.1/strings/0x409", 0755);
	put(G "/configs/c.1/strings/0x409/configuration", "ACM shell\n");
	put(G "/configs/c.1/MaxPower", "500\n");
	if (symlink(G "/functions/acm.GS0", G "/configs/c.1/acm.GS0") && errno != EEXIST)
		klog("oneli-shell: link acm: %s\n", strerror(errno));
	if (!access("/sys/module/usb_f_ncm", F_OK)) {
		mkdir(G "/functions/ncm.usb0", 0755);
		/* Fixed locally administered MACs so host config stays stable. */
		put(G "/functions/ncm.usb0/dev_addr", "02:0e:11:00:00:01\n");
		put(G "/functions/ncm.usb0/host_addr", "02:0e:11:00:00:02\n");
		if (symlink(G "/functions/ncm.usb0", G "/configs/c.1/ncm.usb0") && errno != EEXIST)
			klog("oneli-shell: link ncm: %s\n", strerror(errno));
		else have_ncm = 1;
	}
	char udc[128];
	/* 25 s: covers a deferred dwc3 probe that waits out deferred_probe_timeout. */
	for (int i = 0; i < 250 && !first_udc(udc, sizeof(udc)); i++) usleep(100000);
	if (!first_udc(udc, sizeof(udc))) {
		klog("oneli-shell: no UDC, continuing without gadget\n");
		return;
	}
	if (!put(G "/UDC", udc)) return;
	gadget_bound = 1;
	klog("oneli-shell: gadget bound to %s", udc);
}

static void rc_local(void)
{
	if (access("/etc/rc.local", X_OK)) return;
	pid_t p = fork();
	if (p == 0) {
		char *a[] = { "sh", "/etc/rc.local", !gadget_bound ? "none" : have_ncm ? "ncm" : "acm", NULL };
		char *env[] = { "PATH=/bin:/sbin", "HOME=/root", NULL };
		execve("/bin/sh", a, env); _exit(127);
	}
	if (p < 0) { klog("oneli-shell: fork rc.local: %s\n", strerror(errno)); return; }
	int st;
	while (waitpid(p, &st, 0) < 0)
		if (errno != EINTR) return;
	klog("oneli-shell: rc.local exit %d\n", WIFEXITED(st) ? WEXITSTATUS(st) : -1);
}

static void on_signal(int sig)
{
	/*
	 * Forked children keep this handler until exec. The serial shell child can
	 * still be waiting for ttyGS0 at the handoff; its SIGTERM must end the
	 * child, not restart the phone.
	 */
	if (getpid() != 1) _exit(128 + sig);
	klog("oneli-shell: signal %d, %s\n", sig, sig == SIGUSR2 ? "poweroff" : "reboot");
	sync(); sleep(1);
	reboot(sig == SIGUSR2 ? RB_POWER_OFF : RB_AUTOBOOT);
}

static volatile sig_atomic_t want_handoff;
static void on_hup(int sig) { (void)sig; want_handoff = 1; }

/* Keep both sinks across MS_MOVE and chroot. Successful exec closes them. */
static int console_fd = -1, log_fd = -1;

static void report_error(const char *stage, int err)
{
	const char *fmt = "oneli-shell: %s: %s (errno %d)\n";
	if (console_fd >= 0) dprintf(console_fd, fmt, stage, strerror(err), err);
	if (log_fd >= 0) dprintf(log_fd, fmt, stage, strerror(err), err);
}

static _Noreturn void stop_handoff(const char *stage)
{
	report_error(stage, errno);
	sync();
	/* No usable RAM shell after teardown. Keep PID 1 alive. */
	for (;;) {
		if (waitpid(-1, NULL, 0) < 0 && errno == ECHILD) pause();
	}
}

/*
 * Hand PID 1 over to Debian's systemd on the persistent root at /debian
 * (requested by oneli-up with SIGHUP once the hardware is up). Like
 * switch_root: stop everything we started, move the API mounts and the
 * firmware mount into the new root, make it / and exec systemd.
 */
static void handoff(void)
{
	static const char *mv[] = { "/dev", "/proc", "/sys", "/run", "/mnt/fw", NULL };
	char p[64];
	want_handoff = 0;
	int flags = O_WRONLY | O_CLOEXEC | O_NOCTTY | O_NONBLOCK;
	console_fd = open("/dev/tty1", flags);
	log_fd = open("/dev/kmsg", flags);
	if (access("/debian/lib/systemd/systemd", X_OK)) {
		report_error("systemd unavailable, staying in ramdisk", errno);
		if (console_fd >= 0) close(console_fd);
		if (log_fd >= 0) close(log_fd);
		return;
	}
	klog("oneli-shell: handing over to Debian systemd\n");
	kill(-1, SIGTERM); sleep(1); kill(-1, SIGKILL);
	while (waitpid(-1, NULL, WNOHANG) > 0) ;
	for (int i = 0; mv[i]; i++) {
		snprintf(p, sizeof(p), "/debian%s", mv[i]); mkdir(p, 0755);
		if (mount(mv[i], p, NULL, MS_MOVE, NULL)) report_error(p, errno);
	}
	umount2("/tmp", MNT_DETACH);
	if (chdir("/debian")) stop_handoff("stopped at chdir /debian");
	if (mount(".", "/", NULL, MS_MOVE, NULL)) stop_handoff("stopped at root move");
	if (chroot(".")) stop_handoff("stopped at chroot");
	if (chdir("/")) stop_handoff("stopped at chdir /");
	char *a[] = { "/lib/systemd/systemd", NULL };
	char *env[] = { "PATH=/usr/sbin:/usr/bin:/sbin:/bin", "HOME=/root", "TERM=linux", NULL };
	execve(a[0], a, env);
	stop_handoff("stopped at exec systemd");
}

static void safety_timer(void)
{
	pid_t p = fork();
	if (p == 0) {
		sleep(SAFETY_MIN * 60);
		/* Charger mode (oneli-charger) owns power-off/reboot itself. */
		while (!access("/run/oneli-no-safety", F_OK)) sleep(60);
		klog("oneli-shell: %d min safety timer expired\n", SAFETY_MIN);
		sync(); reboot(RB_AUTOBOOT); _exit(0);
	}
}

#ifndef ONELI_RELEASE
static pid_t run_shell(void)
{
	pid_t p = fork();
	if (p) return p;
	setsid();
	int fd = -1;
	for (int i = 0; i < 300 && (fd = open("/dev/ttyGS0", O_RDWR | O_NOCTTY)) < 0; i++) usleep(100000);
	if (fd < 0) _exit(2);
	ioctl(fd, TIOCSCTTY, 0);
	struct termios t; if (!tcgetattr(fd, &t)) { cfmakeraw(&t);
		t.c_iflag = ICRNL; t.c_oflag = OPOST | ONLCR; t.c_lflag = ISIG | ICANON | ECHO | ECHOE | ECHOK | IEXTEN;
		t.c_cc[VMIN] = 1; t.c_cc[VTIME] = 0; tcsetattr(fd, TCSANOW, &t); }
	for (int i = 0; i < 3; i++) dup2(fd, i);
	if (fd > 2) close(fd);
	static const char banner[] = "\r\noneli native Linux RAM shell. Root.\r\n";
	(void)!write(1, banner, sizeof(banner) - 1);
	char *argv[] = { "sh", "-l", NULL };
	char *env[] = { "PATH=/bin:/sbin", "HOME=/root", "TERM=vt100", "PS1=oneli:\\w# ", "ENV=/etc/profile", NULL };
	execve("/bin/sh", argv, env);
	_exit(127);
}

#endif

int main(void)
{
	if (getpid() != 1) return 1;
	mount("proc", "/proc", "proc", 0, NULL);
	mount("sysfs", "/sys", "sysfs", 0, NULL);
	mount("devtmpfs", "/dev", "devtmpfs", 0, "mode=0755");
	mkdir("/dev/pts", 0755); mount("devpts", "/dev/pts", "devpts", 0, NULL);
	mkdir("/tmp", 01777); mount("tmpfs", "/tmp", "tmpfs", 0, "mode=1777");
	mkdir("/run", 0755); mount("tmpfs", "/run", "tmpfs", 0, "mode=0755");
	mkdir("/root", 0700);
	mount("debugfs", "/sys/kernel/debug", "debugfs", 0, NULL);
	mount("configfs", "/sys/kernel/config", "configfs", 0, NULL);
	klog("oneli-shell: init started\n");

	/* BusyBox applet links, created at runtime in RAM. */
	pid_t b = fork();
	if (b == 0) { char *a[] = { "busybox", "--install", "-s", "/bin", NULL }; execv("/bin/busybox", a); _exit(127); }
	if (b > 0) waitpid(b, NULL, 0);

	load("libcomposite.ko"); load("u_serial.ko"); load("usb_f_acm.ko");
	load("u_ether.ko"); load("usb_f_ncm.ko");
	/*
	 * With USB 3 enabled (patch 0019) DWC3 needs the QMP combo PHY as its
	 * usb3-phy; it is a module, so load it (and its deps) before waiting for
	 * the UDC.
	 * Harmless without 0019: dp-up loads it later anyway.
	 */
	pid_t m = fork();
	if (m == 0) { char *a[] = { "modprobe", "phy-qcom-qmp-combo", NULL }; char *e[] = { "PATH=/bin", NULL }; execve("/bin/modprobe", a, e); _exit(127); }
	if (m > 0) waitpid(m, NULL, 0);
	if (access("/bin/oneli-up", F_OK) && errno == ENOENT) safety_timer();
	gadget();

	/* busybox reboot/poweroff signal PID 1: TERM = reboot, USR2 = poweroff. */
	signal(SIGTERM, on_signal);
	signal(SIGUSR2, on_signal);
	signal(SIGUSR1, on_signal);
	struct sigaction sa; memset(&sa, 0, sizeof(sa)); sa.sa_handler = on_hup;
	sigaction(SIGHUP, &sa, NULL);   /* rc_local retries waitpid on EINTR. */

	rc_local();
	pid_t sh = -1;
	for (;;) {
		if (want_handoff) handoff();
#ifndef ONELI_RELEASE
		if (gadget_bound && sh < 0) sh = run_shell();
#endif
		pid_t w;
		while ((w = waitpid(-1, NULL, WNOHANG)) > 0)
			if (w == sh) sh = -1;
		/* Bound the race between checking want_handoff and sleeping. */
		if (!want_handoff) sleep(1);
	}
}
