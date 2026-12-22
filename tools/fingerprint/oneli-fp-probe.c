// SPDX-License-Identifier: BSD-2-Clause
/*
 * oneli-fp-probe: first contact with the stock FPC trusted application.
 *
 * Two modes, both without any biometric operation:
 *   --build-info   load the TA, ask its build info, unload. Sensor stays off.
 *   --sensor-info  additionally power the sensor and run the TA's own sensor
 *                  init, OTP read and sleep. Only statuses are printed.
 *
 * It has no enrol, match, database, Keymaster, Gatekeeper or RPMB command, and
 * send() refuses every command that is not in the table below.
 *
 * Transport functions copied from fpc_build_info.c of
 * github.com/yzddmr6/xiaomipad-6pro-mainline @ 24d5ccd89d46 (BSD-2-Clause,
 * liuqin FPC1264 integration by yuzelingsha); mode handling is new.
 */
#include <errno.h>
#include <fcntl.h>
#include <linux/tee.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#define QSEE_IMPL_ID 5u
#ifndef APP_NAME
#define APP_NAME "fpctzapp64"
#endif
#define REQUEST_SIZE 64u
#define RESPONSE_SIZE 64u
#define PAYLOAD_SIZE 4096u
#define BUILD_INFO_MAX 0x400u

struct shared {
	int id;
	void *address;
	size_t size;
};

static int open_qsee_device(int privileged)
{
	struct tee_ioctl_version_data version;
	char path[32];
	int fd;

	for (int i = 0; i < 8; i++) {
		snprintf(path, sizeof(path), privileged ? "/dev/teepriv%d" :
			 "/dev/tee%d", i);
		fd = open(path, O_RDWR | O_CLOEXEC);
		if (fd < 0)
			continue;
		if (!ioctl(fd, TEE_IOC_VERSION, &version) &&
		    version.impl_id == QSEE_IMPL_ID)
			return fd;
		close(fd);
	}
	errno = ENODEV;
	return -1;
}

static int allocate_shared(int fd, size_t size, struct shared *memory)
{
	struct tee_ioctl_shm_alloc_data allocation = { .size = size };
	int shm_fd = ioctl(fd, TEE_IOC_SHM_ALLOC, &allocation);

	if (shm_fd < 0)
		return -1;
	memory->address = mmap(NULL, allocation.size, PROT_READ | PROT_WRITE,
			       MAP_SHARED, shm_fd, 0);
	close(shm_fd);
	if (memory->address == MAP_FAILED) {
		memory->address = NULL;
		return -1;
	}
	memory->id = allocation.id;
	memory->size = allocation.size;
	memset(memory->address, 0, memory->size);
	return 0;
}

static int open_named_session(int fd, const char *app_name, uint32_t *session_id)
{
	uint64_t storage[(sizeof(struct tee_ioctl_open_session_arg) +
			  sizeof(struct tee_ioctl_param) + 7) / 8] = {};
	struct tee_ioctl_open_session_arg *session = (void *)storage;
	struct tee_ioctl_param *param = session->params;
	struct tee_ioctl_buf_data data = {
		.buf_ptr = (uintptr_t)storage,
		.buf_len = sizeof(storage),
	};
	struct shared name = {};

	if (allocate_shared(fd, 64, &name))
		return -1;
	memcpy(name.address, app_name, strlen(app_name) + 1);
	session->num_params = 1;
	param[0].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INPUT;
	param[0].b = strlen(app_name) + 1;
	param[0].c = name.id;
	int result = ioctl(fd, TEE_IOC_OPEN_SESSION, &data);
	int saved_errno = errno;
	munmap(name.address, name.size);
	if (result) {
		errno = saved_errno;
		return -1;
	}
	if (session->ret) {
		errno = EPROTO;
		return -1;
	}
	*session_id = session->session;
	return 0;
}

static int invoke_payload(int fd, uint32_t session_id,
			  const struct shared *payload)
{
	uint64_t storage[(sizeof(struct tee_ioctl_invoke_arg) +
			  4 * sizeof(struct tee_ioctl_param) + 7) / 8] = {};
	struct tee_ioctl_invoke_arg *invoke = (void *)storage;
	struct tee_ioctl_param *param = invoke->params;
	struct tee_ioctl_buf_data data = {
		.buf_ptr = (uintptr_t)storage, .buf_len = sizeof(storage),
	};
	struct shared request = {}, response = {};
	int result = -1;

	if (allocate_shared(fd, REQUEST_SIZE, &request) ||
	    allocate_shared(fd, RESPONSE_SIZE, &response))
		goto fail;
	((uint32_t *)request.address)[0] = (uint32_t)payload->size;
	invoke->session = session_id;
	invoke->num_params = 4;
	param[0].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INPUT;
	param[0].b = REQUEST_SIZE;
	param[0].c = request.id;
	param[1].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_OUTPUT;
	param[1].b = RESPONSE_SIZE;
	param[1].c = response.id;
	param[2].attr = TEE_IOCTL_PARAM_ATTR_TYPE_VALUE_INPUT;
	param[2].a = 4;
	param[2].b = 4;
	param[3].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INOUT;
	param[3].b = payload->size;
	param[3].c = payload->id;
	if (ioctl(fd, TEE_IOC_INVOKE, &data))
		goto fail;
	if (invoke->ret) {
		fprintf(stderr, "tee_invoke_ret=%u origin=%u\n",
			invoke->ret, invoke->ret_origin);
		errno = EPROTO;
		goto fail;
	}
	result = (int32_t)((uint32_t *)response.address)[0];
	printf("tee_ret=%u origin=%u response_status=%d status_hex=%08x\n",
	       invoke->ret, invoke->ret_origin, result, (uint32_t)result);
	goto out;
fail:
	perror("invoke_payload");
out:
	if (response.address)
		munmap(response.address, response.size);
	if (request.address)
		munmap(request.address, request.size);
	return result;
}

struct command {
	const char *name;
	uint32_t target, code;
};

/* The complete set this program can send. */
static const struct command BUILD_INFO = { "build-info", 12, 1 };
static const struct command SENSOR_INIT = { "sensor-init", 10, 0 };
static const struct command SENSOR_OTP = { "sensor-otp", 10, 6 };
static const struct command SENSOR_SLEEP = { "sensor-sleep", 10, 5 };

static int allowed(const struct command *c)
{
	return (c->target == 12 && c->code == 1) ||
	       (c->target == 10 && (c->code == 0 || c->code == 5 || c->code == 6));
}

static int send_command(int fd, uint32_t session, const struct command *c)
{
	struct shared payload = {};
	uint32_t *words;
	int status;

	if (!allowed(c))
		return -1;
	if (allocate_shared(fd, PAYLOAD_SIZE, &payload)) {
		perror("allocate_payload");
		return -1;
	}
	words = payload.address;
	words[0] = c->target;
	words[1] = c->code;
	if (c == &BUILD_INFO)
		words[5] = BUILD_INFO_MAX;
	printf("step=%s\n", c->name);
	status = invoke_payload(fd, session, &payload);
	if (c == &BUILD_INFO && !status && words[5] <= BUILD_INFO_MAX) {
		const char *text = (const char *)payload.address + 24;
		size_t length = strnlen(text, words[5]);

		printf("build_info=");
		for (size_t i = 0; i < length; i++)
			putchar(text[i] >= 0x20 && text[i] < 0x7f ? text[i] : '.');
		putchar('\n');
	}
	/* OTP bytes can identify this very part: never printed. */
	explicit_bzero(payload.address, payload.size);
	munmap(payload.address, payload.size);
	return status;
}

int main(int argc, char **argv)
{
	int sensor = argc == 2 && !strcmp(argv[1], "--sensor-info");
	int power = -1, loader = -1, client = -1, result = 1;
	uint32_t loader_session, session;

	if (!sensor && (argc != 2 || strcmp(argv[1], "--build-info"))) {
		fprintf(stderr, "usage: %s --build-info | --sensor-info\n", argv[0]);
		return 2;
	}
	setvbuf(stdout, NULL, _IONBF, 0);
	if (sensor) {
		power = open("/dev/fpc1020", O_RDWR | O_CLOEXEC);
		if (power < 0) {
			perror("/dev/fpc1020");
			return 1;
		}
	}
	loader = open_qsee_device(1);
	if (loader < 0 || open_named_session(loader, APP_NAME, &loader_session)) {
		perror("load " APP_NAME);
		goto out;
	}
	printf("ta_loaded=%s\n", APP_NAME);
	client = open_qsee_device(0);
	if (client < 0 || open_named_session(client, APP_NAME, &session)) {
		perror("open session");
		goto out;
	}
	if (send_command(client, session, &BUILD_INFO))
		goto out;
	if (sensor) {
		int failed = send_command(client, session, &SENSOR_INIT);

		if (!failed)
			failed = send_command(client, session, &SENSOR_OTP);
		if (send_command(client, session, &SENSOR_SLEEP) || failed)
			goto out;
	}
	result = 0;
out:
	if (client >= 0)
		close(client);
	if (loader >= 0)
		close(loader);
	if (power >= 0)
		close(power);
	printf("result=%s\n", result ? "FAIL" : "OK");
	return result;
}
