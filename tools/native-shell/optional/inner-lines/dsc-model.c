/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * DSC 1.1, RGB, 10 bit at 8 bits per pixel, one slice of 1080 x 12: an encoder and a decoder that may use
 * different rate control tables. Written for one question: what does the panel show if its table is not the one
 * of the display controller? The state machine is that of the standard. The three bit streams are not
 * interleaved, that does not change what either side computes. The encoder's choices need not be those of
 * Qualcomm's block, any valid stream will do.
 *   dsc-model IN.ppm OUT.ppm ENC DEC [FIRST_LINE_BPG of the controller [and of the panel]]     ENC, DEC: files with 15 lines "min max offset"
 * Prints one line per slice that went wrong: slice, line and pixel where the two sides part.
 */
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define W 1080
#define H 12
#define BPP 8
#define BPC 10
#define G (W / 3)
#define PAD 16
#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define CLAMP(x, l, h) ((x) < (l) ? (l) : (x) > (h) ? (h) : (x))

struct table { int min[15], max[15], ofs[15]; };
struct cfg { /* what the kernel's drm_dsc_compute_rc_parameters() gives for this panel */
	struct table t;
	int first_bpg, nfl, slice_bpg, final_offset, inc_interval, dec_interval, init_scale;
};
static const int thresh[14] = { 896, 1792, 2688, 3584, 4480, 5376, 6272, 6720, 7168, 7616, 7744, 7872, 8000, 8064 };
static const int ql_y[20] = { 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 7, 8, 9 };
static const int ql_c[20] = { 0, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 10, 10, 10 };
enum { MODEL = 8192, XMIT = 512, INIT_OFFSET = 6144, FLAT_MIN = 7, FLAT_MAX = 16, FLAT_THRESH = 8, SOME_QP = 11, SOME_DELTA = 4, VERY_QP = 5, LIMIT = 15, EDGE = 6, TGT = 3 };

struct bits { unsigned char b[W * H * 6]; int w, r; };
struct side {
	const struct cfg *c;
	int enc;
	int full, pixels, prev_pixels, scale, scale_n, inc_start, frac, xform, clamp; /* buffer model */
	int range, st_qp, prev_qp, qp, old_qp, rc_size, unit[3], pred[3], coded;
	int first_flat, prev_first_flat, flat_type, prev_flat_type, prev_is_flat, orig_flat;
	int ich, prev_ich, hist[32][3], valid[32], look[3];
	int cur[3][W + 2 * PAD], prev[3][W + 2 * PAD], bp[G + 1];
	int left[3], res[3][3], mid[3][3], use_mid[3], group;
	int bad; /* decoder: the stream made no sense any more */
};
static struct bits stream[3];

static void put(struct side *s, int k, int v, int n)
{
	s->coded += n;
	while (n--) stream[k].b[stream[k].w++] = v >> n & 1;
}
static int get(struct side *s, int k, int n)
{
	int v = 0;
	s->coded += n;
	while (n--) v = v << 1 | (stream[k].r < stream[k].w ? stream[k].b[stream[k].r] : 0), stream[k].r++;
	return v;
}
static int qlev(int qp, int k) { qp = CLAMP(qp, 0, 19); return k ? ql_c[qp] : ql_y[qp]; }
static int depth(int k) { return BPC + (k > 0); }
static int size_of(int e) { int n = 0; if (!e) return 0; for (n = 1; e < -(1 << (n - 1)) || e > (1 << (n - 1)) - 1; n++); return n; }
static int quant(int e, int q) { return e > 0 ? (e + ((1 << q) >> 1) - (q > 0)) >> q : -((-e + ((1 << q) >> 1) - (q > 0)) >> q); }
static int log2up(int x) { int n = 0; while (x > 0) { n++; x >>= 1; } return n; }

static void start(struct side *s, const struct cfg *c, int enc)
{
	memset(s, 0, sizeof(*s));
	s->c = c; s->enc = enc; s->xform = INIT_OFFSET; s->first_flat = s->prev_first_flat = -1;
	for (int k = 0; k < 3; k++) {
		s->left[k] = 1 << (depth(k) - 1);
		for (int i = 0; i < W + 2 * PAD; i++) s->cur[k][i] = s->prev[k][i] = 1 << (depth(k) - 1);
		for (int i = 0; i < 32; i++) s->hist[i][k] = 1 << (depth(k) - 1);
	}
}
static void ich_get(struct side *s, int i, int y, int x, int *p)
{
	int c = CLAMP(x / 3 * 3 + 1, 3, W - 4);
	for (int k = 0; k < 3; k++) p[k] = y && i >= 25 ? s->prev[k][PAD + c + i - 25 - 3] : s->hist[i][k];
}
static void ich_put(struct side *s, int y, const int *p)
{
	int n = y ? 25 : 32, at = n - 1, i;
	for (i = 0; i < n; i++) {
		if (!s->valid[i]) { at = i; break; }
		if (s->ich && !memcmp(s->hist[i], p, sizeof(s->hist[i]))) { at = i; break; }
	}
	for (i = at; i > 0; i--) memcpy(s->hist[i], s->hist[i - 1], sizeof(s->hist[i]));
	s->valid[at] = 1; s->valid[0] = 1; memcpy(s->hist[0], p, sizeof(s->hist[0]));
}
static int predict(struct side *s, int k, int x, int i, int y, int q)
{
	const int *p = s->prev[k] + PAD + x, *c = s->cur[k] + PAD + x;
	int a = c[-1], sum = 0, l, h, m[4];
	for (int j = 0; j < i; j++) sum += s->res[k][j] * (1 << q);
	if (!y) return i ? CLAMP(a + sum, 0, (1 << depth(k)) - 1) : a;
	if (s->bp[x / 3]) return c[i - s->bp[x / 3]];
	for (int j = 0; j < 4; j++) {
		int o = p[j - 1], f = (p[j - 2] + 2 * o + p[j] + 2) >> 2, d = (1 << q) / 2;
		m[j] = o + CLAMP(f - o, -d, d);
	}
	if (!x) m[0] = a;
	l = h = a;
	for (int j = 1; j <= i + 1; j++) { l = MIN(l, m[j]); h = MAX(h, m[j]); }
	return CLAMP(a + m[i + 1] - m[0] + sum, l, h);
}
static int adj_pred(struct side *s, int k)
{
	int q = qlev(s->qp, k);
	return CLAMP(s->pred[k] + qlev(s->old_qp, k) - q, 0, depth(k) - q - 1);
}
/* The better prediction for the next line, from this line's result. Both sides do it alike */
static void block_search(struct side *s)
{
	int err[3][13], count = 0, edge = 10, last[3][13] = { 0 };
	for (int g = 0; g < G; g++) {
		int best = 0, low;
		for (int j = 0; j < 3; j++) {
			int e = 0;
			for (int k = 0; k < 3; k++) {
				const int *c = s->cur[k] + PAD + 3 * g + j;
				e |= abs(*c - (3 * g + j ? c[-1] : 1 << (depth(k) - 1))) > 32 << (BPC - 8);
			}
			edge = e ? 0 : edge + 1;
		}
		for (int v = 0; v < 13; v++) {
			int sad = 0;
			for (int k = 0; k < 3; k++) for (int j = 0; j < 3; j++) {
				int x = 3 * g + j, o = x > v ? s->cur[k][PAD + x - 1 - v] : 1 << (depth(k) - 1);
				sad += MIN(abs(s->cur[k][PAD + x] - o) >> (depth(k) - 7), 63);
			}
			last[g % 3][v] = MIN(sad, 511);
			err[0][v] = (last[0][v] + last[1][v] + last[2][v]) >> 3;
		}
		low = err[0][0];
		for (int v = 2; v < 10; v++) if (low > err[0][v]) { low = err[0][v]; best = v + 1; }
		if (3 * g + 2 >= 9) count = best ? count + 1 : 0;
		s->bp[g] = count >= 3 && edge < 3 ? best : 0;
	}
}
static void buffer(struct side *s, int y, int *bpg)
{
	const struct cfg *c = s->c;
	int target = y ? -(c->nfl >> 11) : c->first_bpg, inc = y ? c->nfl : -(c->first_bpg << 11);
	if (!s->group) { s->scale = c->init_scale; s->scale_n = 1; }
	else if (!y && s->scale > 8) { if (++s->scale_n >= c->dec_interval) { s->scale_n = 0; s->scale--; } }
	else if (s->inc_start) { if (++s->scale_n >= c->inc_interval) { s->scale_n = 0; s->scale++; } }
	if (s->pixels < XMIT) {
		int n = s->pixels ? s->pixels - s->prev_pixels : 3;
		inc -= BPP * MIN(XMIT - s->pixels, n) << 11;
	} else if (c->inc_interval && !s->inc_start && y && s->xform > 0) { s->scale = 9; s->scale_n = 0; s->inc_start = 1; }
	s->prev_pixels = s->pixels;
	target -= c->slice_bpg >> 11; inc += c->slice_bpg;
	s->frac += inc; s->xform += s->frac >> 11; s->frac &= 2047;
	if (s->xform < c->final_offset) s->clamp = 1;
	if (s->clamp) s->xform = MIN(s->xform, c->final_offset);
	*bpg = target;
}
static void rate(struct side *s, int bpg)
{
	const struct table *t = &s->c->t;
	int size = s->unit[0] + s->unit[1] + s->unit[2], old = s->rc_size, prev = s->st_qp, prev2 = s->prev_qp, ofs = s->xform - MODEL, r, model, tgt, lo, hi, step, qp, cur, i, avoid;
	for (i = 0; i < 3; i++) if (++s->pixels >= XMIT) s->full -= BPP;
	model = s->scale * (s->full + ofs) >> 3;
	avoid = s->full + ofs > -172;
	for (i = 14; i > 0; i--) if (model > thresh[i - 1] - MODEL) break;
	if (s->full < 0 || model > 0) s->bad = 1;
	r = s->range; s->range = i;
	tgt = MAX(0, 3 * BPP + t->ofs[r] + bpg); lo = MAX(0, tgt - TGT); hi = tgt + TGT; step = (s->coded - tgt) >> 1;
	if (size == 3) qp = MAX(t->min[r] / 2, prev - 1);
	else if (s->coded < lo && size < lo) qp = MAX(t->min[r], prev - 1);
	else if (s->full >= 64 && s->coded > hi) {
		int calm = size * 2 < old * EDGE;
		cur = qp = MAX(prev, t->min[r]);
		if (prev2 == cur ? calm : prev2 < cur ? calm && cur < LIMIT : cur < LIMIT) qp = MIN(t->max[r], cur + step);
	} else qp = prev;
	if (avoid) qp = t->max[14];
	s->rc_size = size; s->st_qp = qp; s->prev_qp = prev;
}
static int flat(struct side *s, int (*o)[W + 2 * PAD], int x)
{
	int qp = MAX(s->qp - SOME_DELTA, 0);
	for (int pass = 0; pass < 2; pass++) {
		int some = 1, very = 1;
		if (x + 1 + pass >= W) return 0;
		for (int k = 0; k < 3; k++) {
			int l = INT_MAX, h = -1;
			for (int i = pass; i < (pass ? 7 : 4); i++) { int p = o[k][PAD + MIN(x + i, W - 1)]; l = MIN(l, p); h = MAX(h, p); }
			some &= h - l <= MAX(FLAT_THRESH, 1 << qlev(qp, k)); very &= h - l <= FLAT_THRESH;
		}
		if (very) return 2;
		if (some) return 1;
	}
	return 0;
}
static void flat_find(struct side *s, int (*o)[W + 2 * PAD], int x)
{
	int m = s->group % 4, sent = s->qp >= FLAT_MIN && s->qp <= FLAT_MAX;
	if (m == 3 && sent) {
		s->prev_is_flat = s->first_flat >= 0; s->prev_first_flat = -1;
		for (int i = 0; i < 4; i++) {
			int f = flat(s, o, x + 3 * (i + 1));
			if (!s->prev_is_flat && f) { s->prev_first_flat = i; s->prev_flat_type = f - 1; break; }
			s->prev_is_flat = f;
		}
	} else if (m == 3) s->prev_first_flat = -1;
	else if (m == 0) { s->first_flat = s->prev_first_flat; s->flat_type = s->prev_flat_type; }
}
static void flat_qp(struct side *s)
{
	if (s->first_flat < 0 || s->group % 4 != s->first_flat || s->qp >= s->c->t.max[14]) return;
	s->st_qp = !s->flat_type || s->qp < SOME_QP ? MAX(s->st_qp - SOME_DELTA, 0) : VERY_QP;
}
static void flat_bits(struct side *s)
{
	int m = s->group % 4;
	if (m == 3 && s->qp >= FLAT_MIN && s->qp <= FLAT_MAX) {
		if (s->enc) put(s, 0, s->prev_first_flat >= 0, 1); else s->prev_first_flat = get(s, 0, 1) - 1;
	} else if (m == 3 && !s->enc) s->prev_first_flat = -1;
	if (m == 0) {
		if (!s->enc && s->prev_first_flat < 0) { s->first_flat = -1; return; }
		if (s->enc && s->first_flat < 0) return;
		if (s->enc) { if (s->qp >= SOME_QP) put(s, 0, s->flat_type, 1); else s->flat_type = 0; put(s, 0, s->first_flat, 2); }
		else { s->flat_type = s->qp >= SOME_QP ? get(s, 0, 1) : 0; s->first_flat = get(s, 0, 2); }
	}
}
static void sizes_done(struct side *s, int k, const int *need, int top)
{
	s->unit[k] = top * 3 + 1; s->pred[k] = (2 + need[0] + need[1] + 2 * need[2]) >> 2;
}
/* One group of three pixels. o: the line to encode, or nothing for the decoder */
static void group(struct side *s, int (*o)[W + 2 * PAD], int y, int x)
{
	int bpg, rec[3][3], recm[3][3], err[3] = { 0 }, errm[3] = { 0 }, erri[3] = { 0 }, was = s->ich, hit = 1, k, i, j;
	s->old_qp = s->qp; s->qp = s->prev_qp; s->coded = 0;
	if (o) {
		flat_find(s, o, x);      /* what the last group announced is valid from here on */
		for (k = 0; k < 3; k++) {
			int q = qlev(s->qp, k), m = (1 << (depth(k) - 1)) + s->left[k] % (1 << q), top = (1 << depth(k)) - 1, half = 1 << (depth(k) - q - 1);
			for (i = 0; i < 3; i++) {
				int v = o[k][PAD + x + i], p = predict(s, k, x, i, y, q);
				s->res[k][i] = quant(v - p, q); s->mid[k][i] = CLAMP(quant(v - m, q), -half, half - 1);	/* rounding must not leave the bits there are */
				rec[k][i] = CLAMP(p + s->res[k][i] * (1 << q), 0, top); recm[k][i] = CLAMP(m + s->mid[k][i] * (1 << q), 0, top);
				err[k] = MAX(err[k], abs(v - rec[k][i]) >> 2); errm[k] = MAX(errm[k], abs(v - recm[k][i]) >> 2);
				/* The next pixel's prediction uses the residuals, as in the decoder */
				s->cur[k][PAD + x + i] = rec[k][i];
			}
		}
		for (i = 0; i < 3; i++) {
			int best = INT_MAX, p[3];
			for (j = 0; j < 32; j++) {
				int sad, ok = 1;
				if (!s->valid[j] && !(y && j >= 25)) continue;
				ich_get(s, j, y, x, p);
				for (k = 0; k < 3; k++) ok &= abs(p[k] - o[k][PAD + x + i]) <= (1 << qlev(s->qp, k)) / 2;
				sad = 2 * abs(p[0] - o[0][PAD + x + i]) + abs(p[1] - o[1][PAD + x + i]) + abs(p[2] - o[2][PAD + x + i]);
				if (ok && sad < best) { best = sad; s->look[i] = j; }
			}
			if (best == INT_MAX) { hit = 0; break; }
			ich_get(s, s->look[i], y, x, p);
			for (k = 0; k < 3; k++) erri[k] = MAX(erri[k], abs(p[k] - o[k][PAD + x + i]) >> 2);
		}
	}
	flat_bits(s);
	s->prev_ich = was; s->ich = 0;
	if (o) {
		int force = s->pixels + 3 >= XMIT && s->full < 3 * BPP + 8, need[3][3], top[3], cost = 0, e_p = 0, e_i = 0;
		for (k = 0; k < 3; k++) {
			int m = depth(k) - qlev(s->qp, k), a = adj_pred(s, k);
			top[k] = 0;
			for (i = 0; i < 3; i++) top[k] = MAX(top[k], need[k][i] = size_of(s->res[k][i]));
			s->use_mid[k] = force || top[k] >= m;
			if (s->use_mid[k]) top[k] = need[k][0] = need[k][1] = need[k][2] = m;
			cost += top[k] < a ? 1 + 3 * a : top[k] - a + 3 * top[k] + !(top[k] == m && k);
			e_p += log2up(s->use_mid[k] ? errm[k] : err[k]) * (k ? 1 : 2); e_i += log2up(erri[k]) * (k ? 1 : 2);
		}
		if (was && top[0] < depth(0) - qlev(s->qp, 0)) cost++;
		if (hit && !force) {
			int esc = depth(0) + 1 - qlev(s->qp, 0) - adj_pred(s, 0);
			if (e_i <= e_p && (was ? 1 : esc) + 15 + 4 * e_i < cost + 4 * e_p) {
				s->ich = 1;
				if (was) put(s, 0, 1, 1); else put(s, 0, 0, esc);
				for (i = 0; i < 3; i++) put(s, i, s->look[i], 5);
			}
		}
		if (!s->ich) for (k = 0; k < 3; k++) {
			int m = depth(k) - qlev(s->qp, k), a = adj_pred(s, k), size = MAX(a, top[k]), pre = size - a + (!k && was), most = m + !k - a;
			if (pre == most) put(s, k, 0, most); else put(s, k, 1, pre + 1);
			for (i = 0; i < 3; i++) put(s, k, (s->use_mid[k] ? s->mid[k][i] : s->res[k][i]) & ((1 << size) - 1), size);
			sizes_done(s, k, need[k], top[k]);
			if (s->use_mid[k]) for (i = 0; i < 3; i++) s->cur[k][PAD + x + i] = recm[k][i];
		}
	} else {
		for (k = 0; k < 3; k++) {
			int q = qlev(s->qp, k), m = depth(k) - q, a = adj_pred(s, k), pre = 0, most = m + !k - a, size, need[3], top = 0;
			while (pre < most && !get(s, k, 1)) pre++;
			if (!k) {
				if (was ? pre == 0 : a + pre > m) { s->ich = 1; break; }
				pre -= was;
			}
			size = a + pre;
			for (i = 0; i < 3; i++) {
				int v = get(s, k, size);
				s->res[k][i] = size && v >> (size - 1) & 1 ? v - (1 << size) : v;
				top = MAX(top, need[i] = size_of(s->res[k][i]));
			}
			if (size >= m) { size = m; top = need[0] = need[1] = need[2] = m; }
			for (i = 0; i < 3; i++) {
				int p = size == m ? (1 << (depth(k) - 1)) + s->left[k] % (1 << q) : predict(s, k, x, i, y, q);
				s->cur[k][PAD + x + i] = CLAMP(p + s->res[k][i] * (1 << q), 0, (1 << depth(k)) - 1);
			}
			sizes_done(s, k, need, top);
		}
		if (s->ich) for (i = 0; i < 3; i++) s->look[i] = get(s, i, 5);
	}
	if (s->ich) {
		int p[3][3];
		for (i = 0; i < 3; i++) ich_get(s, s->look[i], y, x, p[i]);
		for (i = 0; i < 3; i++) for (k = 0; k < 3; k++) s->cur[k][PAD + x + i] = p[i][k];
		s->unit[0] = 16; s->unit[1] = s->unit[2] = 0;
	}
	for (k = 0; k < 3; k++) s->left[k] = s->cur[k][PAD + x + 2];
	for (i = 0; i < 3; i++) { int p[3]; for (k = 0; k < 3; k++) p[k] = s->cur[k][PAD + x + i]; ich_put(s, y, p); }
	flat_qp(s);
	s->full += s->coded;
	buffer(s, y, &bpg); s->group++; rate(s, bpg);
}
static void line_end(struct side *s)
{
	for (int k = 0; k < 3; k++) {
		for (int i = 0; i < PAD; i++) { s->cur[k][i] = s->cur[k][PAD]; s->cur[k][PAD + W + i] = s->cur[k][PAD + W - 1]; }
		/* 11 bits are kept, that is all of them */
		memcpy(s->prev[k], s->cur[k], sizeof(s->prev[k]));
	}
	block_search(s);
	for (int k = 0; k < 3; k++) for (int i = 0; i < PAD; i++) s->cur[k][i] = 1 << (depth(k) - 1);
}
/* As drm_dsc_compute_rc_parameters() for these sizes */
static void derive(struct cfg *c, int first)
{
	int total, fin;
	int slice_bits = 8 * (W * BPP / 8) * H, extra = 3 * (48 + (4 * BPC + 4) - 2);
	while (extra > 0 && (slice_bits - extra) % 48) extra--;
	c->first_bpg = first; c->nfl = (first * 2048 + H - 2) / (H - 1); total = G * H;
	c->slice_bpg = (2048 * (MODEL - INIT_OFFSET + extra) + total - 1) / total;
	c->init_scale = 8 * MODEL / (MODEL - INIT_OFFSET); c->dec_interval = G / (c->init_scale - 8);
	fin = MODEL - (XMIT * 8 * BPP + 4) / 8 + extra; c->final_offset = fin;
	{ int s = 8 * MODEL / (MODEL - fin); c->inc_interval = s > 9 ? 2048 * fin / ((s - 9) * (c->nfl + c->slice_bpg)) : 0; }
}
static void load(struct cfg *c, const char *f)
{
	FILE *h = fopen(f, "r");
	for (int i = 0; i < 15; i++) if (!h || fscanf(h, "%d %d %d", &c->t.min[i], &c->t.max[i], &c->t.ofs[i]) != 3) { fprintf(stderr, "no table: %s\n", f); exit(2); }
	fclose(h);
}
int main(int n, char **a)
{
	static struct side e, d; static struct cfg ce, cd; static int org[3][W + 2 * PAD], keep[3][H][W], out[3][H][W];
	int w, h, m, lost = 0, slices = 0, pix = 0; unsigned char *in, *res; FILE *f;
	if (n < 5) return 2;
	load(&ce, a[3]); load(&cd, a[4]); derive(&ce, n > 5 ? atoi(a[5]) : 12); derive(&cd, n > 6 ? atoi(a[6]) : 12);
	f = fopen(a[1], "rb");
	if (!f || fscanf(f, "P6 %d %d %d", &w, &h, &m) != 3 || w != W || h % H || m != 255) { fprintf(stderr, "picture must be 1080 wide\n"); return 2; }
	fgetc(f); in = malloc(3 * w * h); res = malloc(3 * w * h);
	if (fread(in, 1, 3 * w * h, f) != (size_t)(3 * w * h)) return 2;
	fclose(f);
	for (int top = 0; top < h; top += H) {
		int at_y = -1, at_x = 0;
		start(&e, &ce, 1);
		for (int k = 0; k < 3; k++) stream[k].w = stream[k].r = 0;
		for (int y = 0; y < H; y++) {
			for (int x = 0; x < W + PAD; x++) {
				const unsigned char *p = in + 3 * ((top + y) * W + MIN(x, W - 1));
				int r = p[0] << 2 | p[0] >> 6, g = p[1] << 2 | p[1] >> 6, b = p[2] << 2 | p[2] >> 6, co = r - b, t = b + (co >> 1), cg = g - t;
				org[0][PAD + x] = t + (cg >> 1); org[1][PAD + x] = co + 1024; org[2][PAD + x] = cg + 1024;
			}
			for (int x = 0; x < W; x += 3) group(&e, org, y, x);
			for (int k = 0; k < 3; k++) memcpy(keep[k][y], e.cur[k] + PAD, sizeof(keep[k][y]));
			line_end(&e);
		}
		if (e.bad) { fprintf(stderr, "encoder: buffer model left its limits in slice %d\n", top / H); return 3; }
		start(&d, &cd, 0);
		for (int y = 0; y < H; y++) {
			for (int x = 0; x < W; x += 3) group(&d, NULL, y, x);
			for (int k = 0; k < 3; k++) memcpy(out[k][y], d.cur[k] + PAD, sizeof(out[k][y]));
			line_end(&d);
		}
		for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
			int yy = out[0][y][x], co = out[1][y][x] - 1024, cg = out[2][y][x] - 1024, t = yy - (cg >> 1), g = cg + t, b = t - (co >> 1), r = co + b;
			unsigned char *p = res + 3 * ((top + y) * W + x);
			int same = keep[0][y][x] == yy && keep[1][y][x] - 1024 == co && keep[2][y][x] - 1024 == cg;
			p[0] = CLAMP(r, 0, 1023) >> 2; p[1] = CLAMP(g, 0, 1023) >> 2; p[2] = CLAMP(b, 0, 1023) >> 2;
			if (!same) { pix++; if (at_y < 0) { at_y = y; at_x = x; } }
		}
		slices++;
		if (at_y >= 0) { lost++; printf("slice %d (line %d of the picture): the two sides part at line %d, pixel %d\n", top / H, top + at_y, at_y, at_x); }
	}
	printf("%d of %d slices wrong, %d pixels differ\n", lost, slices, pix);
	f = fopen(a[2], "wb"); fprintf(f, "P6\n%d %d\n255\n", w, h); fwrite(res, 1, 3 * w * h, f); fclose(f);
	return 0;
}
