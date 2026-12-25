// SPDX-License-Identifier: GPL-2.0-only
/*
 * record CARD DEVICE FOLDER [SECONDS]: records the eight possible digital microphones in four pairs, one WAV
 * file each, and says for each input what came in. Only the kernel's own interface, as in dp-sound/tone.c.
 * Two microphones share a data line, one on each clock edge. If only one is fitted, the other input
 * can repeat it: that is named as such and does not count as a microphone.
 */
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <sound/asound.h>
#define RATE 48000
#define PERIOD 4800
#define PERIODS 4
#define GAIN 100		/* +16 dB, as in the ALSA profiles for this part */
#define SKIP (RATE / 2)		/* the filters settle */

static char stage[120] = "start";
static void fail(void) { printf("FAILED: %s: %s\n", stage, strerror(errno)); exit(1); }
static void stuck(int s) { (void)s; printf("FAILED: %s: no progress for a long time\n", stage); _exit(1); }
static void at(const char *s) { snprintf(stage, sizeof(stage), "%s", s); }

/* value of a switch or level, or the name of a choice */
static void set(int ctl, const char *name, long value, const char *choice)
{
	struct snd_ctl_elem_value v; struct snd_ctl_elem_info n; unsigned i = 0;

	snprintf(stage, sizeof(stage), "set %s", name);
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
static void mask(struct snd_pcm_hw_params *p, int n, unsigned v)
{ struct snd_mask *m = &p->masks[n - SNDRV_PCM_HW_PARAM_FIRST_MASK]; memset(m, 0, sizeof(*m)); m->bits[v >> 5] = 1u << (v & 31); }
static void num(struct snd_pcm_hw_params *p, int n, unsigned v)
{ struct snd_interval *i = &p->intervals[n - SNDRV_PCM_HW_PARAM_FIRST_INTERVAL]; memset(i, 0, sizeof(*i)); i->min = i->max = v; i->integer = 1; }
static void wav(const char *path, const int16_t *s, uint32_t frames)
{
	struct { char riff[4]; uint32_t size; char wave[8]; uint32_t n; uint16_t fmt, ch; uint32_t rate, bps; uint16_t al, bits; char data[4]; uint32_t bytes; } __attribute__((packed))
		h = { "RIFF", 36 + frames * 4, "WAVEfmt ", 16, 1, 2, RATE, RATE * 4, 4, 16, "data", frames * 4 };
	FILE *f = fopen(path, "wb");

	memcpy(h.riff, "RIFF", 4); memcpy(h.wave, "WAVEfmt ", 8); memcpy(h.data, "data", 4);
	if (!f || fwrite(&h, sizeof(h), 1, f) != 1 || fwrite(s, 4, frames, f) != frames || fclose(f)) fail();
}
static void judge(int first, const int16_t *s, long frames)
{
	double m[2] = {0}, v[2] = {0}, x = 0, r; int lo[2] = {32767, 32767}, hi[2] = {-32768, -32768}, c; long i, n = frames - SKIP; double rms[2];
	int alive[2];

	for (i = SKIP; i < frames; i++) for (c = 0; c < 2; c++) { int k = s[2 * i + c]; m[c] += k; if (k < lo[c]) lo[c] = k; if (k > hi[c]) hi[c] = k; }
	m[0] /= n; m[1] /= n;
	for (i = SKIP; i < frames; i++) { double a = s[2 * i] - m[0], b = s[2 * i + 1] - m[1]; v[0] += a * a; v[1] += b * b; x += a * b; }
	r = v[0] > 0 && v[1] > 0 ? x / sqrt(v[0] * v[1]) : 0;
	for (c = 0; c < 2; c++) { rms[c] = sqrt(v[c] / n); alive[c] = hi[c] - lo[c] >= 40; }
	for (c = 0; c < 2; c++) {
		int copy = alive[0] && alive[1] && fabs(r) > 0.98;
		printf("input %d  lowest %6d  highest %6d  loudness %7.1f  %s\n", first + c, lo[c], hi[c], rms[c],
		       !alive[c] ? "NOTHING" : copy ? "SAME AS ITS NEIGHBOUR, one microphone of the two" : "MICROPHONE");
	}
}

int main(int c, char **v)
{
	char path[200], t[40], d[8]; int ctl, pcm, p, i; long secs, all, n; int16_t *buf; struct snd_pcm_hw_params hw; struct snd_pcm_sw_params sw; struct snd_xferi x;

	if (c < 4) return 2;
	setvbuf(stdout, NULL, _IONBF, 0); secs = c > 4 ? atol(v[4]) : 6; all = secs * RATE; buf = malloc(all * 4); if (!buf) fail();
	signal(SIGALRM, stuck); at("open the card"); snprintf(path, sizeof(path), "/dev/snd/controlC%s", v[1]); ctl = open(path, O_RDWR); if (ctl < 0) fail();
	set(ctl, "MultiMedia3 Mixer VA_CODEC_DMA_TX_0", 1, NULL);
	for (i = 0; i < 2; i++) {
		snprintf(t, sizeof(t), "VA DEC%d MUX", i); set(ctl, t, 0, "VA_DMIC");
		snprintf(t, sizeof(t), "VA_AIF1_CAP Mixer DEC%d", i); set(ctl, t, 1, NULL);
		snprintf(t, sizeof(t), "VA_DEC%d Volume", i); set(ctl, t, GAIN, NULL);
	}
	for (p = 0; p < 4; p++) {
		alarm(secs + 20);
		for (i = 0; i < 2; i++) { snprintf(t, sizeof(t), "VA DMIC MUX%d", i); snprintf(d, sizeof(d), "DMIC%d", 2 * p + i); set(ctl, t, 0, d); }
		at("open the input"); snprintf(path, sizeof(path), "/dev/snd/pcmC%sD%sc", v[1], v[2]); pcm = open(path, O_RDWR | O_NONBLOCK); if (pcm < 0) fail();
		fcntl(pcm, F_SETFL, 0);
		at("set 48 kHz, 2 channels, 16 bit"); memset(&hw, 0, sizeof(hw)); memset(hw.masks, 0xff, sizeof(hw.masks)); hw.rmask = ~0u;
		for (i = 0; i <= SNDRV_PCM_HW_PARAM_LAST_INTERVAL - SNDRV_PCM_HW_PARAM_FIRST_INTERVAL; i++) hw.intervals[i].max = ~0u;
		mask(&hw, SNDRV_PCM_HW_PARAM_ACCESS, SNDRV_PCM_ACCESS_RW_INTERLEAVED); mask(&hw, SNDRV_PCM_HW_PARAM_FORMAT, SNDRV_PCM_FORMAT_S16_LE);
		num(&hw, SNDRV_PCM_HW_PARAM_CHANNELS, 2); num(&hw, SNDRV_PCM_HW_PARAM_RATE, RATE); num(&hw, SNDRV_PCM_HW_PARAM_PERIOD_SIZE, PERIOD); num(&hw, SNDRV_PCM_HW_PARAM_PERIODS, PERIODS);
		if (ioctl(pcm, SNDRV_PCM_IOCTL_HW_PARAMS, &hw) < 0) fail();
		memset(&sw, 0, sizeof(sw)); sw.period_step = 1; sw.avail_min = PERIOD; sw.start_threshold = 1; sw.stop_threshold = PERIOD * PERIODS; sw.boundary = PERIOD * PERIODS;
		while (sw.boundary * 2 <= 0x7fffffffffffffffUL - PERIOD * PERIODS) sw.boundary *= 2;
		if (ioctl(pcm, SNDRV_PCM_IOCTL_SW_PARAMS, &sw) < 0) fail();
		at("prepare: the ADSP opens and starts the graphs"); if (ioctl(pcm, SNDRV_PCM_IOCTL_PREPARE) < 0) fail();
		snprintf(stage, sizeof(stage), "record inputs %d and %d", 2 * p, 2 * p + 1);
		for (n = 0; n < all; n += x.result) {
			x.buf = buf + 2 * n; x.frames = all - n < PERIOD ? all - n : PERIOD; x.result = 0;
			if (ioctl(pcm, SNDRV_PCM_IOCTL_READI_FRAMES, &x) < 0) fail();
			if (x.result <= 0) { errno = EIO; fail(); }
		}
		ioctl(pcm, SNDRV_PCM_IOCTL_DROP); close(pcm);
		snprintf(path, sizeof(path), "%s/inputs-%d-%d.wav", v[3], 2 * p, 2 * p + 1); wav(path, buf, all); judge(2 * p, buf, all);
	}
	for (i = 0; i < 2; i++) { snprintf(t, sizeof(t), "VA DMIC MUX%d", i); set(ctl, t, 0, "ZERO"); snprintf(t, sizeof(t), "VA_AIF1_CAP Mixer DEC%d", i); set(ctl, t, 0, NULL); }
	set(ctl, "MultiMedia3 Mixer VA_CODEC_DMA_TX_0", 0, NULL); printf("DONE: four pairs, %ld s each\n", secs); return 0;
}
