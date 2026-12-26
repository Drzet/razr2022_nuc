// SPDX-License-Identifier: GPL-3.0-or-later
/* The driver inside libfprint, over the stand-in phone: what fprintd would do. */
#include <fprint.h>
#include <string.h>
#include <glib/gstdio.h>
#include "mock.h"
static int bad;
#define OK(c, w) do { gboolean _c = (c); g_print("%s %s\n", _c ? "ok  " : "FAIL", w); if (!_c) { bad++; g_print("     seen %s\n     %s\n", mock.seen, e ? e->message : ""); } g_clear_error(&e); } while (0)
static gpointer touch(gpointer u) { g_usleep(900000); mock_finger(1); return u; }
static volatile int tapping; static int steps;
static gpointer taps(gpointer u) { while (tapping) { g_usleep(300000); mock_finger(1); g_usleep(150000); mock_finger(0); } return u; }
static void progress(FpDevice *d, gint n, FpPrint *p, gpointer u, GError *err) { (void)d; (void)p; (void)u; if (!err) steps = n; }
int main(void)
{
	g_autoptr(FpContext) none = NULL; g_autoptr(FpContext) c = NULL; GPtrArray *d; FpDevice *v = NULL; GError *e = NULL; GPtrArray *l; g_autoptr(GPtrArray) gal = NULL; FpPrint *m = NULL, *p = NULL, *en; const char *dir = g_getenv("TA_DIR");

	g_unsetenv("FP_ONELI_FPC"); none = fp_context_new(); OK(fp_context_get_devices(none)->len == 0, "no setting: no device");
	g_setenv("FP_ONELI_FPC", dir, TRUE); c = fp_context_new(); d = fp_context_get_devices(c);
	for (guint i = 0; i < d->len; i++) if (!g_strcmp0(fp_device_get_driver(d->pdata[i]), "fpc_oneli")) v = d->pdata[i];
	OK(v != NULL, "device offered"); if (!v) return 1;
	OK(fp_device_open_sync(v, NULL, &e), "open");
	l = fp_device_list_prints_sync(v, NULL, &e); OK(l && l->len == 0, "list: empty");
	mock.finger = 1; gal = g_ptr_array_new_with_free_func(g_object_unref); mock.seen[0] = 0;
	OK(fp_device_identify_sync(v, gal, NULL, NULL, NULL, &m, &p, &e) && !m && !p && !strstr(mock.seen, "10/3;"), "fprintd's duplicate check: no match, no touch");
	mock.seen[0] = 0; en = fp_device_enroll_sync(v, fp_print_new(v), NULL, NULL, NULL, &e);
	OK(!en && e && strstr(e->message, "refused") && !strstr(mock.seen, "km21001;") && !strstr(mock.seen, "10/3;") && !strstr(mock.seen, "11/1;"), "no identity: saving refused before a touch, none is made");
	/* The identity as the installer puts it there */
	g_file_set_contents("/var/lib/oneli-fingerprint/gatekeeper.secret", "0123456789abcdef0123456789abcdef", 32, NULL); g_chmod("/var/lib/oneli-fingerprint/gatekeeper.secret", 0600);
	{ char h[58]; memset(h, 0x11, 58); g_file_set_contents("/var/lib/oneli-fingerprint/gatekeeper.handle", h, 58, NULL); g_chmod("/var/lib/oneli-fingerprint/gatekeeper.handle", 0600); }
	mock_finger(0); mock.seen[0] = 0; tapping = 1; { GThread *th = g_thread_new("taps", taps, NULL);
	en = fp_device_enroll_sync(v, fp_print_new(v), NULL, progress, NULL, &e); tapping = 0; g_thread_join(th); }
	OK(en && steps >= 2 && !strstr(mock.seen, "km21001;") && strstr(mock.seen, "km21002;") && strstr(mock.seen, "11/3;"), "saving with the identity: finger saved, no new identity"); mock_finger(1);
	l = fp_device_list_prints_sync(v, NULL, &e); OK(l && l->len == 1 && en && fp_print_equal(l->pdata[0], en), "list: the saved finger");
	OK(l && l->len == 1 && fp_device_delete_print_sync(v, l->pdata[0], NULL, &e), "delete, as KDE does"); mock.fingers = 0;
	OK(fp_device_close_sync(v, NULL, &e), "close");
	mock.fingers = mock.match = mock.sticky = 1; OK(fp_device_open_sync(v, NULL, &e), "open again");
	l = fp_device_list_prints_sync(v, NULL, &e); OK(l && l->len == 1, "list: the finger the stand-in holds");
	if (l && l->len == 1) { OK(fp_device_identify_sync(v, l, NULL, NULL, NULL, &m, &p, &e) && m == l->pdata[0], "identify: match");
		gboolean yes = FALSE; mock_finger(0); g_thread_unref(g_thread_new("touch", touch, NULL));
		OK(fp_device_verify_sync(v, l->pdata[0], NULL, NULL, NULL, &yes, NULL, &e) && yes, "verify: match after the finger was lifted"); }
	OK(fp_device_close_sync(v, NULL, &e), "close");
	return bad != 0;
}
