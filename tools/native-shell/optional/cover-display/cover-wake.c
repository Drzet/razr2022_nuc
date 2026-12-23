// SPDX-License-Identifier: GPL-2.0-only
/*
 * Start the cover display once properly, right after the display driver loads.
 *
 * The first start of its link after boot leaves the panel black and without an
 * answer (cause open, docs/handoffs/oneli-cover-display.md); every start after
 * one off/on works. This does that off/on on the cover alone, before the USB-C
 * side is up, so an external monitor is never touched. Plain kernel calls.
 */
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <drm/drm.h>
#include <drm/drm_mode.h>

#define TRIES 4

static int fd = -1;

static int io(unsigned long r, void *p)
{
	int e; do e = ioctl(fd, r, p); while (e < 0 && (errno == EINTR || errno == EAGAIN)); return e;
}

static int stop(const char *what)
{
	printf("cover-wake: %s: %s\n", what, strerror(errno)); return 1;
}

static int answers(void)
{
	int f = open("/sys/module/panel_oneli_cover/parameters/answers", O_RDONLY); char c = 0;
	if (f >= 0) { if (read(f, &c, 1) != 1) c = 0; close(f); }
	return c == 'Y';
}

int main(void)
{
	uint32_t crtcs[16], conns[16], conn = 0, enc = 0, crtc = 0; struct drm_mode_modeinfo md[8];
	for (int i = 0; i < 50 && fd < 0; i++) { fd = open("/dev/dri/card0", O_RDWR | O_CLOEXEC); if (fd < 0) usleep(100000); }
	if (fd < 0) return stop("no display device");
	struct drm_mode_card_res r = { .crtc_id_ptr = (uintptr_t)crtcs, .connector_id_ptr = (uintptr_t)conns, .count_crtcs = 16, .count_connectors = 16 };
	if (io(DRM_IOCTL_MODE_GETRESOURCES, &r)) return stop("no display resources");
	for (uint32_t i = 0; i < r.count_connectors && i < 16 && !conn; i++) {
		uint32_t e[8]; struct drm_mode_get_connector probe = { .connector_id = conns[i] }, c = { .connector_id = conns[i], .count_modes = 8, .count_encoders = 8,
			.modes_ptr = (uintptr_t)md, .encoders_ptr = (uintptr_t)e };
		/* The call without room for modes is the one that probes. */
		if (io(DRM_IOCTL_MODE_GETCONNECTOR, &probe) || probe.connector_type != DRM_MODE_CONNECTOR_DSI) continue;
		if (io(DRM_IOCTL_MODE_GETCONNECTOR, &c)) continue;
		if (c.count_modes && c.count_modes <= 8 && c.count_encoders) { conn = conns[i]; enc = e[0]; }
	}
	if (!conn) { errno = ENODEV; return stop("no cover display"); }
	struct drm_mode_get_encoder g = { .encoder_id = enc };
	if (io(DRM_IOCTL_MODE_GETENCODER, &g)) return stop("encoder");
	for (uint32_t x = 0; x < r.count_crtcs && x < 16 && !crtc; x++) if (g.possible_crtcs & (1u << x)) crtc = crtcs[x];
	/* A new buffer is all zero: black. */
	struct drm_mode_create_dumb b = { .width = md[0].hdisplay, .height = md[0].vdisplay, .bpp = 32 };
	if (io(DRM_IOCTL_MODE_CREATE_DUMB, &b)) return stop("buffer");
	struct drm_mode_fb_cmd f = { .width = b.width, .height = b.height, .pitch = b.pitch, .bpp = 32, .depth = 24, .handle = b.handle };
	if (io(DRM_IOCTL_MODE_ADDFB, &f)) return stop("picture");
	for (int t = 1; t <= TRIES; t++) {
		struct drm_mode_crtc on = { .set_connectors_ptr = (uintptr_t)&conn, .count_connectors = 1, .crtc_id = crtc, .fb_id = f.fb_id, .mode_valid = 1, .mode = md[0] };
		struct drm_mode_crtc off = { .crtc_id = crtc };
		if (io(DRM_IOCTL_MODE_SETCRTC, &on)) return stop("on");
		if (answers()) { printf("cover-wake: panel answers at start %d\n", t); return 0; }
		usleep(200000);
		if (io(DRM_IOCTL_MODE_SETCRTC, &off)) return stop("off");
		usleep(300000);
	}
	printf("cover-wake: no answer in %d starts\n", TRIES);
	return 1;
}
