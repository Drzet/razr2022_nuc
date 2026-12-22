// SPDX-License-Identifier: BSD-2-Clause
/* LD_PRELOAD mock of the TEE devices: records every command the probe sends. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <linux/tee.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>

static int shm_fd[64], shm_count;

int open(const char *path, int flags, ...)
{
	if (!strncmp(path, "/dev/tee", 8) || !strcmp(path, "/dev/fpc1020")) {
		fprintf(stderr, "mock open %s\n", path);
		return memfd_create("mock", 0);
	}
	return syscall(SYS_openat, AT_FDCWD, path, flags, 0);
}

int ioctl(int fd, unsigned long request, ...)
{
	va_list ap;
	void *arg;

	(void)fd;
	va_start(ap, request);
	arg = va_arg(ap, void *);
	va_end(ap);
	if (request == TEE_IOC_VERSION) {
		((struct tee_ioctl_version_data *)arg)->impl_id = 5;
		return 0;
	}
	if (request == TEE_IOC_SHM_ALLOC) {
		struct tee_ioctl_shm_alloc_data *a = arg;
		int m = memfd_create("shm", 0);

		if (ftruncate(m, a->size))
			return -1;
		a->id = shm_count;
		shm_fd[shm_count++] = dup(m);
		return m;
	}
	if (request == TEE_IOC_OPEN_SESSION)
		return 0;
	if (request == TEE_IOC_INVOKE) {
		struct tee_ioctl_buf_data *d = arg;
		struct tee_ioctl_invoke_arg *i = (void *)(uintptr_t)d->buf_ptr;
		uint32_t *w = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED,
				   shm_fd[i->params[3].c], 0);
		uint32_t *r = mmap(NULL, 64, PROT_READ | PROT_WRITE, MAP_SHARED,
				   shm_fd[i->params[1].c], 0);

		fprintf(stderr, "mock invoke %u/%u\n", w[0], w[1]);
		if (w[0] == 12)
			strcpy((char *)w + 24, "mock");
		if (getenv("MOCK_FAIL_INIT") && w[0] == 10 && w[1] == 0)
			r[0] = (uint32_t)-5;
		return 0;
	}
	return -1;
}
