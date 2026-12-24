/* SPDX-License-Identifier: BSD-2-Clause */
/*
 * Commands to Motorola's resident "keymaster64" application over the imported QSEECOM
 * driver. It was started by the bootloader, nothing is loaded here. From liuqin's
 * qsee_gatekeeper.c (yzddmr6/xiaomipad-6pro-mainline @ 24d5ccd89d46), same chip.
 */
#ifndef ONELI_KM_H
#define ONELI_KM_H
#include <stddef.h>
#include <stdint.h>
#define KM_IO 0xa000u
/* Attach and agree on the version, once per process. 0 = ready. */
int km_open(void);
/* Command word plus DATA. The answer, status word first, stays valid until the next call
 * or km_clear(). Returns its room, or 0 when no answer came. */
size_t km_command(uint32_t cmd, const void *data, size_t len, const uint8_t **answer);
void km_clear(void);
#endif
