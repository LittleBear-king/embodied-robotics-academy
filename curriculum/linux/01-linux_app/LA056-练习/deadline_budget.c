#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

typedef uint64_t tick;
enum result { PENDING, FINISHED, PHASE_EXPIRED, BUSINESS_EXPIRED };
enum wait_result { EXPIRED, WAKE };

struct lease { tick business, phase; };

static void require(bool ok, const char *what)
{
    if (!ok) {
        fprintf(stderr, "ERROR %s\n", what);
        exit(EXIT_FAILURE);
    }
}

static void sys_ok(bool ok, const char *what)
{
    if (!ok) {
        perror(what);
        exit(EXIT_FAILURE);
    }
}

static tick end_at(tick start, tick amount)
{
    return amount > UINT64_MAX - start ? UINT64_MAX : start + amount;
}

static struct lease begin_phase(tick final, tick start, tick allowance)
{
    return (struct lease){ final, end_at(start, allowance) };
}

static tick effective(struct lease l)
{
    return l.phase < l.business ? l.phase : l.business;
}

static int poll_slice(tick now, tick end)
{
    if (now >= end)
        return 0;
    tick remain = end - now;
    return remain > INT_MAX ? INT_MAX : (int)remain;
}

static enum result observe(struct lease l, tick now, bool result_verified)
{
    if (now >= l.business)
        return BUSINESS_EXPIRED;
    if (now >= l.phase)
        return PHASE_EXPIRED;
    return result_verified ? FINISHED : PENDING;
}

static tick clock_ms(void)
{
    const uint64_t scale = UINT64_C(1000);
    struct timespec t;
    sys_ok(clock_gettime(CLOCK_MONOTONIC, &t) == 0, "clock_gettime monotonic");
    require(t.tv_sec >= 0 && t.tv_nsec >= 0 && t.tv_nsec < 1000000000L, "valid monotonic time");
    tick sec = (tick)t.tv_sec;
    require(sec <= UINT64_MAX / scale, "millisecond timestamp fits");
    return end_at(sec * scale, (tick)t.tv_nsec / UINT64_C(1000000));
}

static enum wait_result wait_until(int fd, tick end, unsigned *empty_waits)
{
    for (;;) {
        int slice = poll_slice(clock_ms(), end);
        if (slice == 0)
            return EXPIRED;
        struct pollfd p = { .fd = fd, .events = POLLIN, .revents = 0 };
        int r = poll(&p, 1, slice);
        if (r < 0 && errno == EINTR)
            continue;
        sys_ok(r >= 0, "poll own anonymous pipe");
        if (r == 0 && empty_waits != NULL)
            ++*empty_waits;
        if (r > 0)
            require(r == 1 && (p.revents & (POLLIN | POLLHUP)) != 0 &&
                    (p.revents & (POLLERR | POLLNVAL)) == 0, "recognized read-side pipe event");
        if (clock_ms() >= end)
            return EXPIRED; /* Exclusive deadline wins even when a handle is ready. */
        if (r > 0)
            return WAKE;
        /* A relative wait is not the deadline. Recheck the same absolute end. */
    }
}

static void own_pipe(int fds[2])
{
    sys_ok(pipe2(fds, O_CLOEXEC | O_NONBLOCK) == 0, "create own pipe");
}

static void close_own(int fd)
{
    sys_ok(close(fd) == 0, "close own pipe descriptor");
}

static ssize_t read_byte(int fd, unsigned char *b)
{
    ssize_t r;
    do {
        r = read(fd, b, 1);
    } while (r < 0 && errno == EINTR);
    return r;
}

static void write_byte(int fd, unsigned char b)
{
    ssize_t r;
    do {
        r = write(fd, &b, 1);
    } while (r < 0 && errno == EINTR);
    require(r == 1, "write fixed marker to own pipe");
}

static int phase_ledger(void)
{
    tick deadline = end_at(100, 30);
    struct lease connect = begin_phase(deadline, 100, 10);
    struct lease send = begin_phase(deadline, 108, 15);
    struct lease reply = begin_phase(deadline, 119, 20);
    require(effective(connect) == 110 && observe(connect, 108, true) == FINISHED,
            "connect completed within its cap");
    require(effective(send) == 123 && observe(send, 112, false) == PENDING &&
            observe(send, 119, true) == FINISHED, "send at the same business deadline");
    require(reply.phase == 139 && effective(reply) == 130, "business cap cuts reply wait");
    require(poll_slice(122, effective(reply)) == 8 && poll_slice(126, effective(reply)) == 4,
            "reply progress does not reset time");
    require(observe(reply, 130, false) == BUSINESS_EXPIRED, "stop at original business deadline");
    puts("PASS phase ledger: connect=110 send=123 reply=130; business expiry at 130");
    return 0;
}

static int within(void)
{
    struct lease reply = begin_phase(130, 119, 20);
    require(observe(reply, 124, false) == PENDING, "readiness is only an opportunity");
    require(observe(reply, 129, false) == PENDING, "partial evidence is not completion");
    require(observe(reply, 129, true) == FINISHED && poll_slice(129, effective(reply)) == 1,
            "receipt verified inside exclusive interval");
    puts("PASS within budget: ready is not complete; validated at 129 < 130");
    return 0;
}

static int real_idle(void)
{
    int ends[2];
    own_pipe(ends);
    tick end = end_at(clock_ms(), 20);
    unsigned empty_waits = 0;
    require(wait_until(ends[0], end, &empty_waits) == EXPIRED &&
            empty_waits > 0 && clock_ms() >= end,
            "real wait ends at/after deadline, no precision assumption");
    unsigned char b = 0;
    ssize_t r = read_byte(ends[0], &b);
    require(r == -1 && (errno == EAGAIN || errno == EWOULDBLOCK),
            "timeout does not imply EOF while writer is alive");
    write_byte(ends[1], 'R');
    require(wait_until(ends[0], end_at(clock_ms(), 2000), NULL) == WAKE,
            "later data on same live pipe, with separate observation budget");
    require(read_byte(ends[0], &b) == 1 && b == 'R', "consume actual later data");
    close_own(ends[1]);
    require(read_byte(ends[0], &b) == 0, "only subsequent writer close gives EOF");
    close_own(ends[0]);
    puts("PASS real wait: timeout on live pipe; later byte is still readable");
    return 0;
}

static int relative_reset(void)
{
    const tick deadline = end_at(100, 10);
    require(poll_slice(108, deadline) == 2 && poll_slice(116, deadline) == 0,
            "two observations, same original deadline");
    const tick bad_after_progress = end_at(108, 10);
    const tick bad_after_retry = end_at(116, 10);
    require(bad_after_progress == 118 && bad_after_retry == 126 && bad_after_retry > deadline,
            "naive replacements grant new time after each restart");
    puts("REJECT fresh relative waits: original deadline 110, naive replacement 126");
    return 241;
}

static int interrupted(void)
{
    const tick end = end_at(100, 10);
    const tick after_fake_interrupts[] = { 103, 107, 110 };
    const int expected[] = { 7, 3, 0 };
    for (size_t i = 0; i < sizeof expected / sizeof expected[0]; ++i)
        require(poll_slice(after_fake_interrupts[i], end) == expected[i], "model rechecks same deadline");
    puts("REJECT interrupted restart: remaining 7,3,0; original deadline fixed");
    return 242;
}

static int late_ready(void)
{
    struct lease l = begin_phase(130, 119, 20);
    require(observe(l, 129, true) == FINISHED && observe(l, 130, true) == BUSINESS_EXPIRED &&
            observe(l, 131, true) == BUSINESS_EXPIRED, "completion needs strict before-deadline proof");
    puts("REJECT late ready: deadline wins at 130 even with complete input");
    return 243;
}

static int phase_cap(void)
{
    struct lease first = begin_phase(120, 101, 7);
    require(effective(first) == 108 && observe(first, 108, false) == PHASE_EXPIRED &&
            poll_slice(108, first.business) == 12, "this attempt expired, overall time remains");
    struct lease second = begin_phase(first.business, 108, 8);
    require(effective(second) == 116 && second.business == first.business &&
            observe(second, 115, true) == FINISHED, "retry inherits the old overall deadline");
    puts("REJECT phase expiry is not business expiry: 108 < 120");
    return 244;
}

static int overflow(void)
{
    require(end_at(UINT64_MAX - 2, 10) == UINT64_MAX &&
            poll_slice(UINT64_MAX - 2, UINT64_MAX) == 2, "saturating large expiry, no wrap");
    require(poll_slice(0, UINT64_MAX) == INT_MAX &&
            poll_slice(UINT64_MAX, UINT64_MAX) == 0, "finite signed poll slice, no infinite flag");
    puts("REJECT overflow/infinite: saturated deadline and INT_MAX poll slice");
    return 245;
}

static int expired_ready(void)
{
    int ends[2];
    own_pipe(ends);
    write_byte(ends[1], 'K');
    const tick expired = clock_ms();
    require(wait_until(ends[0], expired, NULL) == EXPIRED, "expired policy does not consume ready data");
    struct pollfd p = { .fd = ends[0], .events = POLLIN, .revents = 0 };
    require(poll(&p, 1, 0) == 1 && (p.revents & POLLIN) != 0,
            "separate immediate query sees unconsumed byte");
    unsigned char b = 0;
    require(read_byte(ends[0], &b) == 1 && b == 'K', "confirm retained ready data");
    close_own(ends[1]);
    close_own(ends[0]);
    puts("REJECT expired-ready conflation: business expired, pipe byte retained");
    return 246;
}

int main(int argc, char **argv)
{
    static const struct { const char *mode; int (*run)(void); } cases[] = {
        { "--phase-ledger", phase_ledger }, { "--within", within }, { "--real-idle", real_idle },
        { "--relative-reset", relative_reset }, { "--interrupt", interrupted }, { "--late-ready", late_ready },
        { "--phase-cap", phase_cap }, { "--overflow", overflow }, { "--expired-ready", expired_ready }
    };
    require(argc == 2, "choose one fixed mode only");
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i)
        if (strcmp(argv[1], cases[i].mode) == 0)
            return cases[i].run();
    require(false, "unknown fixed mode");
    return EXIT_FAILURE;
}
