// SPDX-License-Identifier: BSD-2-Clause
#include "transport.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/tee.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

void (*tp_log)(const char *line);

void tp_say(const char *fmt, ...)
{
	char line[256];
	va_list ap;

	va_start(ap, fmt);
	vsnprintf(line, sizeof(line), fmt, ap);
	va_end(ap);
	if (tp_log)
		tp_log(line);
	else
		printf("%s\n", line);
}

int tp_find_node(const char *prefix, unsigned int impl_id, char *path, size_t len)
{
	struct tee_ioctl_version_data v;

	for (int i = 0; i < 8; i++) {
		int fd, hit;

		snprintf(path, len, "%s%d", prefix, i);
		fd = open(path, O_RDWR | O_CLOEXEC);
		if (fd < 0)
			continue;
		hit = !ioctl(fd, TEE_IOC_VERSION, &v) && v.impl_id == impl_id;
		close(fd);
		if (hit)
			return 0;
	}
	errno = ENODEV;
	return -1;
}

int tp_open(struct tp *t, const char *route, const char *dir, const char *ta)
{
	static const struct tp_ops *const all[] = { &tp_qcomtee, &tp_qseecom };
	char path[32];

	memset(t, 0, sizeof(*t));
	for (size_t i = 0; i < 2; i++) {
		if (route ? strcmp(route, all[i]->name) != 0 :
			    tp_find_node("/dev/tee", i ? 5 : 4, path, sizeof(path)) != 0)
			continue;
		t->ops = all[i];
		if (!t->ops->open(t, dir, ta))
			return 0;
		tp_close(t);
		return -1;	/* one failure is an answer: the other route is the caller's choice */
	}
	tp_say("no TEE route%s%s", route ? ": " : "", route ? route : "");
	return -1;
}

void tp_close(struct tp *t)
{
	if (t->ops)
		t->ops->close(t);
	t->ops = NULL;
}
