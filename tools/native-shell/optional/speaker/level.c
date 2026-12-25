// SPDX-License-Identifier: GPL-2.0-only
/*
 * level CARD 1|2|3: one tone of 1000 Hz, 1.5 s, on the right channel only, for the bottom loudspeaker.
 * Before it opens the output it checks on this very card that the level limit holds and that there is no
 * second amplifier. The level comes from the digital volume of the macro alone. The amplifier stays at its
 * lowest gain, -3 dB, with compander, boost and current sensing off, so nothing else can raise it.
 */
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>
#include <sound/asound.h>

#define RATE 48000
#define PERIOD 4800		/* 100 ms, the driver wants multiples of 10 ms */
#define PERIODS 4
#define PEAK 14637		/* -7 dB */
/* digital volume: 84 is 0 dB. With -7 dB in the tone this makes -40, -30 and -20 dB */
static const int volume[] = { 0, 51, 61, 71 };
#define PA_LIMIT 17		/* 0 dB */
#define PA_USED 15		/* -3 dB, the lowest */
#define VOLUME_LIMIT 81		/* -3 dB */

static const char *stage = "start";
static void fail(void) { printf("FAILED: %s: %s\n", stage, strerror(errno)); exit(1); }
static void stuck(int s) { (void)s; printf("FAILED: %s: no progress for a long time\n", stage); _exit(1); }
static void at(const char *s) { stage = s; printf("%s\n", s); }
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }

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
/* highest value of a level, -1 if there is no such control */
static long highest(int ctl, const char *name)
{
	struct snd_ctl_elem_info n;

	memset(&n, 0, sizeof(n)); n.id.iface = SNDRV_CTL_ELEM_IFACE_MIXER; snprintf((char *)n.id.name, sizeof(n.id.name), "%s", name);
	return ioctl(ctl, SNDRV_CTL_IOCTL_ELEM_INFO, &n) < 0 ? -1 : n.value.integer.max;
}
/* the limit counts only if the kernel really refuses one step more */
static void limited(int ctl, const char *name, int limit)
{
	struct snd_ctl_elem_value v; long top = highest(ctl, name);

	if (top != limit) { printf("FAILED: %s goes up to %ld, not to %d. No tone\n", name, top, limit); exit(1); }
	memset(&v, 0, sizeof(v)); v.id.iface = SNDRV_CTL_ELEM_IFACE_MIXER; snprintf((char *)v.id.name, sizeof(v.id.name), "%s", name); v.value.integer.value[0] = limit + 1;
	if (ioctl(ctl, SNDRV_CTL_IOCTL_ELEM_WRITE, &v) >= 0) { printf("FAILED: %s takes %d, above its limit. No tone\n", name, limit + 1); exit(1); }
	printf("limit holds: %s ends at %d\n", name, limit);
}
static void path(int ctl, int on, int level)
{
	set(ctl, "WSA_RX1 Digital Volume", on ? volume[level] : 0, NULL); set(ctl, "SpkrRight PA Volume", PA_USED, NULL);
	set(ctl, "SpkrRight COMP Switch", 0, NULL); set(ctl, "SpkrRight BOOST Switch", 0, NULL); set(ctl, "SpkrRight VISENSE Switch", 0, NULL);
	set(ctl, "WSA_COMP1 Switch", 0, NULL); set(ctl, "WSA_COMP2 Switch", 0, NULL); set(ctl, "WSA_RX0 INP0", 0, "ZERO");
	/*
	 * The ADSP delivers both channels and waits until both are collected. So the right side collects the left
	 * one too, which is silent. Without it nothing moved: first run, 25 December, "play: Input/output error".
	 */
	set(ctl, "WSA_RX1 INP1", 0, on ? "RX0" : "ZERO");
	set(ctl, "WSA RX0 MUX", 0, on ? "AIF1_PB" : "ZERO"); set(ctl, "WSA RX1 MUX", 0, on ? "AIF1_PB" : "ZERO");
	set(ctl, "WSA_RX1 INP0", 0, on ? "RX1" : "ZERO"); set(ctl, "SpkrRight DAC Switch", on, NULL); set(ctl, "WSA_CODEC_DMA_RX_0 Audio Mixer MultiMedia1", on, NULL);
}
static void mask(struct snd_pcm_hw_params *p, int n, unsigned v)
{ struct snd_mask *m = &p->masks[n - SNDRV_PCM_HW_PARAM_FIRST_MASK]; memset(m, 0, sizeof(*m)); m->bits[v >> 5] = 1u << (v & 31); }
static void num(struct snd_pcm_hw_params *p, int n, unsigned v)
{ struct snd_interval *i = &p->intervals[n - SNDRV_PCM_HW_PARAM_FIRST_INTERVAL]; memset(i, 0, sizeof(*i)); i->min = i->max = v; i->integer = 1; }

/* 0.3 s silence, 1.5 s tone, then silence */
#define PART (RATE * 3 / 2)
#define L0 (RATE * 3 / 10)
#define END (L0 + PART)
static short sample(long i, long from, double hz)
{
	double g = 1; long k = i - from, f = RATE / 20;

	if (k < 0 || k >= PART) return 0;
	if (k < f) g = (double)k / f;
	if (PART - k < f) g = (double)(PART - k) / f;
	return (short)(PEAK * g * sin(2 * M_PI * hz * k / RATE));
}

int main(int c, char **v)
{
	char name[64]; int ctl, pcm, i, level = c == 3 ? atoi(v[2]) : 0; long n = 0; double t0, t; static short buf[PERIOD * 2];
	struct snd_pcm_hw_params hw; struct snd_pcm_sw_params sw; struct snd_xferi x = { .buf = buf, .frames = PERIOD };
	long all = END + PERIOD * (PERIODS + 3);

	if (level < 1 || level > 3) return 2;
	setvbuf(stdout, NULL, _IONBF, 0); all -= all % PERIOD; signal(SIGALRM, stuck); alarm(30);
	at("open the card"); snprintf(name, sizeof(name), "/dev/snd/controlC%s", v[1]); ctl = open(name, O_RDWR); if (ctl < 0) fail();
	limited(ctl, "SpkrRight PA Volume", PA_LIMIT); limited(ctl, "WSA_RX1 Digital Volume", VOLUME_LIMIT);
	if (highest(ctl, "SpkrLeft PA Volume") >= 0) { printf("FAILED: the earpiece amplifier is on this card. No tone\n"); return 1; }
	path(ctl, 1, level); printf("level %d of 3: %d dB, amplifier at -3 dB\n", level, volume[level] - 84 - 7);
	at("open the sound output"); snprintf(name, sizeof(name), "/dev/snd/pcmC%sD0p", v[1]); pcm = open(name, O_RDWR | O_NONBLOCK); if (pcm < 0) fail();
	fcntl(pcm, F_SETFL, 0);
	at("set 48 kHz, 2 channels, 16 bit"); memset(&hw, 0, sizeof(hw)); memset(hw.masks, 0xff, sizeof(hw.masks)); hw.rmask = ~0u;
	for (i = 0; i <= SNDRV_PCM_HW_PARAM_LAST_INTERVAL - SNDRV_PCM_HW_PARAM_FIRST_INTERVAL; i++) hw.intervals[i].max = ~0u;
	mask(&hw, SNDRV_PCM_HW_PARAM_ACCESS, SNDRV_PCM_ACCESS_RW_INTERLEAVED); mask(&hw, SNDRV_PCM_HW_PARAM_FORMAT, SNDRV_PCM_FORMAT_S16_LE);
	num(&hw, SNDRV_PCM_HW_PARAM_CHANNELS, 2); num(&hw, SNDRV_PCM_HW_PARAM_RATE, RATE); num(&hw, SNDRV_PCM_HW_PARAM_PERIOD_SIZE, PERIOD); num(&hw, SNDRV_PCM_HW_PARAM_PERIODS, PERIODS);
	if (ioctl(pcm, SNDRV_PCM_IOCTL_HW_PARAMS, &hw) < 0) fail();
	memset(&sw, 0, sizeof(sw)); sw.period_step = 1; sw.avail_min = PERIOD; sw.boundary = PERIOD * PERIODS;
	while (sw.boundary * 2 <= 0x7fffffffffffffffUL - PERIOD * PERIODS) sw.boundary *= 2;
	sw.start_threshold = sw.stop_threshold = sw.boundary;
	if (ioctl(pcm, SNDRV_PCM_IOCTL_SW_PARAMS, &sw) < 0) fail();
	at("prepare: the ADSP opens and starts the graphs"); if (ioctl(pcm, SNDRV_PCM_IOCTL_PREPARE) < 0) fail();
	/*
	 * Start first, then hand over sound. The driver starts the graph of the loudspeaker only here, while it
	 * holds the stream's lock. A buffer that came back before that would take the same lock in the
	 * thread that also has to deliver the ADSP's answer, and the start would fail after 5 s.
	 */
	at("start the output"); if (ioctl(pcm, SNDRV_PCM_IOCTL_START) < 0) fail();
	at("play"); t0 = now();
	for (; n < all; n += PERIOD) {
		for (i = 0; i < PERIOD; i++) { buf[2 * i] = 0; buf[2 * i + 1] = sample(n + i, L0, 1000); }
		if (ioctl(pcm, SNDRV_PCM_IOCTL_WRITEI_FRAMES, &x) < 0) fail();
		if (x.result != PERIOD) { errno = EIO; fail(); }
		if (n / PERIOD == PERIODS + 1) printf("running\n");
	}
	t = now() - t0; at("stop"); if (ioctl(pcm, SNDRV_PCM_IOCTL_DROP) < 0) fail();
	close(pcm); at("switch back"); path(ctl, 0, level); close(ctl);
	/* the last buffer is still queued when the last write returns */
	printf("DONE: %.1f s of sound taken in %.1f s\n", (double)(all - PERIOD * PERIODS) / RATE, t);
	if (t < 0.8 * (all - PERIOD * PERIODS) / RATE || t > 1.2 * (all - PERIOD * PERIODS) / RATE) { printf("FAILED: the speed is wrong, the output has no proper clock\n"); return 1; }
	return 0;
}
