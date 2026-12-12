/* SPDX-License-Identifier: GPL-2.0-only */
/* Round 23: timing-only PID 1. No storage, shell, USB or module operations. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdbool.h>
#include <string.h>
#include <sys/reboot.h>
#include <sys/utsname.h>
#include <time.h>
#include <unistd.h>

#define STOCK_RELEASE "5.10.233-android12-9-00008-gf5ac1bdc50ed-ab13743812"
#define MAINLINE_RELEASE "7.3.0-rc6-oneli-usb2diag1-g8358090d0078"

enum {
    STOCK_SECONDS = 10,
    MAINLINE_SECONDS = 40,
    OTHER_SECONDS = 70,
    UNAME_FAILURE_SECONDS = 100,
    RETRY_SECONDS = 15,
    MAX_INTERRUPTS = 128
};

static unsigned identification_delay(void)
{
    struct utsname identity;

    if (uname(&identity) != 0)
        return UNAME_FAILURE_SECONDS;
    if (!memchr(identity.release, '\0', sizeof(identity.release)))
        return OTHER_SECONDS;
    if (strcmp(identity.release, MAINLINE_RELEASE) == 0)
        return MAINLINE_SECONDS;
    if (strcmp(identity.release, STOCK_RELEASE) == 0)
        return STOCK_SECONDS;
    return OTHER_SECONDS;
}

static bool wait_seconds(unsigned seconds)
{
    struct timespec remaining = { .tv_sec = seconds, .tv_nsec = 0 };
    unsigned interruptions = 0;

    for (;;) {
        struct timespec next;
        if (nanosleep(&remaining, &next) == 0)
            return true;
        if (errno != EINTR || ++interruptions >= MAX_INTERRUPTS)
            return false;
        remaining = next;
    }
}

static _Noreturn void resident_hold(void)
{
    for (;;)
        (void)pause();
}

int main(void)
{
    /* Do not even query uname or sleep when invoked outside PID 1. */
    if (getpid() != 1)
        return 2;

    /* A failed delay must never produce an early, misleading timing code. */
    if (!wait_seconds(identification_delay()))
        resident_hold();
    (void)reboot(RB_AUTOBOOT);

    /* Normal reboot should not return. At most one delayed retry, then hold.
     * Even a zero return is not proof that the system restarted. */
    if (wait_seconds(RETRY_SECONDS))
        (void)reboot(RB_AUTOBOOT);
    resident_hold();
}
