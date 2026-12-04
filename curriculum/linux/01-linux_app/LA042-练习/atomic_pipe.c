#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

enum { budget = 1024 * 1024 };

struct limits {
    size_t atomic, capacity;
};

static void failure(const char *where)
{
    perror(where);
    exit(70);
}

static void need(bool good, const char *why)
{
    if (!good) {
        fprintf(stderr, "HARNESS: %s\n", why);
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

static struct limits discover(int fd)
{
    errno = 0;
    long atomic = fpathconf(fd, _PC_PIPE_BUF);
    if (atomic < 0 && errno != 0)
        failure("fpathconf(_PC_PIPE_BUF)");
    int capacity = fcntl(fd, F_GETPIPE_SZ);
    if (capacity < 0)
        failure("F_GETPIPE_SZ");
    need(atomic > 113 && atomic <= budget && capacity >= atomic &&
         capacity <= budget, "own pipe configuration outside local bounded fixture");
    return (struct limits){ .atomic = (size_t)atomic,
                            .capacity = (size_t)capacity };
}

static void nonblocking(int fd)
{
    int old = fcntl(fd, F_GETFL);
    if (old < 0 || fcntl(fd, F_SETFL, old | O_NONBLOCK) < 0)
        failure("nonblocking writer");
}

static unsigned char *buffer(size_t n)
{
    unsigned char *p = malloc(n);
    if (p == NULL)
        failure("malloc");
    return p;
}

static ssize_t send_once(int fd, const unsigned char *p, size_t n)
{
    ssize_t rc;
    do {
        rc = write(fd, p, n);
    } while (rc < 0 && errno == EINTR);
    return rc;
}

static ssize_t receive(int fd, unsigned char *p, size_t n)
{
    ssize_t rc;
    do {
        rc = read(fd, p, n);
    } while (rc < 0 && errno == EINTR);
    return rc;
}

static void reap(pid_t pid, int expected)
{
    int status = 0;
    pid_t got;
    do {
        got = waitpid(pid, &status, 0);
    } while (got < 0 && errno == EINTR);
    if (got < 0)
        failure("waitpid");
    need(got == pid && WIFEXITED(status) && WEXITSTATUS(status) == expected,
         "wrong trusted writer status");
}

static pid_t writer(int data[2], int gate[2], const unsigned char *record,
                    size_t n, int expected)
{
    pid_t id = fork();
    if (id < 0)
        failure("fork");
    if (id == 0) {
        if (close(data[0]) < 0 || close(gate[1]) < 0)
            _exit(90);
        unsigned char byte = 0;
        if (receive(gate[0], &byte, 1) != 0 || close(gate[0]) < 0)
            _exit(91);
        if (send_once(data[1], record, n) != (ssize_t)n || close(data[1]) < 0)
            _exit(92);
        _exit(expected);
    }
    return id;
}

static int atomic_boundary(void)
{
    int data[2], gate[2];
    make_pipe(data);
    make_pipe(gate);
    struct limits lim = discover(data[1]);
    unsigned char *a = buffer(lim.atomic), *b = buffer(lim.atomic);
    memset(a, 'A', lim.atomic);
    memset(b, 'B', lim.atomic);
    pid_t left = writer(data, gate, a, lim.atomic, 17);
    pid_t right = writer(data, gate, b, lim.atomic, 23);
    drop(data[1]);
    drop(gate[0]);
    drop(gate[1]);

    unsigned char previous = 0;
    size_t runs = 0, count_a = 0, count_b = 0, reads = 0;
    for (;;) {
        unsigned char chunk[113];
        ssize_t n = receive(data[0], chunk, sizeof chunk);
        if (n < 0)
            failure("read records");
        if (n == 0)
            break;
        ++reads;
        for (ssize_t i = 0; i < n; ++i) {
            unsigned char byte = chunk[i];
            need(byte == 'A' || byte == 'B', "unknown record byte");
            if (byte != previous)
                ++runs;
            previous = byte;
            if (byte == 'A')
                ++count_a;
            else
                ++count_b;
        }
    }
    drop(data[0]);
    reap(left, 17);
    reap(right, 23);
    free(a);
    free(b);
    need(runs == 2 && count_a == lim.atomic && count_b == lim.atomic && reads > 2,
         "exact-boundary writes failed contiguous-run test");
    puts("PASS atomic-edge: two single PIPE_BUF writes formed two contiguous runs across many small reads");
    return 0;
}

static int read_chunks(bool negative)
{
    int data[2];
    make_pipe(data);
    const unsigned char first[] = "ABCD", second[] = "efg";
    need(send_once(data[1], first, 4) == 4 && send_once(data[1], second, 3) == 3,
         "fixture writes must be complete");
    drop(data[1]);

    unsigned char chunk[4];
    need(receive(data[0], chunk, 3) == 3 && memcmp(chunk, "ABC", 3) == 0,
         "first read must split the first write");
    need(receive(data[0], chunk, 4) == 4 && memcmp(chunk, "Defg", 4) == 0,
         "second read must cross the write boundary");
    need(receive(data[0], chunk, 1) == 0, "tiny pipe EOF");
    drop(data[0]);
    if (negative) {
        puts("REJECT read-matches-write: writes ABCD/efg became reads ABC/Defg");
        return 241;
    }
    puts("PASS read-chunks: one read split a write and another crossed two writes");
    return 0;
}

static void verify_stream(int fd, const unsigned char *before, size_t length,
                          const unsigned char *after, size_t extra)
{
    unsigned char chunk[211];
    size_t total = 0;
    for (;;) {
        ssize_t n = receive(fd, chunk, sizeof chunk);
        if (n < 0)
            failure("read nonblocking test stream");
        if (n == 0)
            break;
        for (ssize_t i = 0; i < n; ++i) {
            need(total < length + extra, "unexpected bytes in test stream");
            unsigned char expected = total < length ? before[total] : after[total - length];
            need(chunk[i] == expected, "unexpected committed prefix");
            ++total;
        }
    }
    need(total == length + extra, "wrong number of committed bytes");
}

static int small(bool negative)
{
    int data[2];
    make_pipe(data);
    struct limits lim = discover(data[1]);
    nonblocking(data[1]);

    size_t occupied = lim.capacity - 1;
    unsigned char *base = buffer(occupied);
    memset(base, 'P', occupied);
    need(send_once(data[1], base, occupied) == (ssize_t)occupied,
         "could not construct controlled near-full pipe");
    const unsigned char denied[] = {'X', 'Y'};
    const unsigned char one[] = {'Z'};
    ssize_t rc = send_once(data[1], denied, sizeof denied);
    int saved = errno;
    need(rc == -1 && (saved == EAGAIN || saved == EWOULDBLOCK),
         "small write with insufficient room must report EAGAIN");
    need(send_once(data[1], one, sizeof one) == (ssize_t)sizeof one,
         "last one-byte write should fit completely");
    drop(data[1]);
    verify_stream(data[0], base, occupied, one, sizeof one);
    drop(data[0]);
    free(base);

    if (negative) {
        puts("REJECT some-room-means-prefix: two-byte small write gave EAGAIN and no prefix; later one byte fit");
        return 242;
    }
    puts("PASS small-nonblock: two-byte write committed nothing on EAGAIN, next one-byte write was whole");
    return 0;
}

static int large(bool negative)
{
    int data[2];
    make_pipe(data);
    struct limits lim = discover(data[1]);
    nonblocking(data[1]);
    size_t requested = lim.capacity + lim.atomic;
    unsigned char *payload = buffer(requested);
    for (size_t i = 0; i < requested; ++i)
        payload[i] = (unsigned char)('a' + i % 7);
    ssize_t actual = send_once(data[1], payload, requested);
    need(actual > 0 && (size_t)actual < requested && (size_t)actual <= lim.capacity,
         "empty bounded pipe should accept a proper prefix of this large request");

    drop(data[1]);
    verify_stream(data[0], payload, (size_t)actual, NULL, 0);
    drop(data[0]);
    free(payload);
    if (negative) {
        puts("REJECT large-success-means-all: a positive nonblocking write committed only a verified prefix");
        return 243;
    }
    puts("PASS large-nonblock: request exceeded capacity and PIPE_BUF; positive prefix matched the actual return count");
    return 0;
}

static bool preserve_actor_order(const char *story)
{
    size_t ia = 0, ib = 0;
    const char *a = "abcd", *b = "xy";
    for (size_t i = 0; story[i] != '\0'; ++i) {
        if (ia < 4 && story[i] == a[ia])
            ++ia;
        else if (ib < 2 && story[i] == b[ib])
            ++ib;
        else
            return false;
    }
    return ia == 4 && ib == 2;
}

static int model(bool negative)
{
    const char *grouped = "abcdxy", *mixed = "abxycd";
    need(preserve_actor_order(grouped) && preserve_actor_order(mixed) &&
         strstr(grouped, "abcd") != NULL && strstr(mixed, "abcd") == NULL &&
         strstr(mixed, "xy") != NULL, "synthetic fragment order mismatch");
    if (negative) {
        puts("REJECT above-limit-must-interleave: model permits contiguous or interleaved large writes; not a scheduler prediction");
        return 244;
    }
    puts("PASS interleave-model: grouped and interleaved stories preserve actor order; large-write contiguity is not guaranteed");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "atomic-edge") == 0)
        return atomic_boundary();
    if (strcmp(mode, "read-chunks") == 0 || strcmp(mode, "--bad-read-boundary") == 0)
        return read_chunks(strcmp(mode, "read-chunks") != 0);
    if (strcmp(mode, "small-nonblock") == 0 || strcmp(mode, "--bad-room") == 0)
        return small(strcmp(mode, "small-nonblock") != 0);
    if (strcmp(mode, "large-nonblock") == 0 || strcmp(mode, "--bad-large") == 0)
        return large(strcmp(mode, "large-nonblock") != 0);
    if (strcmp(mode, "interleave-model") == 0 || strcmp(mode, "--bad-interleave") == 0)
        return model(strcmp(mode, "interleave-model") != 0);
    return 64;
}
