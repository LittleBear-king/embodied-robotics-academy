#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

struct held {
    pid_t pid;
    int gate;
    int expected;
};

static const unsigned char frame[] = {3, 'A', 'B', 'C'};

static void failure(const char *name)
{
    perror(name);
    exit(70);
}

static void need(bool condition, const char *reason)
{
    if (!condition) {
        fprintf(stderr, "HARNESS: %s\n", reason);
        exit(71);
    }
}

static void make_pipe(int p[2])
{
    if (pipe(p) < 0)
        failure("pipe");
}

static void drop(int fd)
{
    if (close(fd) < 0)
        failure("close");
}

static void nonblocking(int fd)
{
    int flags = fcntl(fd, F_GETFL);
    if (flags < 0 || fcntl(fd, F_SETFL, flags | O_NONBLOCK) < 0)
        failure("set nonblocking read");
}

static bool put(int fd, const unsigned char *data, size_t size)
{
    size_t off = 0;
    while (off < size) {
        ssize_t n = write(fd, data + off, size - off);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return false;
        off += (size_t)n;
    }
    return true;
}

static ssize_t get(int fd, unsigned char *data, size_t size)
{
    ssize_t n;
    do {
        n = read(fd, data, size);
    } while (n < 0 && errno == EINTR);
    return n;
}

static void expect_empty_live(int fd)
{
    unsigned char byte = 0;
    ssize_t n = get(fd, &byte, 1);
    int saved = errno;
    need(n == -1 && (saved == EAGAIN || saved == EWOULDBLOCK),
         "expected empty nonblocking stream with a write reference");
}

static void expect_eof(int fd)
{
    unsigned char byte = 0;
    need(get(fd, &byte, 1) == 0, "positive-capacity read must observe EOF");
}

static void expect_bytes(int fd, const unsigned char *wanted, size_t count)
{
    for (size_t i = 0; i < count; ++i) {
        unsigned char byte = 0;
        need(get(fd, &byte, 1) == 1 && byte == wanted[i], "data byte mismatch");
    }
}

static void reap(pid_t child, int expected)
{
    int status = 0;
    pid_t result;
    do {
        result = waitpid(child, &status, 0);
    } while (result < 0 && errno == EINTR);
    if (result < 0)
        failure("waitpid");
    need(result == child && WIFEXITED(status) && WEXITSTATUS(status) == expected,
         "wrong owned child result");
}

static int buffered(void)
{
    int stream[2];
    make_pipe(stream);
    nonblocking(stream[0]);
    need(put(stream[1], frame, sizeof frame), "populate tiny pipe");
    drop(stream[1]);

    struct pollfd request = { .fd = stream[0], .events = POLLIN, .revents = 0 };
    int n;
    do {
        n = poll(&request, 1, 0);
    } while (n < 0 && errno == EINTR);
    if (n < 0)
        failure("poll");
    need(n == 1 && (request.revents & POLLHUP) &&
         !(request.revents & (POLLERR | POLLNVAL)), "expected owned writer hangup");
    expect_bytes(stream[0], frame, sizeof frame);
    expect_eof(stream[0]);
    drop(stream[0]);
    puts("PASS buffered-tail: hangup came before draining all four bytes, then positive read returned EOF");
    return 0;
}

static int local_alias(bool negative)
{
    int stream[2];
    make_pipe(stream);
    nonblocking(stream[0]);
    int copy = dup(stream[1]);
    if (copy < 0)
        failure("dup");
    need(put(stream[1], frame, sizeof frame), "populate tiny pipe");
    drop(stream[1]);

    unsigned char byte = 0;
    need(get(stream[0], &byte, 0) == 0, "zero request changed expected behavior");
    expect_bytes(stream[0], frame, sizeof frame);
    expect_empty_live(stream[0]);
    drop(copy);
    expect_eof(stream[0]);
    drop(stream[0]);

    if (negative) {
        puts("REJECT zero-size-is-EOF: zero requested returned 0 before four data bytes and live-empty EAGAIN");
        return 241;
    }
    puts("PASS one-alias: first writer close kept stream live; last alias close after drain produced EOF");
    return 0;
}

static struct held keeper(int stream[2], int alias, bool keep_alias, int older_gate,
                          int expected)
{
    int gate[2], ready[2];
    make_pipe(gate);
    make_pipe(ready);
    pid_t id = fork();
    if (id < 0)
        failure("fork keeper");
    if (id == 0) {
        int held = keep_alias ? alias : stream[1];
        int unused = keep_alias ? stream[1] : alias;
        if (close(gate[1]) < 0 || close(ready[0]) < 0 ||
            close(stream[0]) < 0 || close(unused) < 0 ||
            (older_gate >= 0 && close(older_gate) < 0))
            _exit(90);
        const unsigned char ok = 0xa5;
        if (!put(ready[1], &ok, 1) || close(ready[1]) < 0)
            _exit(94);
        unsigned char byte = 0;
        if (get(gate[0], &byte, 1) != 0 || close(gate[0]) < 0 ||
            close(held) < 0)
            _exit(91);
        _exit(expected);
    }
    drop(gate[0]);
    drop(ready[1]);
    unsigned char ok = 0;
    need(get(ready[0], &ok, 1) == 1 && ok == 0xa5, "keeper normalization not confirmed");
    expect_eof(ready[0]);
    drop(ready[0]);
    return (struct held){ .pid = id, .gate = gate[1], .expected = expected };
}

static pid_t launch_producer(int stream[2], int alias, int gate_a, int gate_b)
{
    pid_t id = fork();
    if (id < 0)
        failure("fork producer");
    if (id == 0) {
        if (close(stream[0]) < 0 || close(alias) < 0 ||
            close(gate_a) < 0 || close(gate_b) < 0)
            _exit(92);
        if (!put(stream[1], frame, sizeof frame) || close(stream[1]) < 0)
            _exit(93);
        _exit(17);
    }
    return id;
}

static int multiple(int negative)
{
    int stream[2];
    make_pipe(stream);
    nonblocking(stream[0]);
    int alias = dup(stream[1]);
    if (alias < 0)
        failure("dup writer");

    struct held a = keeper(stream, alias, false, -1, 23);
    struct held b = keeper(stream, alias, true, a.gate, 31);
    pid_t writer = launch_producer(stream, alias, a.gate, b.gate);
    drop(stream[1]);
    drop(alias);

    reap(writer, 17);
    expect_bytes(stream[0], frame, sizeof frame);
    expect_empty_live(stream[0]);

    drop(a.gate);
    reap(a.pid, a.expected);
    expect_empty_live(stream[0]);

    drop(b.gate);
    reap(b.pid, b.expected);
    expect_eof(stream[0]);
    drop(stream[0]);

    if (negative == 242) {
        puts("REJECT producer-exit-is-EOF: producer reaped and valid frame read, but kept writer refs still gave EAGAIN");
        return 242;
    }
    if (negative == 243) {
        puts("REJECT first-keeper-is-last: first keeper released and reaped, second still prevented EOF");
        return 243;
    }
    puts("PASS gated-owners: producer reaped; frame complete; live-empty after producer and first holder; EOF after second");
    return 0;
}

struct receipt {
    bool transport_eof, exactly_one_frame;
    size_t size;
};

static struct receipt read_receipt(bool truncate)
{
    int stream[2];
    make_pipe(stream);
    need(put(stream[1], frame, truncate ? sizeof frame - 1 : sizeof frame),
         "populate frame variant");
    drop(stream[1]);

    unsigned char collected[8];
    size_t consumed = 0;
    for (;;) {
        unsigned char byte = 0;
        ssize_t n = get(stream[0], &byte, 1);
        if (n < 0)
            failure("read frame");
        if (n == 0)
            break;
        need(consumed < sizeof collected, "unexpected oversized fixture");
        collected[consumed++] = byte;
    }
    drop(stream[0]);
    bool valid = consumed == sizeof frame && collected[0] == consumed - 1 &&
                 memcmp(collected + 1, frame + 1, sizeof frame - 1) == 0;
    return (struct receipt){ .transport_eof = true, .exactly_one_frame = valid,
                             .size = consumed };
}

static int protocol(bool negative)
{
    struct receipt good = read_receipt(false);
    struct receipt short_one = read_receipt(true);
    need(good.transport_eof && good.size == 4 && good.exactly_one_frame &&
         short_one.transport_eof && short_one.size == 3 && !short_one.exactly_one_frame,
         "transport EOF must not replace message validation");
    if (negative) {
        puts("REJECT EOF-is-valid-frame: truncated payload reached clean transport EOF but failed the promised length");
        return 244;
    }
    puts("PASS protocol-frame: both streams reached EOF, only the complete four-byte frame validated");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "buffered-tail") == 0)
        return buffered();
    if (strcmp(mode, "one-alias") == 0 || strcmp(mode, "--bad-zero") == 0)
        return local_alias(strcmp(mode, "one-alias") != 0);
    if (strcmp(mode, "gated-owners") == 0)
        return multiple(0);
    if (strcmp(mode, "--bad-writer-exit") == 0)
        return multiple(242);
    if (strcmp(mode, "--bad-first-holder") == 0)
        return multiple(243);
    if (strcmp(mode, "protocol-frame") == 0 || strcmp(mode, "--bad-eof-proof") == 0)
        return protocol(strcmp(mode, "protocol-frame") != 0);
    return 64;
}
