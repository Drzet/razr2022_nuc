// SPDX-License-Identifier: GPL-2.0-only
/*
 * tone CARD: switches the sound of MultiMedia1 to DisplayPort, plays one quiet tone left (440 Hz),
 * then right (660 Hz), and switches back. Only the kernel's own interface, so Debian needs nothing.
 * Every stage is printed before it is entered: the last line names the one that failed.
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

#define SWITCH "DISPLAY_PORT_RX_0 Audio Mixer MultiMedia1"
#define RATE 48000
#define PERIOD 4800		/* 100 ms, the driver wants multiples of 10 ms */
#define PERIODS 4
#define PEAK 3277		/* a tenth of full scale, -20 dB */

static const char *stage = "start";
static void fail(void) { printf("FAILED: %s: %s\n", stage, strerror(errno)); exit(1); }
static void stuck(int s) { (void)s; printf("FAILED: %s: no progress for a long time\n", stage); _exit(1); }
static void at(const char *s) { stage = s; printf("%s\n", s); }
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }

static void route(int ctl, int on)
{
	struct snd_ctl_elem_value v;

	memset(&v, 0, sizeof(v)); v.id.iface = SNDRV_CTL_ELEM_IFACE_MIXER; strcpy((char *)v.id.name, SWITCH);
	v.value.integer.value[0] = on;
	if (ioctl(ctl, SNDRV_CTL_IOCTL_ELEM_WRITE, &v) < 0 || ioctl(ctl, SNDRV_CTL_IOCTL_ELEM_READ, &v) < 0) fail();
	if (v.value.integer.value[0] != on) { errno = EIO; fail(); }
}
static void mask(struct snd_pcm_hw_params *p, int n, unsigned v)
{ struct snd_mask *m = &p->masks[n - SNDRV_PCM_HW_PARAM_FIRST_MASK]; memset(m, 0, sizeof(*m)); m->bits[v >> 5] = 1u << (v & 31); }
static void num(struct snd_pcm_hw_params *p, int n, unsigned v)
{ struct snd_interval *i = &p->intervals[n - SNDRV_PCM_HW_PARAM_FIRST_INTERVAL]; memset(i, 0, sizeof(*i)); i->min = i->max = v; i->integer = 1; }

/* 0.3 s silence, 2.5 s left, 0.5 s silence, 2.5 s right, then silence */
#define PART (RATE * 5 / 2)
#define L0 (RATE * 3 / 10)
#define R0 (L0 + PART + RATE / 2)
#define END (R0 + PART)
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
	char path[64]; int ctl, pcm, i; long n = 0; double t0, t; static short buf[PERIOD * 2];
	struct snd_pcm_hw_params hw; struct snd_pcm_sw_params sw; struct snd_xferi x = { .buf = buf, .frames = PERIOD };
	long all = END + PERIOD * (PERIODS + 3);

	if (c != 2) return 2;
	setvbuf(stdout, NULL, _IONBF, 0); all -= all % PERIOD; signal(SIGALRM, stuck); alarm(45);
	at("open the card"); snprintf(path, sizeof(path), "/dev/snd/controlC%s", v[1]); ctl = open(path, O_RDWR); if (ctl < 0) fail();
	at("switch " SWITCH); route(ctl, 1);
	at("open the sound output"); snprintf(path, sizeof(path), "/dev/snd/pcmC%sD0p", v[1]); pcm = open(path, O_RDWR | O_NONBLOCK); if (pcm < 0) fail();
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
	 * Start first, then hand over sound. The driver starts the DisplayPort graph only here, while it
	 * holds the stream's lock. A buffer that came back before that would take the same lock in the
	 * thread that also has to deliver the ADSP's answer, and the start would fail after 5 s.
	 */
	at("start the DisplayPort output"); if (ioctl(pcm, SNDRV_PCM_IOCTL_START) < 0) fail();
	at("play"); t0 = now();
	for (; n < all; n += PERIOD) {
		for (i = 0; i < PERIOD; i++) { buf[2 * i] = sample(n + i, L0, 440); buf[2 * i + 1] = sample(n + i, R0, 660); }
		if (ioctl(pcm, SNDRV_PCM_IOCTL_WRITEI_FRAMES, &x) < 0) fail();
		if (x.result != PERIOD) { errno = EIO; fail(); }
		if (n / PERIOD == PERIODS + 1) printf("running\n");
	}
	t = now() - t0; at("stop"); if (ioctl(pcm, SNDRV_PCM_IOCTL_DROP) < 0) fail();
	close(pcm); at("switch back"); route(ctl, 0); close(ctl);
	/* the last buffer is still queued when the last write returns */
	printf("DONE: %.1f s of sound taken in %.1f s\n", (double)(all - PERIOD * PERIODS) / RATE, t);
	if (t < 0.8 * (all - PERIOD * PERIODS) / RATE || t > 1.2 * (all - PERIOD * PERIODS) / RATE) { printf("FAILED: the speed is wrong, the output has no proper clock\n"); return 1; }
	return 0;
}
