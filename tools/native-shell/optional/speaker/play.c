// SPDX-License-Identifier: GPL-2.0-only
/*
 * play CARD AMPS flow VARIANT [STATE_PROGRAM]    does the ADSP take sound? Digital silence, digital volume at its lowest
 * play CARD AMPS record                          the comparison: does it deliver sound? Recording worked before
 * play CARD AMPS tone VARIANT 1|2|3              one tone of 1000 Hz, 1.5 s, on the right channel only
 * AMPS is both or right. Ends with 0 if sound moves, 3 if nothing moves, 1 on any other fault.
 * The route is that of the reference board: RX0 to the left, RX1 to the right. Only the levels are ours: compander,
 * boost and current sensing off, amplifiers at their lowest gain, -3 dB. Before the output opens, the level limits
 * are checked on this very card.
 */
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sound/asound.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#define RATE 48000
#define PEAK 14637		/* -7 dB */
/* digital volume: 84 is 0 dB. With -7 dB in the tone this makes -40, -30 and -20 dB. 0 is for the silent test */
static const int volume[] = { 0, 51, 61, 71 };
#define PA_LIMIT 17		/* 0 dB */
#define PA_USED 15		/* -3 dB, the lowest */
#define VOLUME_LIMIT 81		/* -3 dB */
#define PATIENCE 3.0		/* seconds without any movement */

static const struct variant { const char *name, *poke, *text; int start_first, period, periods, record; } variants[] = {
	{ "ordinary", NULL, "filled first, then started, as every program does it", 0, 4800, 4, 0 },
	{ "startfirst", NULL, "started first, as in the two runs before", 1, 4800, 4, 0 },
	{ "short", NULL, "short buffers of 20 ms", 0, 960, 8, 0 },
	{ "recording", NULL, "while a recording runs", 0, 4800, 4, 1 },
	{ "clear", "clear", "frame counter cleared while it runs, as in Motorola's driver", 0, 4800, 4, 0 },
	{ "older", "older", "with the two older clocks as well", 0, 4800, 4, 0 },
};
static const char *stage = "start", *card;
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static void fail(void) { printf("FAILED: %s: %s\n", stage, strerror(errno)); exit(1); }
static void stuck(int s) { (void)s; printf("FAILED: %s: no progress for a long time\n", stage); _exit(1); }

/* value of a switch or level, or the name of a choice */
static void set(int ctl, const char *name, long value, const char *choice)
{
	static char what[80]; struct snd_ctl_elem_value v; struct snd_ctl_elem_info n; unsigned i = 0;

	snprintf(what, sizeof(what), "set %s", name); stage = what;
	memset(&v, 0, sizeof(v)); v.id.iface = SNDRV_CTL_ELEM_IFACE_MIXER; snprintf((char *)v.id.name, sizeof(v.id.name), "%s", name);
	if (choice) {
		for (i = 0;; i++) {
			memset(&n, 0, sizeof(n)); n.id = v.id; n.value.enumerated.item = i;
			if (ioctl(ctl, SNDRV_CTL_IOCTL_ELEM_INFO, &n) < 0) fail();
			if (n.type != SNDRV_CTL_ELEM_TYPE_ENUMERATED || i >= n.value.enumerated.items) { errno = EINVAL; fail(); }
			if (!strcmp(n.value.enumerated.name, choice)) break;
		}
		v.value.enumerated.item[0] = i;
	} else v.value.integer.value[0] = value;
	if (ioctl(ctl, SNDRV_CTL_IOCTL_ELEM_WRITE, &v) < 0 || ioctl(ctl, SNDRV_CTL_IOCTL_ELEM_READ, &v) < 0) fail();
	if (choice ? v.value.enumerated.item[0] != i : v.value.integer.value[0] != value) { errno = EIO; fail(); }
}
/* the limit counts only if the kernel really refuses one step more */
static void limited(int ctl, const char *name, int limit)
{
	struct snd_ctl_elem_info n; struct snd_ctl_elem_value v; long top;

	memset(&n, 0, sizeof(n)); n.id.iface = SNDRV_CTL_ELEM_IFACE_MIXER; snprintf((char *)n.id.name, sizeof(n.id.name), "%s", name);
	top = ioctl(ctl, SNDRV_CTL_IOCTL_ELEM_INFO, &n) < 0 ? -1 : n.value.integer.max;
	if (top != limit) { printf("FAILED: %s goes up to %ld, not to %d. No sound\n", name, top, limit); exit(1); }
	memset(&v, 0, sizeof(v)); v.id = n.id; v.value.integer.value[0] = limit + 1;
	if (ioctl(ctl, SNDRV_CTL_IOCTL_ELEM_WRITE, &v) >= 0) { printf("FAILED: %s takes %d, above its limit. No sound\n", name, limit + 1); exit(1); }
}
static void amplifier(int ctl, const char *side, int on)
{
	static const char * const off[] = { "COMP Switch", "BOOST Switch", "VISENSE Switch" }; char t[60]; int i;

	snprintf(t, sizeof(t), "%s PA Volume", side); set(ctl, t, PA_USED, NULL);
	for (i = 0; i < 3; i++) { snprintf(t, sizeof(t), "%s %s", side, off[i]); set(ctl, t, 0, NULL); }
	snprintf(t, sizeof(t), "%s DAC Switch", side); set(ctl, t, on, NULL);
}
static void path(int ctl, int both, int on, int level)
{
	set(ctl, "WSA_RX0 Digital Volume", 0, NULL); set(ctl, "WSA_RX1 Digital Volume", on ? volume[level] : 0, NULL);
	set(ctl, "WSA_COMP1 Switch", 0, NULL); set(ctl, "WSA_COMP2 Switch", 0, NULL);
	if (both) amplifier(ctl, "SpkrLeft", on);
	amplifier(ctl, "SpkrRight", on);
	/* wsa-macro/SpeakerEnableSeq.conf of the ALSA profiles, in its order */
	set(ctl, "WSA RX0 MUX", 0, on ? "AIF1_PB" : "ZERO"); set(ctl, "WSA RX1 MUX", 0, on ? "AIF1_PB" : "ZERO");
	set(ctl, "WSA_RX0 INP0", 0, on ? "RX0" : "ZERO"); set(ctl, "WSA_RX1 INP0", 0, on ? "RX1" : "ZERO");
	set(ctl, "WSA_CODEC_DMA_RX_0 Audio Mixer MultiMedia1", on, NULL);
}
static void record_path(int ctl, int on)
{
	char t[60]; int i;

	set(ctl, "MultiMedia3 Mixer VA_CODEC_DMA_TX_0", on, NULL);
	for (i = 0; i < 2; i++) {
		snprintf(t, sizeof(t), "VA DEC%d MUX", i); set(ctl, t, 0, "VA_DMIC");
		snprintf(t, sizeof(t), "VA DMIC MUX%d", i); set(ctl, t, 0, on ? (i ? "DMIC1" : "DMIC0") : "ZERO");
		snprintf(t, sizeof(t), "VA_AIF1_CAP Mixer DEC%d", i); set(ctl, t, on, NULL);
	}
}
static void mask(struct snd_pcm_hw_params *p, int n, unsigned v)
{ struct snd_mask *m = &p->masks[n - SNDRV_PCM_HW_PARAM_FIRST_MASK]; memset(m, 0, sizeof(*m)); m->bits[v >> 5] = 1u << (v & 31); }
static void num(struct snd_pcm_hw_params *p, int n, unsigned v)
{ struct snd_interval *i = &p->intervals[n - SNDRV_PCM_HW_PARAM_FIRST_INTERVAL]; memset(i, 0, sizeof(*i)); i->min = i->max = v; i->integer = 1; }
/* number of the stream with this name on our card, from the kernel's list */
static int find(const char *what)
{
	char l[200]; int c, d, r = -1; FILE *f = fopen("/proc/asound/pcm", "r");

	while (f && fgets(l, sizeof(l), f)) if (sscanf(l, "%d-%d:", &c, &d) == 2 && c == atoi(card) && strstr(l, what)) r = d;
	if (f) fclose(f);
	return r;
}
static int open_pcm(const char *what, char dir, int period, int periods)
{
	char name[64]; int i, pcm, d = find(what); struct snd_pcm_hw_params hw; struct snd_pcm_sw_params sw;

	stage = dir == 'p' ? "open the sound output" : "open the sound input"; if (d < 0) { errno = ENODEV; fail(); }
	snprintf(name, sizeof(name), "/dev/snd/pcmC%sD%d%c", card, d, dir); pcm = open(name, O_RDWR | O_NONBLOCK); if (pcm < 0) fail();
	stage = "set 48 kHz, 2 channels, 16 bit"; memset(&hw, 0, sizeof(hw)); memset(hw.masks, 0xff, sizeof(hw.masks)); hw.rmask = ~0u;
	for (i = 0; i <= SNDRV_PCM_HW_PARAM_LAST_INTERVAL - SNDRV_PCM_HW_PARAM_FIRST_INTERVAL; i++) hw.intervals[i].max = ~0u;
	mask(&hw, SNDRV_PCM_HW_PARAM_ACCESS, SNDRV_PCM_ACCESS_RW_INTERLEAVED); mask(&hw, SNDRV_PCM_HW_PARAM_FORMAT, SNDRV_PCM_FORMAT_S16_LE);
	num(&hw, SNDRV_PCM_HW_PARAM_CHANNELS, 2); num(&hw, SNDRV_PCM_HW_PARAM_RATE, RATE); num(&hw, SNDRV_PCM_HW_PARAM_PERIOD_SIZE, period); num(&hw, SNDRV_PCM_HW_PARAM_PERIODS, periods);
	if (ioctl(pcm, SNDRV_PCM_IOCTL_HW_PARAMS, &hw) < 0) fail();
	memset(&sw, 0, sizeof(sw)); sw.period_step = 1; sw.avail_min = period; sw.boundary = period * periods;
	while (sw.boundary * 2 <= 0x7fffffffffffffffUL - period * periods) sw.boundary *= 2;
	sw.start_threshold = sw.stop_threshold = sw.boundary;	/* neither starts nor stops by itself */
	if (ioctl(pcm, SNDRV_PCM_IOCTL_SW_PARAMS, &sw) < 0) fail();
	stage = "prepare: the ADSP opens and starts the graphs"; if (ioctl(pcm, SNDRV_PCM_IOCTL_PREPARE) < 0) fail();
	return pcm;
}
static short sample(long n, int level)
{
	long k = n - RATE * 3 / 10, len = RATE * 3 / 2, edge = RATE / 50; double g;	/* 0.3 s silence, 1.5 s tone, silence */

	if (!level || k < 0 || k >= len) return 0;
	g = k < edge ? (double)k / edge : len - k < edge ? (double)(len - k) / edge : 1;
	return (short)lrint(PEAK * g * sin(2 * M_PI * 1000 * k / RATE));
}
/* records until nobody reads the end any more, or for SECS seconds. Gives the seconds that came in */
static double record(int ctl, double secs)
{
	static short b[4800 * 2]; int pcm; long n = 0; double t0, last; struct snd_xferi x;

	record_path(ctl, 1); pcm = open_pcm("MultiMedia3 Capture", 'c', 4800, 4); stage = "start the input"; if (ioctl(pcm, SNDRV_PCM_IOCTL_START) < 0) fail();
	for (t0 = last = now(); now() - t0 < secs && now() - last < PATIENCE; ) {
		x.buf = b; x.frames = 4800; x.result = 0;
		if (ioctl(pcm, SNDRV_PCM_IOCTL_READI_FRAMES, &x) < 0 && errno != EAGAIN) { stage = "record"; fail(); }
		if (x.result > 0) { n += x.result; last = now(); } else usleep(10000);
	}
	ioctl(pcm, SNDRV_PCM_IOCTL_DROP); close(pcm); return (double)n / RATE;
}
static void say_state(const char *program, const char *name)
{
	pid_t p; int s;

	if (!program) return;
	fflush(stdout); p = fork(); if (!p) { execl(program, "state", card, name, (char *)0); _exit(127); }
	if (p < 0 || waitpid(p, &s, 0) < 0 || !WIFEXITED(s) || WEXITSTATUS(s)) printf("the state could not be saved\n");
}
static int poke(const char *what)
{
	int fd = open("/sys/module/oneli_speaker/parameters/poke", O_WRONLY), r = fd < 0 ? -1 : write(fd, what, strlen(what));

	if (r < 0) printf("%s: refused: %s\n", what, strerror(errno));
	if (fd >= 0) close(fd);
	return r < 0;
}
static int play(int pcm, const struct variant *v, int level, const char *program)
{
	static short b[4800 * 2]; long n = 0, taken = 0, want, enough, first = 0, seen = -1; int i, started = 0, saved = 0; double t0 = 0, t1 = 0, last; struct snd_xferi x; struct snd_pcm_status st;

	want = RATE * 2 + v->period * v->periods; want -= want % v->period;
	enough = want - v->period * v->periods - v->period / 2;	/* the driver counts one frame too few */
	if (v->start_first) { stage = "start the output"; if (ioctl(pcm, SNDRV_PCM_IOCTL_START) < 0) fail(); started = 1; t0 = now(); }
	for (last = now(); taken < enough; ) {
		if (n < want) {
			for (i = 0; i < v->period; i++) { b[2 * i] = 0; b[2 * i + 1] = sample(n + i, level); }
			x.buf = b; x.frames = v->period; x.result = 0; stage = "hand over sound";
			if (ioctl(pcm, SNDRV_PCM_IOCTL_WRITEI_FRAMES, &x) < 0 && errno != EAGAIN) fail();
			if (x.result > 0) n += x.result;
		}
		if (!started && n >= v->period * v->periods) { stage = "start the output"; if (ioctl(pcm, SNDRV_PCM_IOCTL_START) < 0) fail(); started = 1; t0 = last = now(); }
		memset(&st, 0, sizeof(st)); stage = "ask how far it is"; if (ioctl(pcm, SNDRV_PCM_IOCTL_STATUS, &st) < 0) fail();
		taken = n - (v->period * v->periods - (long)st.avail);
		if (taken != seen && taken > 0) { if (!first) { first = taken; t1 = now(); } last = now(); }
		seen = taken;
		if (started && !saved && now() - t0 > 1) { /* once, in every variant: a good one shows what the others lack */
			saved = 1; say_state(program, v->name); if (level == 0 && v->poke && !strcmp(v->poke, "clear")) poke("clear");
			last = now();
		}
		if (now() - last > PATIENCE) break;
		usleep(5000);
	}
	stage = "stop"; if (ioctl(pcm, SNDRV_PCM_IOCTL_DROP) < 0) fail();
	stage = "close"; close(pcm);
	if (taken < enough) { printf("STUCK: %ld of %ld buffers taken\n", taken > 0 ? taken / v->period : 0, want / v->period); return 3; }
	t0 = last - t1; t1 = (double)(taken - first) / RATE;
	printf("MOVES: %.1f s of sound taken in %.1f s\n", t1, t0);
	if (!program && (t0 < 0.5 * t1 || t0 > 2 * t1)) { printf("FAILED: the speed is wrong, the output has no proper clock\n"); return 1; }
	if (!program && (t0 < 0.8 * t1 || t0 > 1.2 * t1)) printf("NOTE: the speed is not quite right\n");
	return 0;
}

int main(int c, char **v)
{
	char name[64]; int ctl, both, level = 0, r, p[2]; unsigned i; const struct variant *k = NULL; pid_t child = 0; double got; char ready;

	if (c < 4) return 2;
	setvbuf(stdout, NULL, _IONBF, 0); signal(SIGALRM, stuck); alarm(45); card = v[1]; both = !strcmp(v[2], "both");
	if (!both && strcmp(v[2], "right")) return 2;
	stage = "open the card"; snprintf(name, sizeof(name), "/dev/snd/controlC%s", card); ctl = open(name, O_RDWR); if (ctl < 0) fail();
	if (!strcmp(v[3], "record")) {
		got = record(ctl, 1.5); record_path(ctl, 0);
		printf(got > 0.5 ? "MOVES: %.1f s recorded in 1.5 s\n" : "STUCK: %.1f s recorded\n", got); return got > 0.5 ? 0 : 3;
	}
	for (i = 0; c > 4 && i < sizeof(variants) / sizeof(*variants); i++) if (!strcmp(v[4], variants[i].name)) k = &variants[i];
	if (!k) return 2;
	if (!strcmp(v[3], "tone")) { level = c > 5 ? atoi(v[5]) : 0; if (level < 1 || level > 3) return 2; }
	else if (strcmp(v[3], "flow")) return 2;
	if (both) { limited(ctl, "SpkrLeft PA Volume", PA_LIMIT); limited(ctl, "WSA_RX0 Digital Volume", VOLUME_LIMIT); }
	limited(ctl, "SpkrRight PA Volume", PA_LIMIT); limited(ctl, "WSA_RX1 Digital Volume", VOLUME_LIMIT);
	if (level) printf("level %d of 3: %d dB, amplifiers at -3 dB\n", level, volume[level] - 84 - 7); else printf("%s\n", k->text);
	if (!level && k->poke && !strcmp(k->poke, "older") && poke("older")) return 1;
	if (k->record) { /* the recording has to run before the output opens */
		if (pipe(p) < 0) fail();
		child = fork(); if (!child) { alarm(30); record_path(ctl, 1); if (write(p[1], "x", 1) < 1) _exit(1); got = record(ctl, 12); printf("meanwhile %.1f s recorded\n", got); _exit(0); }
		if (child < 0 || read(p[0], &ready, 1) < 1) fail();
		sleep(1);
	}
	path(ctl, both, 1, level); r = open_pcm("MultiMedia1 Playback", 'p', k->period, k->periods);
	if (level && k->poke && !strcmp(k->poke, "clear")) { /* what helped has to be done again, from outside, while it runs */
		child = fork(); if (!child) { usleep(300000); poke("clear"); _exit(0); }
	}
	r = play(r, k, level, !level && c > 5 ? v[5] : NULL);
	if (child > 0) { kill(child, SIGTERM); waitpid(child, NULL, 0); if (k->record) record_path(ctl, 0); }
	path(ctl, both, 0, 0); close(ctl); return r;
}
