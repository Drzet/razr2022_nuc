/* SPDX-License-Identifier: GPL-2.0-only */
/* Link-wrap the actual production translation unit. Never call real reboot. */
#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <errno.h>
#include <setjmp.h>
#include <stdio.h>
#include <string.h>
#include <sys/reboot.h>
#include <sys/types.h>
#include <sys/utsname.h>
#include <time.h>
#include <unistd.h>

int diag_main(void);

#define STOCK "5.10.233-android12-9-00008-gf5ac1bdc50ed-ab13743812"
#define MAINLINE "7.3.0-rc6-oneli-usb2diag1-g8358090d0078"

enum terminal { RETURNED = 1, REBOOTED, HELD };
struct scenario {
    const char *name;
    const char *release;
    int pid;
    int uname_fails;
    int unterminated;
    unsigned interrupts;
    unsigned fail_sleep_call;
    unsigned returning_reboots;
    int reboot_return;
    unsigned delay;
    unsigned expected_sleeps;
    unsigned expected_reboots;
    enum terminal end;
};
static const struct scenario *active;
static jmp_buf finish;
static unsigned pid_calls, uname_calls, sleeps, reboots, pauses;
static struct timespec expected;

pid_t __wrap_getpid(void)
{
    ++pid_calls;
    return active->pid;
}

int __wrap_uname(struct utsname *value)
{
    ++uname_calls;
    memset(value, 0, sizeof(*value));
    if (active->unterminated) {
        memset(value->release, 'x', sizeof(value->release));
    } else {
        assert(strlen(active->release) < sizeof(value->release));
        memcpy(value->release, active->release, strlen(active->release) + 1);
    }
    if (active->uname_fails) {
        errno = EFAULT;
        return -1;
    }
    return 0;
}

int __wrap_nanosleep(const struct timespec *req, struct timespec *rem)
{
    ++sleeps;
    assert(req->tv_sec == expected.tv_sec && req->tv_nsec == expected.tv_nsec);
    if (sleeps == active->fail_sleep_call) {
        errno = EINVAL;
        return -1;
    }
    if (sleeps <= active->interrupts) {
        /* First interruption leaves a fractional duration; subsequent ones
         * may leave it unchanged. The caller must pass the remainder. */
        if (sleeps == 1) {
            expected.tv_sec /= 2;
            expected.tv_nsec = 125000000;
        }
        *rem = expected;
        errno = EINTR;
        return -1;
    }
    return 0;
}

int __wrap_reboot(int command)
{
    ++reboots;
    assert(command == RB_AUTOBOOT);
    assert(sleeps > 0);
    if (reboots > active->returning_reboots)
        longjmp(finish, REBOOTED); /* successful reboot never returns */
    expected = (struct timespec){ .tv_sec = 15, .tv_nsec = 0 };
    errno = EPERM;
    return active->reboot_return;
}

int __wrap_pause(void)
{
    ++pauses;
    longjmp(finish, HELD); /* test observes the hold without hanging */
}

static void run(const struct scenario *s)
{
    active = s;
    pid_calls = uname_calls = sleeps = reboots = pauses = 0;
    expected = (struct timespec){ .tv_sec = s->delay, .tv_nsec = 0 };
    int result;
    switch (setjmp(finish)) {
    case 0:
        assert(diag_main() == 2);
        result = RETURNED;
        break;
    case REBOOTED:
        result = REBOOTED;
        break;
    case HELD:
        result = HELD;
        break;
    default:
        assert(0 && "unexpected mock terminal result");
        return;
    }
    assert(result == (int)s->end);
    assert(pid_calls == 1);
    assert(uname_calls == (unsigned)(s->pid == 1));
    assert(sleeps == s->expected_sleeps);
    assert(reboots == s->expected_reboots);
    assert(pauses == (unsigned)(s->end == HELD));
    printf("PASS %s delay=%u sleeps=%u reboots=%u terminal=%d\n",
           s->name, s->delay, sleeps, reboots, result);
}

#define NORMAL(label, value, seconds) \
    { .name = label, .release = value, .pid = 1, .delay = seconds, \
      .expected_sleeps = 1, .expected_reboots = 1, .end = REBOOTED }

int main(void)
{
    static const struct scenario cases[] = {
        NORMAL("exact-mainline", MAINLINE, 40),
        NORMAL("exact-stock", STOCK, 10),
        NORMAL("other-release", "6.12.0", 70),
        NORMAL("mainline-prefix", "7.3.0-rc6-oneli-usb2diag1", 70),
        NORMAL("mainline-suffix", MAINLINE "-dirty", 70),
        NORMAL("mainline-case", "7.3.0-rc6-oneli-usb2diag1-g8358090D0078", 70),
        NORMAL("stock-prefix", "5.10.233-android12-9", 70),
        NORMAL("stock-suffix", STOCK "-dirty", 70),
        NORMAL("whitespace", MAINLINE " ", 70),
        NORMAL("empty-release", "", 70),
        { .name = "unterminated-release", .pid = 1, .unterminated = 1,
          .delay = 70, .expected_sleeps = 1, .expected_reboots = 1, .end = REBOOTED },
        { .name = "uname-failure-even-with-mainline-buffer", .release = MAINLINE,
          .pid = 1, .uname_fails = 1, .delay = 100, .expected_sleeps = 1,
          .expected_reboots = 1, .end = REBOOTED },
        { .name = "non-pid1", .release = MAINLINE, .pid = 2, .end = RETURNED },
        { .name = "interrupted-sleep", .release = MAINLINE, .pid = 1,
          .interrupts = 2, .delay = 40, .expected_sleeps = 3,
          .expected_reboots = 1, .end = REBOOTED },
        { .name = "interruption-limit", .release = MAINLINE, .pid = 1,
          .interrupts = 128, .delay = 40, .expected_sleeps = 128, .end = HELD },
        { .name = "sleep-failure-no-early-reboot", .release = MAINLINE, .pid = 1,
          .fail_sleep_call = 1, .delay = 40, .expected_sleeps = 1, .end = HELD },
        { .name = "reboot-failure-retry-success", .release = STOCK, .pid = 1,
          .returning_reboots = 1, .reboot_return = -1, .delay = 10,
          .expected_sleeps = 2, .expected_reboots = 2, .end = REBOOTED },
        { .name = "two-reboot-failures-hold", .release = MAINLINE, .pid = 1,
          .returning_reboots = 2, .reboot_return = -1, .delay = 40,
          .expected_sleeps = 2, .expected_reboots = 2, .end = HELD },
        { .name = "reboot-returns-zero-hold", .release = MAINLINE, .pid = 1,
          .returning_reboots = 2, .reboot_return = 0, .delay = 40,
          .expected_sleeps = 2, .expected_reboots = 2, .end = HELD },
        { .name = "retry-delay-failure-hold", .release = STOCK, .pid = 1,
          .returning_reboots = 1, .reboot_return = -1, .fail_sleep_call = 2,
          .delay = 10, .expected_sleeps = 2, .expected_reboots = 1, .end = HELD },
    };
    for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i)
        run(&cases[i]);
    printf("KERNEL_ID_PID1_TEST_PASS cases=%zu\n", sizeof(cases) / sizeof(cases[0]));
    return 0;
}
