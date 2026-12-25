// SPDX-License-Identifier: BSD-2-Clause
/*
 * Route "qseecom". Taken from fpc_build_info.c of
 * github.com/yzddmr6/xiaomipad-6pro-mainline @ 24d5ccd89d46 (BSD-2-Clause,
 * liuqin FPC1264 integration by yuzelingsha), put behind transport.h.
 * The kernel loads the TA itself, from firmware_class.path.
 */
#include "transport.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/tee.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

struct qsee {
	int loader, client;
	uint32_t session;
	struct tp_buf req, rsp;
};

static int shm(int fd, size_t size, struct tp_buf *b)
{
	struct tee_ioctl_shm_alloc_data a = { .size = size };
	int s = ioctl(fd, TEE_IOC_SHM_ALLOC, &a);

	if (s < 0)
		return -1;
	b->addr = mmap(NULL, a.size, PROT_READ | PROT_WRITE, MAP_SHARED, s, 0);
	close(s);
	if (b->addr == MAP_FAILED) {
		b->addr = NULL;
		return -1;
	}
	b->id = a.id;
	b->size = a.size;
	memset(b->addr, 0, b->size);
	return 0;
}

static void unshm(struct tp_buf *b)
{
	if (b->addr)
		munmap(b->addr, b->size);
	memset(b, 0, sizeof(*b));
}

static int session(int fd, const char *ta, uint32_t *id)
{
	uint64_t raw[(sizeof(struct tee_ioctl_open_session_arg) + sizeof(struct tee_ioctl_param) + 7) / 8] = { 0 };
	struct tee_ioctl_open_session_arg *a = (void *)raw;
	struct tee_ioctl_buf_data d = { .buf_ptr = (uintptr_t)raw, .buf_len = sizeof(raw) };
	struct tp_buf name = { 0 };
	int r, e;

	if (strlen(ta) >= 64 || shm(fd, 64, &name))
		return -1;
	memcpy(name.addr, ta, strlen(ta) + 1);
	a->num_params = 1;
	a->params[0].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INPUT;
	a->params[0].b = strlen(ta) + 1;
	a->params[0].c = name.id;
	r = ioctl(fd, TEE_IOC_OPEN_SESSION, &d);
	e = errno;
	unshm(&name);
	if (r || a->ret) {
		tp_say("session: %s, TA result 0x%x", r ? strerror(e) : "opened", a->ret);
		return -1;
	}
	*id = a->session;
	return 0;
}

static void qsee_close(struct tp *t)
{
	struct qsee *q = t->priv;

	if (!q)
		return;
	unshm(&q->req);
	unshm(&q->rsp);
	if (q->client >= 0)
		close(q->client);
	if (q->loader >= 0)	/* the TA unloads with this one */
		close(q->loader);
	free(q);
	t->priv = NULL;
}

static int qsee_open(struct tp *t, const char *dir, const char *ta)
{
	struct qsee *q = calloc(1, sizeof(*q));
	uint32_t unused;
	char path[32];

	(void)dir;
	if (!q)
		return -1;
	t->priv = q;
	q->loader = q->client = -1;
	if (tp_find_node("/dev/teepriv", 5, path, sizeof(path)) ||
	    (q->loader = open(path, O_RDWR | O_CLOEXEC)) < 0 || session(q->loader, ta, &unused)) {
		tp_say("qseecom: the TA was not loaded");
		return -1;
	}
	if (tp_find_node("/dev/tee", 5, path, sizeof(path)) ||
	    (q->client = open(path, O_RDWR | O_CLOEXEC)) < 0 || session(q->client, ta, &q->session) ||
	    shm(q->client, 64, &q->req) || shm(q->client, 64, &q->rsp))
		return -1;
	return 0;
}

static int qsee_alloc(struct tp *t, size_t size, struct tp_buf *b)
{
	return shm(((struct qsee *)t->priv)->client, size, b);
}

static void qsee_release(struct tp *t, struct tp_buf *b)
{
	(void)t;
	unshm(b);
}

static int qsee_send(struct tp *t, const struct tp_buf *b, int32_t *status)
{
	struct qsee *q = t->priv;
	uint64_t raw[(sizeof(struct tee_ioctl_invoke_arg) + 4 * sizeof(struct tee_ioctl_param) + 7) / 8] = { 0 };
	struct tee_ioctl_invoke_arg *a = (void *)raw;
	struct tee_ioctl_buf_data d = { .buf_ptr = (uintptr_t)raw, .buf_len = sizeof(raw) };
	struct tee_ioctl_param *p = a->params;

	memset(q->req.addr, 0, 64);
	memset(q->rsp.addr, 0, 64);
	((uint32_t *)q->req.addr)[0] = b->size;
	a->session = q->session;
	a->num_params = 4;
	p[0].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INPUT;
	p[0].b = 64;
	p[0].c = q->req.id;
	p[1].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_OUTPUT;
	p[1].b = 64;
	p[1].c = q->rsp.id;
	p[2].attr = TEE_IOCTL_PARAM_ATTR_TYPE_VALUE_INPUT;	/* where the address goes: offset, size */
	p[2].a = 4;
	p[2].b = 4;
	p[3].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INOUT;
	p[3].b = b->size;
	p[3].c = b->id;
	if (ioctl(q->client, TEE_IOC_INVOKE, &d) || a->ret) {
		tp_say("command not delivered: %s, result 0x%x origin %u", strerror(errno), a->ret, a->ret_origin);
		return -EIO;
	}
	*status = *(int32_t *)q->rsp.addr;
	return 0;
}

const struct tp_ops tp_qseecom = { "qseecom", qsee_open, qsee_close, qsee_alloc, qsee_release, qsee_send };
