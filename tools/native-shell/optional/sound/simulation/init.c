// SPDX-License-Identifier: GPL-2.0-only
/*
 * PID 1 in QEMU: loads the audio drivers all at once in a changing order, as at boot, then does what a desktop does,
 * with the real alsa-lib and our profile: opens the devices of the profile, fills the whole buffer, starts, plays.
 */
#include <alsa/asoundlib.h>
#include <alsa/use-case.h>
#include <dirent.h>
#include <fcntl.h>
#include <math.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <termios.h>
#define ADSP "/sys/module/fake_adsp/parameters/"
static int bad; static const char *cs; static snd_use_case_mgr_t *uc;
static int put(const char *f, const char *t) { int fd = open(f, O_WRONLY), r; if (fd < 0) return -errno; r = write(fd, t, strlen(t)) < 0 ? -errno : 0; close(fd); return r; }
static void show(const char *f) { char b[4000]; int fd = open(f, O_RDONLY), n = fd < 0 ? 0 : read(fd, b, sizeof(b) - 1); b[n > 0 ? n : 0] = 0; printf("T %s: %s\n", f, b); if (fd >= 0) close(fd); }
static void want(const char *what, int got, int exp) { printf("T %-46s %d%s\n", what, got, got == exp ? "" : "  WRONG"); bad += got != exp; }
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static int load(const char *n, const char *a) { char f[140]; int fd, r; snprintf(f, sizeof(f), "/%s.ko", n); fd = open(f, O_RDONLY); if (fd < 0) return -errno; r = syscall(SYS_finit_module, fd, a, 0) ? -errno : 0; close(fd); return r == -EEXIST ? 0 : r; }
/* like modprobe: a module with all it needs, from the list made by run */
static int probe(const char *n) { char f[140], l[100]; int r = 0; FILE *q; snprintf(f, sizeof(f), "/deps/%s", n); q = fopen(f, "r"); if (!q) return -ENOENT; while (fgets(l, sizeof(l), q)) { l[strcspn(l, "\n")] = 0; r = load(l, ""); if (r) printf("T %s for %s: %d WRONG\n", l, n, r); } fclose(q); return r; }
static int card(int secs) { double t = now(); while (access("/sys/class/sound/card0", F_OK) && now() - t < secs) usleep(100000); return !access("/sys/class/sound/card0", F_OK); }
static int opened(int secs) { double t = now(); int r; do { r = snd_use_case_mgr_open(&uc, "hw:0"); } while (r < 0 && now() - t < secs && !usleep(200000)); return r; }
static int verb(void) { int r = opened(1); if (r < 0) { printf("T profile: %s\n", snd_strerror(r)); return r; } return snd_use_case_set(uc, "_verb", "HiFi"); }
static int dev(const char *d, int on) { return snd_use_case_set(uc, on ? "_enadev" : "_disdev", d); }
static const char *val(const char *what, const char *d) { char id[80]; const char *v = NULL; snprintf(id, sizeof(id), "=%s/%s/HiFi", what, d); return snd_use_case_get(uc, id, &v) < 0 ? "none" : v; }
/* a desktop server: the whole buffer is filled, then the stream is started. Gives 0, or the error */
static int stream(const char *d, int rec, int period, double secs, int stay, int left, int right)
{
	snd_pcm_t *p = NULL; snd_pcm_hw_params_t *h; snd_pcm_sw_params_t *s; static short b[8192 * 2]; int r, i; long n = 0; double t; const char *name = val(rec ? "CapturePCM" : "PlaybackPCM", d); unsigned per = 4; snd_pcm_uframes_t ps = period;

	if ((r = snd_pcm_open(&p, name, rec ? SND_PCM_STREAM_CAPTURE : SND_PCM_STREAM_PLAYBACK, 0)) < 0) goto out;
	snd_pcm_hw_params_alloca(&h); snd_pcm_sw_params_alloca(&s); snd_pcm_hw_params_any(p, h);
	if ((r = snd_pcm_hw_params_set_access(p, h, SND_PCM_ACCESS_MMAP_INTERLEAVED)) < 0 || (r = snd_pcm_hw_params_set_format(p, h, SND_PCM_FORMAT_S16_LE)) < 0
	    || (r = snd_pcm_hw_params_set_channels(p, h, 2)) < 0 || (r = snd_pcm_hw_params_set_rate(p, h, 48000, 0)) < 0
	    || (r = snd_pcm_hw_params_set_period_size_near(p, h, &ps, 0)) < 0 || (r = snd_pcm_hw_params_set_periods_near(p, h, &per, 0)) < 0 || (r = snd_pcm_hw_params(p, h)) < 0) goto out;
	period = ps; printf("T %s: period %d, %u of them\n", d, period, per); snd_pcm_sw_params_current(p, s); snd_pcm_sw_params_set_start_threshold(p, s, 0x7fffffff); snd_pcm_sw_params_set_avail_min(p, s, ps);
	if ((r = snd_pcm_sw_params(p, s)) < 0 || (r = snd_pcm_prepare(p)) < 0) goto out;
	t = now(); if (rec && (r = snd_pcm_start(p)) < 0) goto out;
	for (; n < secs * 48000; n += period) {
		for (i = 0; !rec && i < period; i++) { b[2 * i] = left * sin(2 * M_PI * 1000 * (n + i) / 48000); b[2 * i + 1] = right * sin(2 * M_PI * 1000 * (n + i) / 48000); }
		if (!rec && n == (long)period * per) { double u = now(); if ((r = snd_pcm_start(p)) < 0) goto out; u = now() - u; printf("T started in %s, %.0f ms\n", u < 1.5 ? "time" : "MORE THAN 1.5 s", u * 1000); t = now(); }
		r = rec ? snd_pcm_mmap_readi(p, b, period) : snd_pcm_mmap_writei(p, b, period); if (r < 0) goto out;
		if (r != period) { r = -EIO; goto out; }
	}
	t = now() - t; r = 0; printf("T %s: %ld frames in %.0f %% of the time\n", d, n, 100 * t * 48000 / n); if (stay) { sleep(stay); snd_pcm_start(p); }
out:	if (r) printf("T %s: %s\n", d, snd_strerror(r));
	if (p) snd_pcm_close(p);
	return r;
}
static int is(const char *c) { return !strncmp(cs, c, strlen(c)); }
static int jack(void) { snd_ctl_t *c; snd_ctl_elem_value_t *v; int r = -1; if (snd_ctl_open(&c, "hw:0", 0) < 0) return -1; snd_ctl_elem_value_alloca(&v); snd_ctl_elem_value_set_interface(v, SND_CTL_ELEM_IFACE_CARD); snd_ctl_elem_value_set_name(v, "DP0 Jack"); if (!snd_ctl_elem_read(c, v)) r = snd_ctl_elem_value_get_boolean(v, 0); snd_ctl_close(c); return r; }
static int ctl(const char *n, long value, int write)	/* a level, read or written past the profile */
{
	snd_ctl_t *c; snd_ctl_elem_value_t *v; int r; if (snd_ctl_open(&c, "hw:0", 0) < 0) return -1; snd_ctl_elem_value_alloca(&v); snd_ctl_elem_value_set_interface(v, SND_CTL_ELEM_IFACE_MIXER); snd_ctl_elem_value_set_name(v, n);
	snd_ctl_elem_read(c, v); if (write) { snd_ctl_elem_value_set_integer(v, 0, value); r = snd_ctl_elem_write(c, v); r = r < 0 ? r : 0; } else r = snd_ctl_elem_value_get_integer(v, 0);
	snd_ctl_close(c); return r;
}
/* the chip ID of both amplifiers, from the amplifiers: 1 if it is right */
static int ids(const char *when)
{
	int a, ok = 0, fd, n; char f[200], l[37]; unsigned r[4], id[4];
	for (a = 1; a <= 2; a++) {	/* a line is 9 characters, one for every address from 0 on: only these four are read, as in ../phone */
		memset(id, 0, sizeof(id)); memset(l, 0, sizeof(l)); snprintf(f, sizeof(f), "/sys/bus/soundwire/devices/sdw:0:0:0217:0202:00:%d/power/control", a); put(f, "on");
		snprintf(f, sizeof(f), "/sys/kernel/debug/regmap/sdw:0:0:0217:0202:00:%d/registers", a); fd = open(f, O_RDONLY); n = pread(fd, l, 36, 0x3401 * 9L); close(fd);
		n = sscanf(l, "%x: %x %x: %x %x: %x %x: %x", r, id, r + 1, id + 1, r + 2, id + 2, r + 3, id + 3) == 8 && r[0] == 0x3401 && r[3] == 0x3404;
		printf("T chip ID %s, amplifier %d: %02x %02x %02x %02x%s\n", when, a, id[0], id[1], id[2], id[3], n ? "" : " UNREADABLE"); ok += n && id[2] == 2 && id[3] == 2;
		snprintf(f, sizeof(f), "/sys/bus/soundwire/devices/sdw:0:0:0217:0202:00:%d/power/control", a); put(f, "auto");
	}
	return ok == 2;
}
static void pins(void) { char b[4000]; int fd = open("/sys/bus/soundwire/devices", O_RDONLY | O_DIRECTORY); DIR *d = fd < 0 ? NULL : fdopendir(fd); struct dirent *e; while (d && (e = readdir(d))) if (!strncmp(e->d_name, "sdw:", 4)) { snprintf(b, sizeof(b), "/sys/bus/soundwire/devices/%s/status", e->d_name); show(b); } }
int main(void)
{
	char l[100], *a = getenv("FAKE"), *k; char drv[20][60]; int n = 0, i, j, s, seed = atoi(getenv("SEED") ?: "1"); pid_t p[20], q; FILE *f; static const char *mics[] = { "Mic5", "Mic3", "Mic1" };

	mount("p", "/proc", "proc", 0, 0); mount("s", "/sys", "sysfs", 0, 0); mount("d", "/dev", "devtmpfs", 0, 0); mount("g", "/sys/kernel/debug", "debugfs", 0, 0);
	setvbuf(stdout, 0, _IONBF, 0); cs = getenv("CASE") ?: "x"; for (k = a; k && *k; k++) if (*k == ',') *k = ' ';
	setenv("ALSA_CONFIG_UCM2", "/ucm2", 1); put("/sys/module/firmware_class/parameters/path", "/fw");
	if (is("mono")) { mkdir("/etc", 0755); mkdir("/etc/oneli", 0755); close(open("/etc/oneli/speaker-mono", O_CREAT | O_WRONLY, 0644)); }
	for (f = fopen("/hw", "r"); fgets(l, sizeof(l), f);) { l[strcspn(l, "\n")] = 0; want(l, load(l, strcmp(l, "fake-adsp") ? "" : a && *a != '-' ? a : ""), 0); }
	for (f = fopen("/drivers", "r"); fgets(l, sizeof(l), f); n++) { l[strcspn(l, "\n")] = 0; strcpy(drv[n], l); }
	if (strstr(cs, "awake")) want("bus told to stay awake", put("/sys/bus/platform/devices/3250000.soundwire/power/control", "on"), 0);	/* as ../phone awake, before the driver is there */
	srand(seed); for (i = n - 1; i > 0; i--) { char t[60]; j = rand() % (i + 1); strcpy(t, drv[i]); strcpy(drv[i], drv[j]); strcpy(drv[j], t); }
	for (i = 0; i < n; i++) { if (!(p[i] = fork())) _exit(probe(drv[i]) ? 1 : 0); usleep(rand() % 40000); }
	for (i = 0; i < n; i++) { waitpid(p[i], &s, 0); if (s) want(drv[i], s, 0); }
	if (is("refused")) { sleep(8); show("/sys/kernel/debug/devices_deferred"); printf("T card: %d\n", card(1)); goto end; }
	want("card", card(20), 1); show("/proc/asound/cards"); show("/proc/asound/pcm"); sleep(5); pins();
	want("profile", verb(), 0);
	if (is("bus")) {	/* the bus has slept since the card came. Every step begins after a pause that lets it sleep again */
		want("chip IDs after a pause", ids("after a pause"), 1); sleep(6);
		want("speaker on", dev("Speaker", 1), 0);
		for (i = 0; i < 3; i++) { want("tone", stream("Speaker", 0, 1024, 1.5, 0, 14637, 14637), 0); pins(); want("chip IDs", ids("after a tone"), 1); sleep(6); }
		want("chip IDs at the end", ids("at the end"), 1); goto end;
	}
	printf("T jack: %s, %s\n", val("JackControl", "HDMI"), jack() == 1 ? "monitor" : "no monitor");
	if (is("ssr")) {	/* the kernel waits until every program has let go of the card, so the change needs its own process */
		if (is("ssr-playing")) { want("speaker on", dev("Speaker", 1), 0); if (!(q = fork())) { snd_use_case_mgr_close(uc); _exit(stream("Speaker", 0, 1024, 6, 0, 14637, 0) ? 1 : 0); } sleep(2); }
		if (!(p[0] = fork())) { for (i = 3; i < 64; i++) close(i); put(ADSP "audio", "0"); put(ADSP "audio", "1"); _exit(0); }
		sleep(1); snd_use_case_mgr_close(uc); if (is("ssr-playing")) { waitpid(q, &s, 0); printf("T player ended: %d\n", WEXITSTATUS(s)); }
		waitpid(p[0], &s, 0); printf("T away and back\n"); sleep(8); want("card is back", card(10), 1); want("profile again", verb(), 0);
		want("DisplayPort", dev("HDMI", 1), 0); want("tone", stream("HDMI", 0, 1024, 1, 0, 9000, 9000), 0);	/* its clocks are not those of the ADSP */
		want("speaker on", dev("Speaker", 1), 0); want("loudspeakers refuse until a restart", stream("Speaker", 0, 1024, 1, 0, 9000, 0) < 0, 1); want("microphone", dev("Mic5", 1), 0); printf("T recording ends with %d\n", stream("Mic5", 1, 1024, 1, 0, 0, 0)); goto end;
	}
	want("too loud is refused", ctl("WSA_RX1 Digital Volume", 82, 1) < 0 && ctl("SpkrRight PA Volume", 18, 1) < 0, 1);
	want("someone changed the levels", ctl("WSA_RX1 Digital Volume", 81, 1) | ctl("SpkrRight PA Volume", 17, 1) | ctl("SpkrRight BOOST Switch", 1, 1) | ctl("SpkrRight COMP Switch", 1, 1), 0);
	want("speaker on", dev("Speaker", 1), 0); want("tone left", stream("Speaker", 0, 1024, 1.5, 0, 14637, 0), 0); want("tone right", stream("Speaker", 0, 1024, 1.5, 0, 0, 14637), 0);
	printf("T levels %d %d %d %d, compander and boost %d %d %d %d\n", ctl("WSA_RX0 Digital Volume", 0, 0), ctl("WSA_RX1 Digital Volume", 0, 0), ctl("SpkrLeft PA Volume", 0, 0), ctl("SpkrRight PA Volume", 0, 0), ctl("SpkrLeft COMP Switch", 0, 0), ctl("SpkrRight COMP Switch", 0, 0), ctl("SpkrLeft BOOST Switch", 0, 0), ctl("SpkrRight BOOST Switch", 0, 0));
	if (is("all")) {
		want("large buffer", stream("Speaker", 0, 4800, 2, 0, 9000, 9000), 0);
		want("runs dry, then starts again", stream("Speaker", 0, 1024, 0.4, 1, 9000, 9000), 0); want("after that", stream("Speaker", 0, 1024, 1, 0, 9000, 9000), 0);
		for (i = 0; i < 3; i++) { want(mics[i], dev(mics[i], 1), 0); want("recorded", stream(mics[i], 1, 1024, 1.5, 0, 0, 0), 0); want("off", dev(mics[i], 0), 0); }
		want("DisplayPort", dev("HDMI", 1), 0); want("tone", stream("HDMI", 0, 1024, 1.5, 0, 9000, 9000), 0);
		want("microphone", dev("Mic5", 1), 0);	/* all three at the same time */
		if (!(q = fork())) _exit(stream("HDMI", 0, 1024, 3, 0, 9000, 9000) ? 1 : 0);
		if (!(p[0] = fork())) _exit(stream("Mic5", 1, 1024, 2, 0, 0, 0) ? 1 : 0);
		want("loudspeakers meanwhile", stream("Speaker", 0, 1024, 2, 0, 9000, 9000), 0); waitpid(p[0], &s, 0); want("recording meanwhile", s, 0); waitpid(q, &s, 0); want("DisplayPort meanwhile", s, 0);
		if (!(q = fork())) _exit(stream("HDMI", 0, 1024, 3, 0, 9000, 9000) ? 1 : 0);
		sleep(1); put(ADSP "plugged", "0"); usleep(300000); printf("T unplugged: %s\n", jack() == 0 ? "no monitor" : "monitor"); waitpid(q, &s, 0); printf("T player ended: %d\n", WEXITSTATUS(s)); put(ADSP "plugged", "1"); usleep(300000); printf("T plugged in: %s\n", jack() == 1 ? "monitor" : "no monitor"); want("tone again", stream("HDMI", 0, 1024, 1, 0, 9000, 9000), 0);
	}
	want("speaker off", dev("Speaker", 0), 0); want("verb off", snd_use_case_set(uc, "_verb", "Inactive"), 0); snd_use_case_mgr_close(uc); sleep(6); printf("T asleep\n");
end:	printf("T RESULT: %s\n", bad ? "FAULT" : "PASS"); tcdrain(1); sleep(1); reboot(RB_POWER_OFF);
}
