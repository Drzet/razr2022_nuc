// SPDX-License-Identifier: BSD-2-Clause
#include "km.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/tee.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#include "../ta/transport.h"

static int fd = -1;
static uint32_t session;
static struct { void *p; size_t n; int id; } req, rsp;

static int shm(size_t n, void **p, size_t *size, int *id)
{
	struct tee_ioctl_shm_alloc_data d = { .size = n };
	int m = ioctl(fd, TEE_IOC_SHM_ALLOC, &d);

	if (m < 0)
		return -1;
	*p = mmap(NULL, d.size, PROT_READ | PROT_WRITE, MAP_SHARED, m, 0);
	close(m);
	if (*p == MAP_FAILED) {
		*p = NULL;
		return -1;
	}
	*size = d.size;
	*id = d.id;
	memset(*p, 0, d.size);
	return 0;
}

void km_clear(void)
{
	if (req.p)
		explicit_bzero(req.p, req.n);
	if (rsp.p)
		explicit_bzero(rsp.p, rsp.n);
}

size_t km_command(uint32_t cmd, const void *data, size_t len, const uint8_t **answer)
{
	uint64_t raw[(sizeof(struct tee_ioctl_invoke_arg) + 2 * sizeof(struct tee_ioctl_param) + 7) / 8] = { 0 };
	struct tee_ioctl_invoke_arg *a = (void *)raw;
	struct tee_ioctl_buf_data d = { .buf_ptr = (uintptr_t)raw, .buf_len = sizeof(raw) };
	size_t room;

	if (fd < 0 || len > 1024)
		return 0;
	km_clear();
	memcpy(req.p, &cmd, 4);
	if (len)
		memcpy((uint8_t *)req.p + 4, data, len);
	room = KM_IO - ((4 + len + 3) & ~(size_t)3);
	a->session = session;
	a->num_params = 2;
	a->params[0].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INPUT;
	a->params[0].b = 4 + len;
	a->params[0].c = req.id;
	a->params[1].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_OUTPUT;
	a->params[1].b = room;
	a->params[1].c = rsp.id;
	if (ioctl(fd, TEE_IOC_INVOKE, &d) || a->ret) {
		tp_say("keymaster 0x%x: no answer (%s, result 0x%x)", cmd, strerror(errno), a->ret);
		km_clear();
		return 0;
	}
	explicit_bzero(req.p, req.n);
	*answer = rsp.p;
	tp_say("keymaster 0x%x: status %d", cmd, *(int32_t *)rsp.p);
	return room;
}

int km_open(void)
{
	static const uint32_t agree[] = { 4, 5, 4, 5, 0 };
	uint64_t raw[(sizeof(struct tee_ioctl_open_session_arg) + sizeof(struct tee_ioctl_param) + 7) / 8] = { 0 };
	struct tee_ioctl_open_session_arg *a = (void *)raw;
	struct tee_ioctl_buf_data d = { .buf_ptr = (uintptr_t)raw, .buf_len = sizeof(raw) };
	const uint8_t *ans;
	uint32_t v[5];
	char path[32];
	void *name;
	size_t n;
	int id, r;

	if (fd >= 0)
		return 0;
	if (tp_find_node("/dev/tee", 5, path, sizeof(path)) || (fd = open(path, O_RDWR | O_CLOEXEC)) < 0) {
		tp_say("keymaster: no QSEECOM device");
		return -1;
	}
	if (shm(64, &name, &n, &id))
		goto fail;
	memcpy(name, "keymaster64", 12);
	a->num_params = 1;
	a->params[0].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INPUT;
	a->params[0].b = 12;
	a->params[0].c = id;
	r = ioctl(fd, TEE_IOC_OPEN_SESSION, &d);
	munmap(name, n);
	if (r || a->ret) {
		tp_say("keymaster64 is not reachable (%s, result 0x%x)", r ? strerror(errno) : "answered", a->ret);
		goto fail;
	}
	session = a->session;
	if (shm(KM_IO, &req.p, &req.n, &req.id) || shm(KM_IO, &rsp.p, &rsp.n, &rsp.id) ||
	    !km_command(0x200, NULL, 0, &ans))
		goto fail;
	memcpy(v, ans, sizeof(v));
	tp_say("keymaster version: interface %u.%u, application %u.%u", v[1], v[2], v[3], v[4]);
	/* liuqin covers exactly this. Anything else is looked at first, not tried. */
	if (v[0] || v[1] != 4 || v[2] != 1 || v[3] != 4 || v[4] < 540) {
		tp_say("keymaster version not covered: nothing more is sent");
		goto fail;
	}
	if (!km_command(0x207, agree, sizeof(agree), &ans) || *(const int32_t *)ans)
		goto fail;
	return 0;
fail:
	close(fd);
	fd = -1;
	return -1;
}
