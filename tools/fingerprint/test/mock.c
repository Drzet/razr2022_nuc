// SPDX-License-Identifier: GPL-3.0-or-later
/*
 * Stand-ins for the phone, linked in with -Wl,--wrap=open,--wrap=ioctl,--wrap=read,--wrap=close:
 * both TEE drivers' user interfaces, /dev/fpc1020, and a TA that follows
 * OpenDuo's description of FPC's commands. A finger is on the sensor while
 * mock.finger is set. Every command is recorded in mock.seen.
 */
#include "mock.h"

#include <fcntl.h>
#include <linux/ioctl.h>
#include <linux/tee.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/mman.h>
#include <unistd.h>

#include <qcomtee_object.h>
#include <qcomtee_object_types.h>

struct mock mock;
static int node[1024], shm_fd[256], shms, irq = -1;
enum { N_PRIV = 1, N_TEE5, N_TEE4, N_SENSOR };

static void see(const char *s) { strncat(mock.seen, s, sizeof(mock.seen) - strlen(mock.seen) - 1); }

/* ---- the TA ---- */
static uint8_t db[4096] = "EMPTY";
static uint32_t db_len = 89, xfer, left, enrol_left;

static void arm(void)
{
	mock.armed = 1;
	if (mock.finger) mock_edge();
}

void mock_edge(void)
{
	uint64_t one = 1;

	mock.level = 1;
	if (irq >= 0) (void)!write(irq, &one, sizeof(one));
}

/* A finger lands or leaves; the line rises if the sensor was waiting for that. */
void mock_finger(int on)
{
	mock.finger = on;
	if (mock.armed == (on ? 1 : 2)) mock_edge();
}

static int32_t fpc(uint32_t *w)
{
	uint8_t *b = (uint8_t *)w;
	char s[32];

	snprintf(s, sizeof(s), "%u/%u;", w[0], w[1]);
	if (w[0] != 4) see(s);
	if (mock.fail_target == w[0] && mock.fail_code == w[1]) return -5;
	switch (w[0] << 8 | w[1]) {
	case 12 << 8 | 1: strcpy((char *)b + 24, "{\"mock\":\"1\"}"); return 0;
	case 10 << 8 | 0: return mock.sensor_on ? 0 : -14;
	case 10 << 8 | 5: mock.level = 0; return 0;
	case 10 << 8 | 6: memset(b + 8, 0xa5, 40); return 0;
	case 10 << 8 | 2: mock.level = 0; mock.armed = 2; if (!mock.finger) mock_edge(); return 0;
	case 10 << 8 | 1: return !mock.finger;
	case 10 << 8 | 3: mock.level = 0; arm(); return 0;
	case 10 << 8 | 11: { int l = mock.level; mock.level = 0; return l; }
	case 10 << 8 | 4: mock.level = 0; if (!mock.finger) return 1; mock.finger = !mock.lift; return mock.capture;
	case 11 << 8 | 0: case 11 << 8 | 10: case 11 << 8 | 19: return 0;
	case 11 << 8 | 7: if (!mock.sticky) mock.fingers = 0; db_len = 89; return 0;
	case 11 << 8 | 8: w[2] = mock.fingers; for (int i = 0; i < mock.fingers; i++) w[3 + i] = 101 + i; return 0;
	case 11 << 8 | 9: if ((int)w[2] - 101 >= mock.fingers) return -1; mock.fingers--; return 0;
	case 11 << 8 | 4: w[2] = mock.match && ++mock.looks >= mock.match ? 101 : 0; return w[2] ? 0 : mock.nomatch;
	case 11 << 8 | 5: w[2] = mock.updated; return 0;
	case 11 << 8 | 1: enrol_left = 3; return 0;
	case 11 << 8 | 2: w[2] = --enrol_left; return enrol_left ? 6 : 0;
	case 11 << 8 | 3: if (!mock.authorised) return -1; mock.authorised = 0; mock.fingers++; return 0;
	case 3 << 8 | 5: return w[2] == 32 && b[12] == 0x5a ? 0 : (int32_t)0xe9134045;
	case 3 << 8 | 3: mock.authorised = w[2] == 69 && !b[12] && b[13] == 1 && b[17] == 2 && b[49] == 0x77; return mock.authorised ? 0 : (int32_t)0xe8a3405a;
	case 3 << 8 | 2: w[2] = 1; w[3] = 2; return 0;
	case 4 << 8 | 6: mock.stores++; w[2] = db_len; return 0;
	case 4 << 8 | 14: xfer = w[3]; left = w[4]; return 0;
	case 4 << 8 | 15: return 0;
	case 4 << 8 | 16: memcpy(b + 12, db + db_len - left, w[2]); return left -= w[2];
	case 4 << 8 | 17:
		if (mock.refuse_db) return -1;
		memcpy(db, b + 12, w[2] < sizeof(db) ? w[2] : sizeof(db));
		return left -= w[2];
	}
	return (int32_t)0xe8a28366;
}

/* ---- keymaster64: just enough of its answers ---- */
static void km(uint32_t *q, uint32_t *a)
{
	uint8_t *o = (uint8_t *)(a + 2), *i = (uint8_t *)(q + 1);
	char s[32];

	snprintf(s, sizeof(s), "km%x;", q[0]);
	see(s);
	a[0] = mock.km_refuse == (int)q[0] ? (uint32_t)-30 : 0;
	if (a[0])
		return;
	switch (q[0]) {
	case 0x200: a[1] = 4; a[2] = 1; a[3] = 4; a[4] = mock.km_version ? mock.km_version : 599; break;
	case 0x205: a[1] = 12; a[2] = 32; memset((uint8_t *)a + 12, 0x5a, 32); break;
	case 0x21001: a[1] = 4 + 58; memcpy(o, "\xa1\x06\x58\x3a", 4); memset(o + 4, 0x11, 58); break;
	case 0x21002:	/* {4: challenge, 11: 0, 12: 7, 13: 0, 14: 1, 15: 9, 16: mac} */
		if (i[0] != 0xa4) see("BAD-VERIFY;");
		a[1] = 2 + 8 + 10 + 3 + 32;
		memcpy(o, "\xa7\x04\x1b\0\0\0\2\0\0\0\1\x0b\0\x0c\7\x0d\0\x0e\1\x0f\x09\x10\x58\x20", 24);
		memset(o + 24, 0x77, 32); a[1] = 56; break;
	}
}

/* ---- device nodes ---- */
int __real_open(const char *p, int f, ...);
int __real_ioctl(int fd, unsigned long r, ...);
int __real_close(int fd);

int __wrap_open(const char *p, int f, ...)
{
	int kind = !strncmp(p, "/dev/teepriv", 12) ? N_PRIV : !strncmp(p, "/dev/tee", 8) ? N_TEE5 : !strcmp(p, "/dev/fpc1020") ? N_SENSOR : 0;
	mode_t mode = 0;
	va_list ap;
	int fd;

	va_start(ap, f);
	if (f & O_CREAT) mode = va_arg(ap, int);
	va_end(ap);
	if (!kind) return __real_open(p, f, mode);
	if (kind == N_SENSOR) {
		if (mock.no_sensor) return -1;
		fd = irq = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);
		mock.sensor_on = 1;
		see("power;");
	} else {
		int n = p[strlen(p) - 1] - '0';
		if (n > 1) return -1;
		if (kind == N_TEE5 && n == 0) kind = N_TEE4;
		if ((kind == N_TEE4 && mock.no_qcomtee) || (kind != N_TEE4 && mock.no_qseecom)) return -1;
		fd = memfd_create("tee", 0);
	}
	node[fd] = kind;
	return fd;
}

/* As patch 0006: read() gives the interrupt count as 32 bits. */
ssize_t __real_read(int fd, void *b, size_t n);
ssize_t __wrap_read(int fd, void *b, size_t n)
{
	uint64_t v;

	if (fd < 0 || fd >= 1024 || node[fd] != N_SENSOR) return __real_read(fd, b, n);
	if (n < 4 || __real_read(fd, &v, sizeof(v)) < 0) return -1;
	*(uint32_t *)b = v;
	return 4;
}

int __wrap_open64(const char *p, int f, ...) __attribute__((alias("__wrap_open")));	/* what libfprint calls */

int __wrap_close(int fd)
{
	if (fd >= 0 && fd < 1024) node[fd] = 0;
	return __real_close(fd);
}

int __wrap_ioctl(int fd, unsigned long r, ...)
{
	va_list ap;
	void *a;

	va_start(ap, r);
	a = va_arg(ap, void *);
	va_end(ap);
	if (node[fd] == N_SENSOR) {
		if (r == _IOR(0xB9, 1, uint32_t)) see("reset;");
		*(uint32_t *)a = mock.level;
		return 0;
	}
	if (r == TEE_IOC_VERSION) { ((struct tee_ioctl_version_data *)a)->impl_id = node[fd] == N_TEE4 ? 4 : 5; return 0; }
	if (r == TEE_IOC_SHM_ALLOC) {
		struct tee_ioctl_shm_alloc_data *s = a;
		int m = memfd_create("shm", 0);

		s->size = (s->size + 4095) & ~4095ull;
		if (ftruncate(m, s->size)) return -1;
		s->id = shms;
		shm_fd[shms++ % 256] = dup(m);
		return m;
	}
	if (r == TEE_IOC_OPEN_SESSION) { if (node[fd] == N_PRIV) see("load-qseecom;"); return mock.no_ta ? -1 : 0; }
	if (r == TEE_IOC_INVOKE) {
		struct tee_ioctl_buf_data *d = a;
		struct tee_ioctl_invoke_arg *i = (void *)(uintptr_t)d->buf_ptr;
		struct tee_ioctl_param *p = i->params;
		if (i->num_params == 2) {
			uint32_t *q = mmap(NULL, 4096, PROT_READ, MAP_SHARED, shm_fd[p[0].c % 256], 0), *a = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED, shm_fd[p[1].c % 256], 0);
			km(q, a); munmap(q, 4096); munmap(a, 4096); return 0;
		}
		uint32_t *w = mmap(NULL, p[3].b, PROT_READ | PROT_WRITE, MAP_SHARED, shm_fd[p[3].c % 256], 0);
		uint32_t *q = mmap(NULL, 64, PROT_READ, MAP_SHARED, shm_fd[p[0].c % 256], 0);
		int32_t *o = mmap(NULL, 64, PROT_READ | PROT_WRITE, MAP_SHARED, shm_fd[p[1].c % 256], 0);

		if (q[0] != p[3].b || p[2].a != 4 || p[2].b != 4) { see("BAD-REQUEST;"); return -1; }
		*o = fpc(w);
		munmap(w, p[3].b); munmap(q, 64); munmap(o, 64);
		return 0;
	}
	return -1;
}

/* ---- libqcomtee, as far as the transport uses it ---- */
struct mem { struct qcomtee_object o; void *p; size_t n; };
static struct qcomtee_object root, env, loader, app;

struct qcomtee_object *qcomtee_object_root_init(const char *d, int (*c)(int, unsigned long, ...), void (*r)(void *), void *a)
{ (void)d; (void)c; (void)r; (void)a; return mock.no_qcomtee ? NULL : &root; }
int qcomtee_object_process_one(struct qcomtee_object *r) { (void)r; pause(); return 1; }
int qcomtee_object_credentials_init(struct qcomtee_object *r, struct qcomtee_object **o) { (void)r; *o = &env; return 0; }
void qcomtee_object_refs_dec(struct qcomtee_object *o) { if (o == &app) see("unload;"); }
int qcomtee_memory_object_alloc(size_t n, struct qcomtee_object *r, struct qcomtee_object **o)
{ struct mem *m = calloc(1, sizeof(*m)); (void)r; m->n = (n + 4095) & ~4095ul; m->p = calloc(1, m->n); *o = &m->o; return 0; }
void *qcomtee_memory_object_addr(struct qcomtee_object *o) { return ((struct mem *)o)->p; }
size_t qcomtee_memory_object_size(struct qcomtee_object *o) { return ((struct mem *)o)->n; }
void qcomtee_memory_object_release(struct qcomtee_object *o) { free(((struct mem *)o)->p); free(o); }
int qcomtee_object_invoke(struct qcomtee_object *o, qcomtee_op_t op, struct qcomtee_param *p, int n, qcomtee_result_t *res)
{
	*res = 0;
	if (o == &root && op == 2 && n == 2) { if ((*res = mock.env_result)) return 0; p[1].object = &env; return 0; }
	if (o == &env && op == 0 && *(uint32_t *)p[0].ubuf.addr == 122) { if ((*res = mock.open_result)) return 0; p[1].object = &loader; return 0; }
	if (o == &loader && op == 2) { *res = 1; return mock.lookup_ret; }
	if (o == &loader && op == 1) {
		char s[64];
		snprintf(s, sizeof(s), "load-qcomtee:%zu;", p[0].ubuf.size); see(s);
		*res = mock.no_ta ? 12 : mock.load_result; p[3].object = &app; return mock.load_ret;
	}
	if (o == &app && op == 0 && n == 10) {
		struct mem *m = (struct mem *)p[6].object;
		if (*(uint32_t *)p[0].ubuf.addr != m->n || *(uint32_t *)p[2].ubuf.addr != 4) { see("BAD-REQUEST;"); return -1; }
		*(int32_t *)p[5].ubuf.addr = fpc(m->p);
		return 0;
	}
	see("BAD-INVOKE;");
	return -1;
}
