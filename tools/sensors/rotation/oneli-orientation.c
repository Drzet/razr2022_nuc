// SPDX-License-Identifier: GPL-2.0-only
/* Tells the desktop which way up the phone is: net.hadess.SensorProxy, the interface of
 * iio-sensor-proxy, accelerometer only. Why not iio-sensor-proxy itself: Qt looks for the
 * name once, when KWin starts, and the sensor DSP is ready only about 20 s after a start.
 * iio-sensor-proxy ends when it finds no sensor, and rotation would stay dead until the next
 * login. This one is there at once and says "undefined" until the DSP is ready.
 * ssccli runs only while somebody has claimed the sensor. KWin does so while the screen is on.
 * Lock(true), from the button in the taskbar: the picture stays as it is and the sensor is
 * not read. Kept over restarts in LOCKFILE, which holds the direction. Without a known
 * direction it is refused, a file with anything else in it counts as not locked. Only root
 * and the user in ONELI_LOCK_UID may lock. Everybody may ask, as KWin and the login window do.
 *   oneli-orientation READYFILE LOCKFILE PROGRAM [ARGUMENTS]    prints "X=.. Y=.. Z=.." */
#include <gio/gio.h>
#include <glib-unix.h>
#include <glib/gstdio.h>
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#define NAME "net.hadess.SensorProxy"
#define HOLD (400 * 1000)	/* us a new direction must last */
#define SILENT 15		/* s without a reading: start the program again */

static const char xml[] =
"<node><interface name='" NAME "'>"
"<method name='ClaimAccelerometer'/><method name='ReleaseAccelerometer'/>"
"<method name='ClaimLight'/><method name='ReleaseLight'/>"
"<method name='ClaimProximity'/><method name='ReleaseProximity'/>"
"<property name='HasAccelerometer' type='b' access='read'/>"
"<property name='AccelerometerOrientation' type='s' access='read'/>"
"<property name='AccelerometerTilt' type='s' access='read'/>"
"<property name='HasAmbientLight' type='b' access='read'/>"
"<property name='LightLevelUnit' type='s' access='read'/>"
"<property name='LightLevel' type='d' access='read'/>"
"<property name='HasProximity' type='b' access='read'/>"
"<property name='ProximityNear' type='b' access='read'/>"
"</interface>"
"<interface name='org.oneli.Rotation'>"
"<method name='Lock'><arg type='b' direction='in'/></method>"
"<property name='Locked' type='b' access='read'/>"
"</interface></node>";

static GMainLoop *loop;
static GDBusConnection *bus;
static GHashTable *clients;		/* unique name -> watch */
static const char *ready, *lockfile;
static gboolean locked;
static char **program;
static GSubprocess *child;
static gint64 heard, since;
static const char *now = "undefined", *next = "undefined";
static int ret;
static gint64 owner = -1;		/* the desktop user, may lock */

/* Measured on 25 December 2026: upright x 0.3 y 9.2 z 3.4, flat z 9.8. Right-handed, so x
 * points to the right of the screen. NULL: between two directions, or flat. */
static const char *direction(double x, double y, double z)
{
	double side = atan2(x, hypot(y, z)) * 180 / M_PI, up = atan2(y, hypot(x, z)) * 180 / M_PI;

	if (fabs(side) > 35 && fabs(up) > 35)
		return NULL;
	if (fabs(side) > 35)
		return side < 0 ? "left-up" : "right-up";
	if (fabs(up) > 35)
		return up > 0 ? "normal" : "bottom-up";
	return NULL;
}

/* One of the four, or NULL */
static const char *valid(const char *s)
{
	static const char *all[] = { "normal", "bottom-up", "left-up", "right-up" };

	for (int i = 0; i < 4; i++)
		if (!strcmp(s, all[i]))
			return all[i];
	return NULL;
}

static void changed(const char *iface, const char *prop, GVariant *value)
{
	GVariantBuilder b;

	g_variant_builder_init(&b, G_VARIANT_TYPE("a{sv}"));
	g_variant_builder_add(&b, "{sv}", prop, value);
	g_dbus_connection_emit_signal(bus, NULL, "/net/hadess/SensorProxy", "org.freedesktop.DBus.Properties", "PropertiesChanged",
				      g_variant_new("(sa{sv}@as)", iface, &b, g_variant_new_strv(NULL, 0)), NULL);
}

static void reading(double x, double y, double z)
{
	const char *d = direction(x, y, z);

	heard = g_get_monotonic_time();
	if (!d || !strcmp(d, now)) {
		next = now;
		return;
	}
	if (strcmp(d, next)) {
		next = d;
		since = heard;
	}
	if (heard - since < HOLD && strcmp(now, "undefined"))
		return;
	now = d;
	g_print("%s\n", now);
	changed(NAME, "AccelerometerOrientation", g_variant_new_string(now));
}

static void line(GObject *o, GAsyncResult *r, gpointer p)
{
	g_autofree char *s = g_data_input_stream_read_line_finish(G_DATA_INPUT_STREAM(o), r, NULL, NULL);
	double x, y, z;
	char *at;

	if (!s)
		return;				/* the program has ended */
	at = strstr(s, "X=");
	if (p == child && at && sscanf(at, "X=%lf Y=%lf Z=%lf", &x, &y, &z) == 3)
		reading(x, y, z);
	g_data_input_stream_read_line_async(G_DATA_INPUT_STREAM(o), 0, NULL, line, p);
}

static void ended(GObject *o, GAsyncResult *r, gpointer p)
{
	g_subprocess_wait_finish(G_SUBPROCESS(o), r, NULL);
	if (child == G_SUBPROCESS(o))
		child = NULL;
	g_object_unref(o);
}

static gboolean kill_it(gpointer p)
{
	g_subprocess_force_exit(p);		/* does nothing when it has ended */
	return G_SOURCE_REMOVE;
}

static void stop(void)
{
	GSubprocess *c = child;

	child = NULL;
	if (!c)
		return;
	g_subprocess_send_signal(c, SIGINT);
	g_timeout_add_seconds_full(0, 3, kill_it, g_object_ref(c), g_object_unref);
}

/* Once a second, and at every claim */
static gboolean look(gpointer p)
{
	gboolean want = !locked && g_hash_table_size(clients) && g_file_test(ready, G_FILE_TEST_EXISTS);
	g_autoptr(GError) e = NULL;
	GDataInputStream *in;

	if (child && (!want || g_get_monotonic_time() - heard > SILENT * G_USEC_PER_SEC))
		stop();
	else if (!child && want) {
		child = g_subprocess_newv((const char * const *)program, G_SUBPROCESS_FLAGS_STDOUT_PIPE | G_SUBPROCESS_FLAGS_STDERR_SILENCE, &e);
		heard = g_get_monotonic_time();
		if (!child) {
			g_printerr("%s\n", e->message);
			return G_SOURCE_CONTINUE;
		}
		in = g_data_input_stream_new(g_subprocess_get_stdout_pipe(child));
		g_data_input_stream_read_line_async(in, 0, NULL, line, child);
		g_object_unref(in);
		g_subprocess_wait_async(child, NULL, ended, NULL);
	}
	return G_SOURCE_CONTINUE;
}

static void release(const char *who)
{
	guint w = GPOINTER_TO_UINT(g_hash_table_lookup(clients, who));

	if (!w)
		return;
	g_hash_table_remove(clients, who);
	g_bus_unwatch_name(w);
	look(NULL);
}

static void gone(GDBusConnection *c, const char *who, gpointer p)
{
	g_autofree char *w = g_strdup(who);

	release(w);
}

static gboolean may_lock(GDBusConnection *c, const char *who)
{
	g_autoptr(GVariant) r = g_dbus_connection_call_sync(c, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
		"GetConnectionUnixUser", g_variant_new("(s)", who), G_VARIANT_TYPE("(u)"), 0, 2000, NULL, NULL);
	guint32 uid;

	if (!r)
		return FALSE;
	g_variant_get(r, "(u)", &uid);
	return uid == 0 || uid == owner;
}

/* NULL, or why not. The state changes only when it is saved. */
static char *lock(gboolean on)
{
	g_autoptr(GError) e = NULL;

	if (on == locked)
		return NULL;
	if (on && !valid(now))
		return g_strdup("no direction known yet, hold the phone upright");
	if (on ? !g_file_set_contents(lockfile, now, -1, &e) : (g_unlink(lockfile) && errno != ENOENT))
		return g_strdup_printf("not saved: %s", e ? e->message : g_strerror(errno));
	locked = on;
	next = now;
	g_print(on ? "locked %s\n" : "free %s\n", now);
	changed("org.oneli.Rotation", "Locked", g_variant_new_boolean(locked));
	look(NULL);
	return NULL;
}

static void call(GDBusConnection *c, const char *who, const char *path, const char *iface, const char *method,
		 GVariant *args, GDBusMethodInvocation *inv, gpointer p)
{
	gboolean on;

	if (!strcmp(method, "Lock")) {
		g_autofree char *why = NULL;

		if (!may_lock(c, who)) {
			g_dbus_method_invocation_return_error(inv, G_DBUS_ERROR, G_DBUS_ERROR_ACCESS_DENIED, "only the desktop user may lock the rotation");
			return;
		}
		g_variant_get(args, "(b)", &on);
		why = lock(on);
		if (why) {
			g_dbus_method_invocation_return_error(inv, G_IO_ERROR, G_IO_ERROR_FAILED, "%s", why);
			return;
		}
	} else if (!strcmp(method, "ClaimAccelerometer") && !g_hash_table_contains(clients, who)) {
		g_hash_table_insert(clients, g_strdup(who), GUINT_TO_POINTER(
			g_bus_watch_name_on_connection(c, who, 0, NULL, gone, NULL, NULL)));
		look(NULL);
	} else if (!strcmp(method, "ReleaseAccelerometer"))
		release(who);
	g_dbus_method_invocation_return_value(inv, NULL);
}

static GVariant *get(GDBusConnection *c, const char *who, const char *path, const char *iface, const char *prop, GError **e, gpointer p)
{
	if (!strcmp(prop, "Locked"))
		return g_variant_new_boolean(locked);
	if (!strcmp(prop, "HasAccelerometer"))
		return g_variant_new_boolean(TRUE);
	if (!strcmp(prop, "AccelerometerOrientation"))
		return g_variant_new_string(now);
	if (!strcmp(prop, "AccelerometerTilt"))
		return g_variant_new_string("undefined");
	if (!strcmp(prop, "LightLevelUnit"))
		return g_variant_new_string("lux");
	if (!strcmp(prop, "LightLevel"))
		return g_variant_new_double(0);
	return g_variant_new_boolean(FALSE);
}

static const GDBusInterfaceVTable table = { call, get, NULL };

static void connected(GDBusConnection *c, const char *name, gpointer info)
{
	bus = c;
	for (int i = 0; i < 2; i++)
		g_dbus_connection_register_object(c, "/net/hadess/SensorProxy", ((GDBusNodeInfo *)info)->interfaces[i], &table, NULL, NULL, NULL);
}

static void lost(GDBusConnection *c, const char *name, gpointer p)
{
	g_printerr("cannot have the name " NAME "\n");
	ret = 1;
	g_main_loop_quit(loop);
}

static gboolean quit(gpointer p)
{
	g_main_loop_quit(loop);
	return G_SOURCE_REMOVE;
}

int main(int argc, char **argv)
{
	double x, y, z;
	g_autofree char *was = NULL;
	const char *uid = g_getenv("ONELI_LOCK_UID");

	if (argc == 5 && !strcmp(argv[1], "--direction") && sscanf(argv[2], "%lf", &x) && sscanf(argv[3], "%lf", &y) && sscanf(argv[4], "%lf", &z)) {
		puts(direction(x, y, z) ?: "no change");
		return 0;
	}
	if (argc < 4)
		return 2;
	ready = argv[1];
	lockfile = argv[2];
	program = argv + 3;
	if (uid && *uid && (!g_ascii_string_to_signed(uid, 10, 1, G_MAXUINT32 - 1, &owner, NULL)))
		g_printerr("ONELI_LOCK_UID is not a user, only root may lock\n");
	if (g_file_get_contents(lockfile, &was, NULL, NULL)) {
		const char *d = valid(was);

		locked = d != NULL;
		if (d)
			now = next = d;
		else {
			g_printerr("damaged lock file, not locked\n");
			g_unlink(lockfile);
		}
	}
	clients = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, NULL);
	loop = g_main_loop_new(NULL, FALSE);
	g_bus_own_name(G_BUS_TYPE_SYSTEM, NAME, 0, connected, NULL, lost, g_dbus_node_info_new_for_xml(xml, NULL), NULL);
	g_timeout_add_seconds(1, look, NULL);
	g_unix_signal_add(SIGTERM, quit, NULL);
	g_main_loop_run(loop);
	if (child)
		g_subprocess_send_signal(child, SIGINT);
	return ret;
}
