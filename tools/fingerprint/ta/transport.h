/* SPDX-License-Identifier: BSD-2-Clause */
/*
 * One command channel to FPC's trusted application (TA), two ways to get it:
 *   qcomtee   mainline driver (CONFIG_QCOMTEE, already in the desktop kernel)
 *   qseecom   imported driver, patches 0001, 0002 and 0005
 * Both load the signed TA from TA_DIR (NAME.mdt, NAME.bNN) and send the stock
 * service's request: 64 bytes {size, address of the shared buffer}, 64 back,
 * the command itself in the shared buffer.
 */
#ifndef ONELI_TA_TRANSPORT_H
#define ONELI_TA_TRANSPORT_H
#include <stddef.h>
#include <stdint.h>

struct tp;
struct tp_buf {
	void *addr;
	size_t size;
	void *obj;
	int id;
};

struct tp_ops {
	const char *name;
	int (*open)(struct tp *t, const char *dir, const char *ta);
	void (*close)(struct tp *t);
	int (*alloc)(struct tp *t, size_t size, struct tp_buf *b);
	void (*release)(struct tp *t, struct tp_buf *b);
	int (*send)(struct tp *t, const struct tp_buf *b, int32_t *status);
};

struct tp {
	const struct tp_ops *ops;
	void *priv;
	int unsupported;	/* open failed because TrustZone answered "unsupported request" */
};

extern const struct tp_ops tp_qcomtee, tp_qseecom;
/* Where messages go. No line carries fingerprint data. */
extern void (*tp_log)(const char *line);
void tp_say(const char *fmt, ...) __attribute__((format(printf, 1, 2)));

/* route: "qcomtee", "qseecom", or NULL for the first one that has a device node. 0 or -1. */
int tp_open(struct tp *t, const char *route, const char *dir, const char *ta);
void tp_close(struct tp *t);
/* First TEE node with this driver number, or -1. */
int tp_find_node(const char *prefix, unsigned int impl_id, char *path, size_t len);
#endif
