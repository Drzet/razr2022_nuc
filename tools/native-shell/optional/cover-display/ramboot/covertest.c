// SPDX-License-Identifier: GPL-2.0-only
/*
 * Cover display test for the RAM image: plain DRM/KMS calls, no libraries.
 *
 *   covertest [--virtual] [--short]    run the test, then keep both screens going
 *   covertest --ppm DIR                write the test pictures as files (offline)
 *
 * Log lines: "T <uptime> text" and "R <name> <value>" for the report.
 */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <drm/drm.h>
#include <drm/drm_mode.h>
#include "font.h"	/* made by build-ramboot from lib/fonts/font_8x16.c */

/* The inner display's image builds this file with -DINNER, see ../../inner-display. */
#ifdef INNER
#define BL "/sys/class/backlight/oneli-inner/"
#define NAME "INNER"
#define TOP 3515
#define MINE(m) ((m)->hdisplay == 1080)
#define TABLE "/sys/module/panel_oneli_inner/parameters/dsc_table"
#else
#define BL "/sys/class/backlight/oneli-cover/"
#define NAME "COVER"
#define TOP 255
#define MINE(m) 1
#endif
#define MAXOUT 4

struct buf { uint32_t handle, fb, pitch; uint64_t size; uint8_t *map; };
struct out {
	uint32_t conn, crtc, type; int turned, on, cover, tried, has_fast;
	struct drm_mode_modeinfo mode, fast; struct buf b[2]; int front;
	int waiting, flips, late, draws; double sent, first, last, drawing;
};

static int fd = -1, type_wanted = DRM_MODE_CONNECTOR_DSI, brief;
static struct out outs[MAXOUT]; static int nout;

static double now(void)
{
	struct timespec t; clock_gettime(CLOCK_BOOTTIME, &t); return t.tv_sec + t.tv_nsec / 1e9;
}

static void say(const char *kind, const char *fmt, ...)
{
	va_list a; va_start(a, fmt);
	if (*kind == 'T') printf("T %.1f ", now()); else printf("R ");
	vprintf(fmt, a); va_end(a); putchar('\n'); fflush(stdout);
}

static int io(unsigned long r, void *p)
{
	int e; do e = ioctl(fd, r, p); while (e < 0 && (errno == EINTR || errno == EAGAIN)); return e;
}

/* ---- pictures ---------------------------------------------------------- */
struct pic { uint8_t *p; uint32_t w, h, pitch; int turned; };

static void box(struct pic *s, int x, int y, int w, int h, uint32_t c)
{
	for (int j = y; j < y + h; j++) for (int i = x; i < x + w; i++) {
		if (i < 0 || j < 0 || i >= (int)s->w || j >= (int)s->h) continue;
		int a = s->turned ? (int)s->w - 1 - i : i, b = s->turned ? (int)s->h - 1 - j : j;
		((uint32_t *)(s->p + (size_t)b * s->pitch))[a] = c;
	}
}

static void text(struct pic *s, int cx, int y, int z, uint32_t c, const char *t)
{
	int x = cx - (int)strlen(t) * 4 * z;
	for (; *t; t++, x += 8 * z) for (int r = 0; r < 16; r++) for (int b = 0; b < 8; b++)
		if (font[(uint8_t)*t * 16 + r] & (0x80 >> b)) box(s, x + b * z, y + r * z, z, z, c);
}

/* The width matters only for the tall inner screen. */
static int size_of_text(int w, int h) { int z = h / 200 < w / 266 ? h / 200 : w / 266; return z ? z : 1; }

static void test_picture(struct pic *s, const char *name)
{
	static const uint32_t bar[8] = { 0xffffff, 0xffff00, 0x00ffff, 0x00ff00, 0xff00ff, 0xff0000, 0x0000ff, 0x000000 };
	int w = s->w, h = s->h, z = size_of_text(w, h); char size[32];
	box(s, 0, 0, w, h, 0x202020);
	for (int i = 0; i < 8; i++) box(s, w * i / 8, h * 45 / 100, w * (i + 1) / 8 - w * i / 8, h * 20 / 100, bar[i]);
	for (int i = 0; i < 32; i++) box(s, w * i / 32, h * 67 / 100, w * (i + 1) / 32 - w * i / 32, h * 10 / 100, 0x010101 * (i * 255 / 31));
	/* One pixel white frame: shows cut or shifted edges. */
	box(s, 0, 0, w, 1, 0xffffff); box(s, 0, h - 1, w, 1, 0xffffff); box(s, 0, 0, 1, h, 0xffffff); box(s, w - 1, 0, 1, h, 0xffffff);
	for (int i = 0; i < h / 12; i++) box(s, w / 2 - i, h / 40 + i, 2 * i + 1, 1, 0x00ff00);
	text(s, w / 2, h * 12 / 100, z, 0x00ff00, "TOP");
	text(s, w / 2, h * 22 / 100, z * 2, 0xffffff, name);
	snprintf(size, sizeof(size), "%dx%d", w, h); text(s, w / 2, h * 37 / 100 - z, z, 0xc0c0c0, size);
	text(s, w / 8, h * 3 / 100 + z * 2, z, 0xc0c0c0, "LEFT"); text(s, w * 7 / 8, h * 3 / 100 + z * 2, z, 0xc0c0c0, "RIGHT");
}

static void marker(struct pic *s, int n, const char *note)
{
	int w = s->w, h = s->h, z = size_of_text(w, h), y = h * 80 / 100, k = h / 20;
	box(s, 2, y, w - 4, h - y - 2, 0x101010);
	box(s, 2 + (n * (w / 120 ? w / 120 : 1)) % (w - k - 4), y + 2, k, k, 0xff8000);
	text(s, w / 2, y + k + z * 2, z, 0xffffff, note);
}

static struct pic view(struct out *o, int b)
{
	return (struct pic){ o->b[b].map, o->mode.hdisplay, o->mode.vdisplay, o->b[b].pitch, o->turned };
}

/* ---- display ----------------------------------------------------------- */
static int make(struct out *o, struct buf *b)
{
	struct drm_mode_create_dumb c = { .width = o->mode.hdisplay, .height = o->mode.vdisplay, .bpp = 32 };
	struct drm_mode_map_dumb m = { 0 };
	struct drm_mode_fb_cmd f;
	if (io(DRM_IOCTL_MODE_CREATE_DUMB, &c)) return -1;
	b->handle = c.handle; b->pitch = c.pitch; b->size = c.size; m.handle = c.handle;
	f = (struct drm_mode_fb_cmd){ .width = c.width, .height = c.height, .pitch = c.pitch, .bpp = 32, .depth = 24, .handle = c.handle };
	if (io(DRM_IOCTL_MODE_ADDFB, &f) || io(DRM_IOCTL_MODE_MAP_DUMB, &m)) return -1;
	b->fb = f.fb_id; b->map = mmap(NULL, b->size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, m.offset);
	return b->map == MAP_FAILED ? -1 : 0;
}

static void drop(struct buf *b)
{
	struct drm_mode_destroy_dumb d = { .handle = b->handle };
	if (b->fb) io(DRM_IOCTL_MODE_RMFB, &b->fb);
	if (b->map && b->map != MAP_FAILED) munmap(b->map, b->size);
	if (b->handle) io(DRM_IOCTL_MODE_DESTROY_DUMB, &d);
	memset(b, 0, sizeof(*b));
}

static int crtc(struct out *o, int on)
{
	struct drm_mode_crtc c = { .crtc_id = o->crtc };
	if (on) {
		c.fb_id = o->b[o->front].fb; c.set_connectors_ptr = (uintptr_t)&o->conn; c.count_connectors = 1;
		c.mode = o->mode; c.mode_valid = 1;
	}
	int e = io(DRM_IOCTL_MODE_SETCRTC, &c) ? -errno : 0;
	o->on = on && !e; o->waiting = 0;
	return e;
}

static int turned(uint32_t conn)
{
	uint32_t id[64]; uint64_t val[64];
	struct drm_mode_obj_get_properties g = { .props_ptr = (uintptr_t)id, .prop_values_ptr = (uintptr_t)val, .count_props = 64,
		.obj_id = conn, .obj_type = DRM_MODE_OBJECT_CONNECTOR };
	if (io(DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &g)) return 0;
	for (uint32_t i = 0; i < g.count_props && i < 64; i++) {
		struct drm_mode_get_property p = { .prop_id = id[i] };
		if (!io(DRM_IOCTL_MODE_GETPROPERTY, &p) && !strcmp(p.name, "panel orientation")) return val[i] == 1;
	}
	return 0;
}

/* Fill outs[] with newly connected screens, switch off lost ones. */
static void scan(void)
{
	uint32_t crtcs[16], conns[16], encs[32];
	struct drm_mode_card_res r = { .crtc_id_ptr = (uintptr_t)crtcs, .connector_id_ptr = (uintptr_t)conns, .encoder_id_ptr = (uintptr_t)encs,
		.count_crtcs = 16, .count_connectors = 16, .count_encoders = 32 };
	if (io(DRM_IOCTL_MODE_GETRESOURCES, &r)) { say("T", "no display resources: %s", strerror(errno)); return; }
	for (uint32_t i = 0; i < r.count_connectors && i < 16; i++) {
		struct drm_mode_modeinfo md[64]; uint32_t ce[8];
		struct drm_mode_get_connector c = { .connector_id = conns[i] };
		int k; for (k = 0; k < nout && outs[k].conn != conns[i]; k++) ;
		if (io(DRM_IOCTL_MODE_GETCONNECTOR, &c)) continue;	/* probes the connector */
		if (c.connection != 1) {
			if (k < nout) {
				say("T", "screen %u disconnected", conns[i]); crtc(&outs[k], 0);
				drop(&outs[k].b[0]); drop(&outs[k].b[1]); outs[k] = outs[--nout];
			}
			continue;
		}
		if (k < nout || nout == MAXOUT || !c.count_modes || c.connector_type == DRM_MODE_CONNECTOR_WRITEBACK) continue;
		c.count_props = 0; c.count_modes = c.count_modes > 64 ? 64 : c.count_modes; c.count_encoders = c.count_encoders > 8 ? 8 : c.count_encoders;
		uint32_t want = c.count_modes;
		c.modes_ptr = (uintptr_t)md; c.encoders_ptr = (uintptr_t)ce;
		if (io(DRM_IOCTL_MODE_GETCONNECTOR, &c) || c.count_modes != want) continue;
		struct out *o = &outs[nout]; memset(o, 0, sizeof(*o));
		o->conn = conns[i]; o->type = c.connector_type; o->mode = md[0]; o->cover = o->type == (uint32_t)type_wanted && MINE(&md[0]);
		for (uint32_t m = 0; m < want; m++) if (md[m].type & DRM_MODE_TYPE_PREFERRED) { o->mode = md[m]; break; }
		/* The panel driver's second mode: same picture, faster link. */
		for (uint32_t m = 0; o->cover && m < want; m++)
			if (md[m].hdisplay == o->mode.hdisplay && md[m].vdisplay == o->mode.vdisplay && md[m].clock > o->mode.clock) { o->fast = md[m]; o->has_fast = 1; }
		for (uint32_t e = 0; e < c.count_encoders && !o->crtc; e++) {
			struct drm_mode_get_encoder g = { .encoder_id = ce[e] };
			if (io(DRM_IOCTL_MODE_GETENCODER, &g)) continue;
			for (uint32_t x = 0; x < r.count_crtcs && x < 16; x++) {
				int used = 0; for (int q = 0; q < nout; q++) used |= outs[q].crtc == crtcs[x];
				if (!used && (g.possible_crtcs & (1u << x))) { o->crtc = crtcs[x]; break; }
			}
		}
		o->turned = turned(o->conn);
		say("T", "screen %u: type %u, %ux%u@%u, turned %d, pipe %u", o->conn, o->type, o->mode.hdisplay, o->mode.vdisplay, o->mode.vrefresh, o->turned, o->crtc);
		if (!o->crtc || make(o, &o->b[0]) || make(o, &o->b[1])) { say("T", "cannot use it: %s", strerror(errno)); drop(&o->b[0]); drop(&o->b[1]); continue; }
		nout++;
	}
}

#ifdef INNER
static const char *title = "FIRST";	/* the first picture is judged separately */
#else
static const char *title = NAME;
#endif
static void show(struct out *o)
{
	for (int b = 0; b < 2; b++) { struct pic p = view(o, b); test_picture(&p, o->cover ? title : o->type == DRM_MODE_CONNECTOR_DSI ? "COVER" : "MONITOR"); marker(&p, 0, "test picture"); }
}

static void events(int ms)
{
	struct pollfd p = { .fd = fd, .events = POLLIN }; char b[1024];
	if (poll(&p, 1, ms) <= 0) return;
	ssize_t n = read(fd, b, sizeof(b));
	for (ssize_t i = 0; i + (ssize_t)sizeof(struct drm_event) <= n;) {
		struct drm_event *e = (void *)(b + i);
		if (e->type == DRM_EVENT_FLIP_COMPLETE) {
			struct out *o = (void *)(uintptr_t)((struct drm_event_vblank *)e)->user_data;
			double t = now(); o->waiting = 0; if (!o->flips++) o->first = t; o->last = t;
		}
		i += e->length;
	}
}

/*
 * Move the marker on every lit screen as fast as each accepts pictures.
 * ready = 1: swap two finished pictures, so that drawing cannot be the brake.
 */
static void run2(double secs, int pause_ms, const char *note, int ready)
{
	static int n; double end = now() + secs;
	for (int i = 0; i < nout; i++) outs[i].flips = outs[i].late = outs[i].waiting = outs[i].draws = 0, outs[i].drawing = 0;
	while (now() < end) {
		n++;
		for (int i = 0; i < nout; i++) {
			struct out *o = &outs[i];
			if (!o->on) continue;
			if (o->waiting) { if (now() - o->sent > 1) { o->late++; o->waiting = 0; } continue; }
			if (!ready) {
				double t = now(); struct pic p = view(o, !o->front);
				marker(&p, n, note); o->drawing += now() - t; o->draws++;
			}
			struct drm_mode_crtc_page_flip f = { .crtc_id = o->crtc, .fb_id = o->b[!o->front].fb, .flags = DRM_MODE_PAGE_FLIP_EVENT, .user_data = (uintptr_t)o };
			if (io(DRM_IOCTL_MODE_PAGE_FLIP, &f)) { if (errno != EBUSY) o->late++; continue; }
			o->front = !o->front; o->waiting = 1; o->sent = now();
		}
		events(20); if (pause_ms) usleep(pause_ms * 1000);
	}
	for (int i = 0; i < 50; i++) { int w = 0; for (int k = 0; k < nout; k++) w |= outs[k].waiting; if (!w) break; events(20); }
}

static void run(double secs, int pause_ms, const char *note) { run2(secs, pause_ms, note, 0); }

static double fps(struct out *o) { return o->flips > 1 && o->last > o->first ? (o->flips - 1) / (o->last - o->first) : 0; }

/* Speed with drawing and with finished pictures, at the current link speed. */
static void speed(struct out *o, const char *name, const char *note)
{
	run(brief ? 1 : 6, 0, note);
	say("R", "%s_drawn %.1f", name, fps(o)); say("R", "%s_draw_ms %.1f", name, o->draws ? o->drawing / o->draws * 1000 : 0);
	say("R", "%s_missed %d", name, o->late);
	for (int b = 0; b < 2; b++) { struct pic p = view(o, b); marker(&p, 20 + 40 * b, note); }
	run2(brief ? 1 : 6, 0, note, 1);
	say("R", "%s_ready %.1f", name, fps(o)); say("R", "%s_ready_missed %d", name, o->late);
}

static void bright(int v)
{
	FILE *f = fopen(BL "brightness", "w"); int ok = f && fprintf(f, "%d", v * TOP / 255) > 0; if (f) ok &= !fclose(f);
	say("T", "brightness %d of 255: %s", v, ok ? "accepted" : strerror(errno)); say("R", "brightness_%d %s", v, ok ? "ok" : "failed");
}

static int ppm(const char *dir)
{
	static const struct { const char *n; int w, h; } v[] = { { "COVER", 800, 600 }, { "MONITOR", 2560, 1440 }, { "TABLE 0", 1080, 2400 } };
	for (int i = 0; i < 3; i++) for (int t = 0; t < 2; t++) {
		struct pic p = { calloc(v[i].h, v[i].w * 4), v[i].w, v[i].h, v[i].w * 4, t }; char f[256];
		test_picture(&p, v[i].n); marker(&p, 30, "test picture");
		snprintf(f, sizeof(f), "%s/%s%s.ppm", dir, v[i].n, t ? "-turned" : ""); FILE *o = fopen(f, "w"); if (!o) return 1;
		fprintf(o, "P6 %d %d 255\n", v[i].w, v[i].h);
		for (int k = 0; k < v[i].w * v[i].h; k++) { uint8_t *c = p.p + k * 4; putc(c[2], o); putc(c[1], o); putc(c[0], o); }
		fclose(o); free(p.p);
	}
	return 0;
}

#ifdef INNER
/* The same picture with each set of compression parameters: only the eye can judge. */
static void tables(struct out *o)
{
	static const char *const n[] = { "TABLE 0", "TABLE 1", "TABLE 2" };
	for (int t = 0; t < 4; t++) {	/* ends on 0 again */
		FILE *f = fopen(TABLE, "w"); int ok = f && fprintf(f, "%d", t % 3) > 0; if (f) ok &= !fclose(f);
		int e = crtc(o, 0); title = t < 3 ? n[t] : NAME; show(o); if (!e) e = crtc(o, 1);
		if (t < 3) say("R", "table_%d %s", t, !ok ? "not set" : e ? strerror(-e) : "ok");
		run(brief ? 1 : 10, 0, "clean picture? any stripes?");
	}
}

/* Cover first, then the inner one: it gets another path through the display hardware. */
static void other_order(void)
{
	struct out *in = NULL, *co = NULL; int e;
	for (int i = 0; i < nout; i++) { if (outs[i].cover) in = &outs[i]; else if (outs[i].type == DRM_MODE_CONNECTOR_DSI) co = &outs[i]; }
	if (!in || !co) { say("R", "other_order no cover"); return; }
	crtc(in, 0); crtc(co, 0); show(co); e = crtc(co, 1); show(in); if (!e) e = crtc(in, 1);
	say("R", "other_order %s", e ? strerror(-e) : "ok");
	run(brief ? 1 : 6, 0, "other order"); say("R", "other_order_fps %.1f", fps(in));
}
#endif

int main(int argc, char **argv)
{
	struct out *c = NULL; int e;
	for (int i = 1; i < argc; i++) {
		if (!strcmp(argv[i], "--ppm") && i + 1 < argc) return ppm(argv[i + 1]);
		if (!strcmp(argv[i], "--virtual")) type_wanted = DRM_MODE_CONNECTOR_VIRTUAL;
		if (!strcmp(argv[i], "--short")) brief = 1;
	}
	for (int i = 0; i < 100 && fd < 0; i++) { for (int k = 0; k < 4 && fd < 0; k++) {
		char p[32]; struct drm_mode_card_res r = { 0 }; snprintf(p, sizeof(p), "/dev/dri/card%d", k);
		fd = open(p, O_RDWR | O_CLOEXEC);
		if (fd >= 0 && (io(DRM_IOCTL_MODE_GETRESOURCES, &r) || !r.count_connectors)) { close(fd); fd = -1; } }
		if (fd < 0) usleep(200000); }
	if (fd < 0) { say("R", "display_driver missing"); return 1; }
	say("R", "display_driver ok");
	if (io(DRM_IOCTL_SET_MASTER, NULL)) say("T", "not in control of the display: %s", strerror(errno));
	scan();
	for (int i = 0; i < nout; i++) if (outs[i].cover) c = &outs[i];
	say("R", "cover_found %s", c ? "yes" : "no"); if (!c) return 1;

	bright(80); show(c); e = crtc(c, 1);
	say("R", "cover_on %s", e ? strerror(-e) : "ok"); if (e) return 1;
	say("T", "1 test picture"); sleep(brief ? 1 : 10);
	say("T", "2 normal link"); speed(c, "normal", "normal link");
	say("T", "3 brightness"); static const int lv[] = { 10, 80, 160, 80 };
	for (int i = 0; i < 4; i++) { bright(lv[i]); run(brief ? 0.3 : 3, 100, lv[i] == 10 ? "dim" : lv[i] == 160 ? "bright" : "normal"); }
	say("T", "4 screen off"); e = crtc(c, 0); say("R", "cover_off %s", e ? strerror(-e) : "ok"); sleep(brief ? 1 : 6);
	say("T", "5 screen on again");
#ifdef INNER
	title = "SECOND";
#endif
	show(c); e = crtc(c, 1); say("R", "cover_on_again %s", e ? strerror(-e) : "ok");
	run(brief ? 1 : 4, 0, "on again");
	if (c->has_fast) {
		struct drm_mode_modeinfo normal = c->mode;
		say("T", "6 fast link"); crtc(c, 0); c->mode = c->fast; show(c); e = crtc(c, 1);
		say("R", "fast_on %s", e ? strerror(-e) : "ok");
		if (!e) speed(c, "fast", "fast link: look for flicker");
		crtc(c, 0); c->mode = normal; show(c); e = crtc(c, 1); say("R", "back_to_normal %s", e ? strerror(-e) : "ok");
	} else say("R", "fast_on not offered");
#ifdef INNER
	tables(c);
#endif
	say("R", "sequence done"); say("T", "7 waiting for the monitor");

	/* Cover keeps moving slowly; a connected monitor gets its own picture. */
	for (int i = 0; !brief || i < 3; i++) {
		scan();
		/* Also a monitor that was connected from the start. */
		for (int k = 0; k < nout; k++) {
			if (outs[k].cover || outs[k].tried) continue;
			outs[k].tried = 1;
			show(&outs[k]); e = crtc(&outs[k], 1);
#ifdef INNER
			if (outs[k].type == DRM_MODE_CONNECTOR_DSI) {
				say("R", "both_on %s", e ? strerror(-e) : "ok");
				if (!e) { run(brief ? 1 : 6, 0, "both screens"); say("R", "both_cover_fps %.1f", fps(&outs[k])); }
				for (int q = 0; !e && q < nout; q++) if (outs[q].cover) say("R", "both_inner_fps %.1f", fps(&outs[q]));
				other_order(); say("R", "second_part done"); continue;
			}
#endif
			say("R", "monitor_on %s", e ? strerror(-e) : "ok");
			if (e) continue;
			run(brief ? 1 : 8, 0, "both screens"); say("R", "monitor_mode %ux%u@%u", outs[k].mode.hdisplay, outs[k].mode.vdisplay, outs[k].mode.vrefresh);
			say("R", "monitor_fps %.1f", fps(&outs[k]));
			for (int q = 0; q < nout; q++) if (outs[q].cover) say("R", "cover_fps_with_monitor %.1f", fps(&outs[q]));
		}
		run(brief ? 0.2 : 2, 200, nout > 1 ? "separate pictures" : "waiting for the monitor");
	}
	return 0;
}
