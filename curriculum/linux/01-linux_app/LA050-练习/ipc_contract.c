#define _GNU_SOURCE
#include <errno.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

enum { REQUEST = 0x51, REPLY = 0x52, SESSION = 7, HEADER = 3, CAP = 4, RECEIPT = 6 };
enum reason { ACCEPT, NONE, SHORT_HEADER, SHORT_BODY, LIMIT, SESSION_BAD, EXTRA, UNSEALED, BODY_BAD };
enum { WOULD_BLOCK = -1 };

struct verdict {
    enum reason why;
    unsigned char copied;
};

struct test {
    const char *mode;
    const char *receipt;
    int status;
    unsigned char bytes[HEADER + CAP + 1];
    size_t len;
    uint64_t hint;
    enum reason expect;
    unsigned char copied;
    bool keep_open;
    bool omit_reply;
};

static const struct test samples[] = {
    { "--roundtrip", "PASS roundtrip: hint=1 body=3 committed=1 reply EOF reaped=0", 0,
      { REQUEST, SESSION, 3, 'A', 'B', 'C' }, 6, 1, ACCEPT, 3, false, false },
    { "--boundary", "PASS boundary: hint=3 body=4 committed=1 reply EOF reaped=0", 0,
      { REQUEST, SESSION, 4, 'A', 'B', 'C', 'D' }, 7, 3, ACCEPT, 4, false, false },
    { "--empty-frame", "PASS empty frame: header present; body=0 committed=1", 0,
      { REQUEST, SESSION, 0 }, 3, 1, ACCEPT, 0, false, false },
    { "--hint-only", "REJECT hint only: no frame at EOF", 241,
      { 0 }, 0, 3, NONE, 0, false, false },
    { "--header-cut", "REJECT truncated header: EOF before 3 bytes", 242,
      { REQUEST, SESSION }, 2, 1, SHORT_HEADER, 0, false, false },
    { "--body-cut", "REJECT truncated body: 2 of 3 bytes before EOF", 243,
      { REQUEST, SESSION, 3, 'A', 'B' }, 5, 1, SHORT_BODY, 2, false, false },
    { "--over-cap", "REJECT length 5: budget 4; no body copied", 244,
      { REQUEST, SESSION, 5 }, 3, 1, LIMIT, 0, false, false },
    { "--wrong-session", "REJECT wrong session: no body copied", 245,
      { REQUEST, SESSION + 1, 0 }, 3, 1, SESSION_BAD, 0, false, false },
    { "--trailing", "REJECT trailing byte: complete frame but invalid batch", 246,
      { REQUEST, SESSION, 3, 'A', 'B', 'C', 'X' }, 7, 1, EXTRA, 3, false, false },
    { "--held-open", "REJECT unsealed request: EAGAIN, not EOF", 247,
      { REQUEST, SESSION, 3, 'A', 'B', 'C' }, 6, 1, UNSEALED, 3, true, false },
    { "--bad-body", "REJECT bad sample: full body and EOF, no commit", 248,
      { REQUEST, SESSION, 3, 'A', 'B', 'X' }, 6, 1, BODY_BAD, 3, false, false },
    { "--missing-reply", "UNCONFIRMED reply EOF: no receipt; reaped=0", 249,
      { REQUEST, SESSION, 3, 'A', 'B', 'C' }, 6, 1, ACCEPT, 3, false, true }
};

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

static void close_owned(int fd)
{
    sys_ok(close(fd) == 0, "close owned fd");
}

static void await_input(int fd)
{
    struct pollfd probe = { .fd = fd, .events = POLLIN, .revents = 0 };
    int r = poll(&probe, 1, 5000);
    sys_ok(r >= 0, "bounded poll");
    require(r == 1 && (probe.revents & (POLLIN | POLLHUP)) != 0 &&
            (probe.revents & (POLLERR | POLLNVAL)) == 0,
            "missing or failed session progress");
}

static void put_all(int fd, const unsigned char *data, size_t wanted)
{
    while (wanted != 0) {
        ssize_t n = send(fd, data, wanted, MSG_NOSIGNAL);
        if (n < 0 && errno == EINTR)
            continue;
        require(n > 0 && (size_t)n <= wanted, "tiny owned send must advance");
        data += (size_t)n;
        wanted -= (size_t)n;
    }
}

static void feed(int fd, const struct test *t)
{
    size_t have = 0;
    while (have < t->len) {
        size_t chunk = have == 0 ? 1 : 2;
        if (chunk > t->len - have)
            chunk = t->len - have;
        put_all(fd, t->bytes + have, chunk);
        have += chunk;
    }
}

static ssize_t pull(int fd, unsigned char *data, size_t len)
{
    require(len != 0, "never make a zero-length recv");
    ssize_t n;
    do {
        n = recv(fd, data, len, 0);
    } while (n < 0 && errno == EINTR);
    if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK))
        return WOULD_BLOCK;
    sys_ok(n >= 0, "recv owned stream");
    return n;
}

static size_t exact_or_eof(int fd, unsigned char *data, size_t wanted, bool can_wait)
{
    size_t have = 0;
    while (have < wanted) {
        size_t chunk = wanted - have;
        if (chunk > 2)
            chunk = 2;
        ssize_t n = pull(fd, data + have, chunk);
        if (n == WOULD_BLOCK) {
            require(can_wait, "test data promised by notification was not available");
            await_input(fd);
            continue;
        }
        if (n == 0)
            break;
        require((size_t)n <= chunk, "unexpected recv count");
        have += (size_t)n;
    }
    return have;
}

static struct verdict inspect(int fd)
{
    unsigned char head[HEADER], body[CAP], tail;
    size_t n = exact_or_eof(fd, head, sizeof head, false);
    if (n == 0)
        return (struct verdict){ NONE, 0 };
    if (n != sizeof head)
        return (struct verdict){ SHORT_HEADER, 0 };
    if (head[0] != REQUEST || head[1] != SESSION)
        return (struct verdict){ SESSION_BAD, 0 };
    if (head[2] > sizeof body)
        return (struct verdict){ LIMIT, 0 };
    n = exact_or_eof(fd, body, head[2], false);
    if (n != head[2])
        return (struct verdict){ SHORT_BODY, (unsigned char)n };
    ssize_t end = pull(fd, &tail, 1);
    if (end == WOULD_BLOCK)
        return (struct verdict){ UNSEALED, (unsigned char)n };
    if (end > 0)
        return (struct verdict){ EXTRA, (unsigned char)n };
    static const unsigned char expected[CAP] = { 'A', 'B', 'C', 'D' };
    if (n != 0 && memcmp(body, expected, n) != 0)
        return (struct verdict){ BODY_BAD, (unsigned char)n };
    return (struct verdict){ ACCEPT, (unsigned char)n };
}

static void post_hint(int fd, uint64_t units)
{
    ssize_t n;
    do {
        n = write(fd, &units, sizeof units);
    } while (n < 0 && errno == EINTR);
    require(n == (ssize_t)sizeof units, "post notification");
}

static uint64_t take_hint(int fd)
{
    uint64_t units = 0;
    await_input(fd);
    ssize_t n;
    do {
        n = read(fd, &units, sizeof units);
    } while (n < 0 && errno == EINTR);
    require(n == (ssize_t)sizeof units && (units == 1 || units == 3),
            "consume fixed notification");
    return units;
}

static void worker(int fd, int hint, bool omit_reply)
{
    uint64_t units = take_hint(hint);
    close_owned(hint);
    struct verdict v = inspect(fd);
    if (omit_reply) {
        require(v.why == ACCEPT, "omission fixture must inspect a valid session");
    } else {
        const unsigned char answer[RECEIPT] = {
            REPLY, SESSION, (unsigned char)v.why, v.copied,
            (unsigned char)(v.why == ACCEPT), (unsigned char)units
        };
        put_all(fd, answer, sizeof answer);
    }
    sys_ok(shutdown(fd, SHUT_WR) == 0, "seal reply direction");
    close_owned(fd);
    _exit(0);
}

static void collect(pid_t p)
{
    int status;
    pid_t seen;
    do {
        seen = waitpid(p, &status, 0);
    } while (seen < 0 && errno == EINTR);
    sys_ok(seen == p, "reap exact owned child");
    require(WIFEXITED(status) && WEXITSTATUS(status) == 0, "owned child clean exit");
}

static int exercise(const struct test *t)
{
    int s[2];
    sys_ok(socketpair(AF_UNIX, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0, s) == 0,
           "create owned anonymous stream");
    int hint = eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC);
    sys_ok(hint >= 0, "create owned notification");
    pid_t p = fork();
    sys_ok(p >= 0, "create sole worker");
    if (p == 0) {
        close_owned(s[0]);
        worker(s[1], hint, t->omit_reply);
    }
    close_owned(s[1]);
    feed(s[0], t);
    if (!t->keep_open)
        sys_ok(shutdown(s[0], SHUT_WR) == 0, "seal request direction");
    post_hint(hint, t->hint);
    close_owned(hint);

    unsigned char got[RECEIPT], tail;
    size_t n = exact_or_eof(s[0], got, sizeof got, true);
    if (t->omit_reply) {
        require(n == 0, "reply missing must be real EOF with no receipt");
    } else {
        const unsigned char expected[RECEIPT] = {
            REPLY, SESSION, (unsigned char)t->expect, t->copied,
            (unsigned char)(t->expect == ACCEPT), (unsigned char)t->hint
        };
        require(n == sizeof got && memcmp(got, expected, sizeof got) == 0,
                "receipt type, epoch, reason, copy count, commit, or hint did not match");
        require(exact_or_eof(s[0], &tail, 1, true) == 0, "reply must end with real EOF");
    }
    close_owned(s[0]);
    collect(p);
    puts(t->receipt);
    return t->status;
}

int main(int argc, char **argv)
{
    require(argc == 2, "supply a single predefined mode");
    for (size_t i = 0; i < sizeof samples / sizeof samples[0]; ++i)
        if (strcmp(samples[i].mode, argv[1]) == 0)
            return exercise(&samples[i]);
    require(false, "unknown predefined mode");
    return EXIT_FAILURE;
}
