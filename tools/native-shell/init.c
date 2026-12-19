// SPDX-License-Identifier: GPL-2.0-only
/*
 * oneli native RAM shell PID 1 (owner-directed, RAM-only).
 * Mounts proc/sys/dev/tmp, loads the USB ACM gadget modules shipped in the
 * ramdisk, binds a CDC-ACM gadget, and runs a root BusyBox shell on ttyGS0.
 * If usb_f_ncm.ko is present, an NCM network function is added to the same
 * configuration and /etc/rc.local (in the ramdisk) brings up usb0 + dropbear.
 * Safety: the phone reboots after SAFETY_MIN minutes regardless, and when
 * reboot/poweroff is run (signals to PID 1). The ACM shell respawns when USB
 * is unplugged. Nothing is mounted from storage.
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

static void put(const char *path, const char *val)
{
	int fd = open(path, O_WRONLY | O_CLOEXEC);
	if (fd < 0 || write(fd, val, strlen(val)) < 0) klog("oneli-shell: write %s failed: %s\n", path, strerror(errno));
	if (fd >= 0) close(fd);
}

static void die_reboot(const char *why)
{
	klog("oneli-shell: %s, rebooting\n", why);
	sync(); sleep(2); reboot(RB_AUTOBOOT);
	for (;;) pause();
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

static int have_ncm;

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
	if (!first_udc(udc, sizeof(udc))) die_reboot("no UDC");
	put(G "/UDC", udc);
	klog("oneli-shell: gadget bound to %s", udc);
}

static void rc_local(void)
{
	if (access("/etc/rc.local", X_OK)) return;
	pid_t p = fork();
	if (p == 0) {
		char *a[] = { "sh", "/etc/rc.local", have_ncm ? "ncm" : "acm", NULL };
		char *env[] = { "PATH=/bin:/sbin", "HOME=/root", NULL };
		execve("/bin/sh", a, env); _exit(127);
	}
	if (p > 0) { int st; waitpid(p, &st, 0); klog("oneli-shell: rc.local exit %d\n", WIFEXITED(st) ? WEXITSTATUS(st) : -1); }
}

static void on_signal(int sig)
{
	klog("oneli-shell: signal %d, %s\n", sig, sig == SIGUSR2 ? "poweroff" : "reboot");
	sync(); sleep(1);
	reboot(sig == SIGUSR2 ? RB_POWER_OFF : RB_AUTOBOOT);
}

static volatile sig_atomic_t want_handoff;
static void on_hup(int sig) { (void)sig; want_handoff = 1; }

/*
 * Hand PID 1 over to Debian's systemd on the persistent root at /debian
 * (requested by oneli-up with SIGHUP once the hardware is up). Like
 * switch_root: stop everything we started, move the API mounts and the
 * firmware mount into the new root, make it / and exec systemd. Any failure
 * before the exec returns to the RAM shell; a failed exec reboots.
 */
static void handoff(void)
{
	static const char *mv[] = { "/dev", "/proc", "/sys", "/run", "/mnt/fw", NULL };
	char p[64];
	want_handoff = 0;
	if (access("/debian/lib/systemd/systemd", X_OK)) { klog("oneli-shell: no /debian systemd, staying\n"); return; }
	klog("oneli-shell: handing over to Debian systemd\n");
	kill(-1, SIGTERM); sleep(1); kill(-1, SIGKILL);
	while (waitpid(-1, NULL, WNOHANG) > 0) ;
	for (int i = 0; mv[i]; i++) {
		snprintf(p, sizeof(p), "/debian%s", mv[i]); mkdir(p, 0755);
		if (mount(mv[i], p, NULL, MS_MOVE, NULL)) klog("oneli-shell: move %s: %s\n", mv[i], strerror(errno));
	}
	umount2("/tmp", MNT_DETACH);
	if (chdir("/debian") || mount(".", "/", NULL, MS_MOVE, NULL) || chroot(".") || chdir("/")) {
		klog("oneli-shell: switch to /debian failed: %s, rebooting\n", strerror(errno));
		sync(); sleep(2); reboot(RB_AUTOBOOT);
	}
	char *a[] = { "/lib/systemd/systemd", NULL };
	char *env[] = { "PATH=/usr/sbin:/usr/bin:/sbin:/bin", "HOME=/root", "TERM=linux", NULL };
	execve(a[0], a, env);
	klog("oneli-shell: exec systemd failed: %s, rebooting\n", strerror(errno));
	sync(); sleep(2); reboot(RB_AUTOBOOT);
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
	static const char banner[] = "\r\noneli native Linux RAM shell. Root, RAM only, nothing mounted from storage.\r\n"
		"SSH (if NCM): ssh root@172.16.42.1, blank password. 'reboot' returns to stock. Safety reboot after 30 min.\r\n";
	(void)!write(1, banner, sizeof(banner) - 1);
	char *argv[] = { "sh", "-l", NULL };
	char *env[] = { "PATH=/bin:/sbin", "HOME=/root", "TERM=vt100", "PS1=oneli:\\w# ", "ENV=/etc/profile", NULL };
	execve("/bin/sh", argv, env);
	_exit(127);
}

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
	 * the UDC, or the gadget never appears and we reboot with "no UDC".
	 * Harmless without 0019: dp-up loads it later anyway.
	 */
	pid_t m = fork();
	if (m == 0) { char *a[] = { "modprobe", "phy-qcom-qmp-combo", NULL }; char *e[] = { "PATH=/bin", NULL }; execve("/bin/modprobe", a, e); _exit(127); }
	if (m > 0) waitpid(m, NULL, 0);
	safety_timer();
	gadget();
	rc_local();

	/* busybox reboot/poweroff signal PID 1: TERM = reboot, USR2 = poweroff. */
	signal(SIGTERM, on_signal);
	signal(SIGUSR2, on_signal);
	signal(SIGUSR1, on_signal);
	struct sigaction sa; memset(&sa, 0, sizeof(sa)); sa.sa_handler = on_hup;
	sigaction(SIGHUP, &sa, NULL);   /* no SA_RESTART: wait() returns EINTR */

#ifdef ONELI_RELEASE
	/*
	 * Release build: no shell on the USB serial gadget. PID 1 only reaps
	 * children and waits for oneli-up's SIGHUP (handoff) or reboot/poweroff
	 * signals; the 1 s poll covers a SIGHUP that arrives between checks.
	 */
	for (;;) {
		int st;
		pid_t w = wait(&st);
		if (want_handoff) handoff();
		if (w < 0 && errno == ECHILD) sleep(1);
	}
#endif
	/*
	 * Respawn the ACM shell forever. Unplugging USB hangs up ttyGS0 and
	 * the shell exits; that must not reboot the phone (USB-C host tests
	 * unplug on purpose). Reboot only via reboot/poweroff or the timer.
	 */
	for (;;) {
		pid_t sh = run_shell(); int st;
		for (;;) {
			pid_t w = wait(&st);
			if (want_handoff) handoff();
			if (w == sh) break;
			if (w < 0 && errno == ECHILD) break;
		}
		klog("oneli-shell: ACM shell ended, respawning\n");
		sleep(1);
	}
}
