#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <unistd.h>

_Static_assert(sizeof(uint64_t) == 8, "eventfd expects an eight-byte word");
static const uint64_t max_balance = UINT64_MAX - UINT64_C(1);

static void require(int condition, const char *message)
{
    if (!condition) {
        fprintf(stderr, "ERROR %s\n", message);
        exit(EXIT_FAILURE);
    }
}

static int new_counter(unsigned initial, int mode)
{
    int fd = eventfd(initial, EFD_NONBLOCK | EFD_CLOEXEC | mode);
    if (fd < 0) {
        perror("eventfd");
        exit(EXIT_FAILURE);
    }
    int fd_flags = fcntl(fd, F_GETFD);
    int status_flags = fcntl(fd, F_GETFL);
    require(fd_flags >= 0 && (fd_flags & FD_CLOEXEC) != 0, "close-on-exec");
    require(status_flags >= 0 && (status_flags & O_NONBLOCK) != 0, "nonblocking");
    return fd;
}

static void release(int fd)
{
    require(close(fd) == 0, "close owned counter");
}

static ssize_t read_word(int fd, void *word, size_t len)
{
    ssize_t r;
    do {
        r = read(fd, word, len);
    } while (r < 0 && errno == EINTR);
    return r;
}

static ssize_t write_word(int fd, const void *word, size_t len)
{
    ssize_t r;
    do {
        r = write(fd, word, len);
    } while (r < 0 && errno == EINTR);
    return r;
}

static void add(int fd, uint64_t value)
{
    require(write_word(fd, &value, sizeof value) == (ssize_t)sizeof value,
            "write whole counter word");
}

static uint64_t take(int fd)
{
    uint64_t value = 0;
    require(read_word(fd, &value, sizeof value) == (ssize_t)sizeof value,
            "read whole counter word");
    return value;
}

static void expect_read_error(int fd, size_t len, int error)
{
    uint64_t value = 0;
    ssize_t got = read_word(fd, &value, len);
    require(got == -1 && errno == error, "unexpected read result");
}

static void expect_write_error(int fd, uint64_t value, int error)
{
    ssize_t got = write_word(fd, &value, sizeof value);
    require(got == -1 && errno == error, "unexpected write result");
}

static short ready(int fd)
{
    struct pollfd probe = { .fd = fd, .events = POLLIN | POLLOUT, .revents = 0 };
    int r;
    do {
        r = poll(&probe, 1, 0);
    } while (r < 0 && errno == EINTR);
    require(r >= 0 && r <= 1, "poll status");
    require((probe.revents & (POLLERR | POLLHUP | POLLNVAL)) == 0, "unexpected poll error");
    require((r == 0) == (probe.revents == 0), "poll indication mismatch");
    return (short)(probe.revents & (POLLIN | POLLOUT));
}

static int aggregate(void)
{
    int fd = new_counter(0, 0);
    require(ready(fd) == POLLOUT, "fresh zero: only writable");
    add(fd, 0);
    require(ready(fd) == POLLOUT, "zero does not arm readability");
    add(fd, 2);
    add(fd, 3);
    require(ready(fd) == (POLLIN | POLLOUT), "nonzero and spare room");
    require(take(fd) == 5, "additions must accumulate");
    require(ready(fd) == POLLOUT, "ordinary read empties");
    expect_read_error(fd, sizeof(uint64_t), EAGAIN);
    release(fd);
    puts("PASS aggregate: zero does not arm; 2+3 -> 5 -> empty");
    return 0;
}

static int semaphore(void)
{
    int fd = new_counter(0, EFD_SEMAPHORE);
    add(fd, 3);
    for (int i = 0; i < 3; ++i) {
        require(ready(fd) == (POLLIN | POLLOUT), "semaphore still has a unit");
        require(take(fd) == 1, "semaphore reads exactly one");
    }
    require(ready(fd) == POLLOUT, "last semaphore unit consumed");
    expect_read_error(fd, sizeof(uint64_t), EAGAIN);
    release(fd);
    puts("PASS semaphore: 3 -> 1,1,1 -> empty");
    return 0;
}

static int capacity(void)
{
    int fd = new_counter(0, 0);
    add(fd, max_balance - UINT64_C(1));
    require(ready(fd) == (POLLIN | POLLOUT), "last unit available");
    add(fd, 1);
    require(ready(fd) == POLLIN, "full is readable but not writable by one");
    expect_write_error(fd, 1, EAGAIN);
    require(take(fd) == max_balance, "failed increment did not change balance");
    require(ready(fd) == POLLOUT, "full drain restores room");
    add(fd, 1);
    require(take(fd) == 1, "can post after full drain");
    release(fd);
    puts("PASS capacity: last unit fits; full -> drain -> reusable");
    return 0;
}

struct queue {
    unsigned entries[3];
    size_t queued;
};

static void enqueue(struct queue *q, unsigned value)
{
    require(q->queued < sizeof q->entries / sizeof q->entries[0], "fixture queue full");
    q->entries[q->queued++] = value;
}

static size_t drain_jobs(struct queue *q, unsigned *sum)
{
    size_t completed = q->queued;
    *sum = 0;
    for (size_t i = 0; i < completed; ++i)
        *sum += q->entries[i];
    q->queued = 0;
    return completed;
}

static int queue_demo(void)
{
    int fd = new_counter(0, 0);
    struct queue q = { { 0 }, 0 };
    enqueue(&q, 7);
    enqueue(&q, 11);
    add(fd, 1);
    require(ready(fd) == (POLLIN | POLLOUT) && take(fd) == 1, "one batch hint");
    unsigned total;
    require(drain_jobs(&q, &total) == 2 && total == 18, "two real jobs nonetheless");
    add(fd, 1);
    add(fd, 1);
    require(ready(fd) == (POLLIN | POLLOUT) && take(fd) == 2, "two redundant hints");
    require(drain_jobs(&q, &total) == 0 && total == 0, "no job created by a hint");
    require(ready(fd) == POLLOUT, "hint drained and queue empty");
    release(fd);
    puts("PASS queue: hint=1 jobs=2; hint=2 jobs=0");
    return 0;
}

static int empty(void)
{
    int fd = new_counter(0, 0);
    int other = fcntl(fd, F_DUPFD_CLOEXEC, 0);
    require(other >= 0, "duplicate own descriptor");
    release(other);
    require(ready(fd) == POLLOUT, "closing an alias does not end live counter");
    expect_read_error(fd, sizeof(uint64_t), EAGAIN);
    add(fd, 1);
    require(take(fd) == 1, "empty counter accepts later unit");
    release(fd);
    puts("REJECT empty read: EAGAIN, not EOF");
    return 241;
}

static int short_read(void)
{
    int fd = new_counter(8, 0);
    unsigned char small[4] = { 0 };
    ssize_t got = read_word(fd, small, sizeof small);
    require(got == -1 && errno == EINVAL, "short read must be rejected");
    require(take(fd) == 8, "short read kept existing count");
    release(fd);
    puts("REJECT short read: EINVAL; count retained");
    return 242;
}

static int short_write(void)
{
    int fd = new_counter(8, 0);
    unsigned char small[4] = { 1, 0, 0, 0 };
    ssize_t got = write_word(fd, small, sizeof small);
    require(got == -1 && errno == EINVAL, "short write must be rejected");
    require(take(fd) == 8, "short write kept existing count");
    release(fd);
    puts("REJECT short write: EINVAL; count retained");
    return 243;
}

static int reserved(void)
{
    int fd = new_counter(8, 0);
    expect_write_error(fd, UINT64_MAX, EINVAL);
    require(take(fd) == 8, "reserved integer kept existing count");
    release(fd);
    puts("REJECT reserved value: EINVAL; count retained");
    return 244;
}

static int write_budget(void)
{
    int fd = new_counter(0, 0);
    add(fd, max_balance - UINT64_C(1));
    require(ready(fd) == (POLLIN | POLLOUT), "one unit fits before attempted increment");
    expect_write_error(fd, 2, EAGAIN);
    require(take(fd) == max_balance - UINT64_C(1), "no partial counter addition");
    release(fd);
    puts("REJECT write of 2: POLLOUT only promised at least 1");
    return 245;
}

static int stale(void)
{
    int fd = new_counter(1, 0);
    int other = fcntl(fd, F_DUPFD_CLOEXEC, 0);
    require(other >= 0, "duplicate own descriptor");
    require(ready(fd) == (POLLIN | POLLOUT), "original descriptor was readable");
    require(take(other) == 1, "alias took the recorded unit");
    expect_read_error(fd, sizeof(uint64_t), EAGAIN);
    require(ready(fd) == POLLOUT, "fresh poll detects empty");
    release(other);
    release(fd);
    puts("REJECT stale readiness: alias drained; EAGAIN");
    return 246;
}

int main(int argc, char **argv)
{
    static const struct {
        const char *key;
        int (*run)(void);
    } modes[] = {
        { "--aggregate", aggregate }, { "--semaphore", semaphore },
        { "--capacity", capacity }, { "--queue", queue_demo },
        { "--empty", empty }, { "--short-read", short_read },
        { "--short-write", short_write }, { "--reserved", reserved },
        { "--write-budget", write_budget }, { "--stale", stale }
    };
    require(argc == 2, "supply one fixed mode");
    for (size_t i = 0; i < sizeof modes / sizeof modes[0]; ++i)
        if (strcmp(argv[1], modes[i].key) == 0)
            return modes[i].run();
    require(0, "unknown fixed mode");
    return EXIT_FAILURE;
}
