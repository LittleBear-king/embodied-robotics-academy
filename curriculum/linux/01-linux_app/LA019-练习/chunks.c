#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

enum { MAX_CHUNK = 1024, DEMO_LIMIT = 32768 };
enum state { COMPLETE, EOF_CLEAN, EOF_EARLY, BYTE_LIMIT, CALL_LIMIT, FAILURE, INVALID };
struct goals { size_t start, want; int exact; };
struct budget { size_t block, bytes, calls; };
struct receipt { enum state state; size_t seen, tries, largest; uint64_t sum; int error; };
struct source {
    int fd; size_t cap, attempts, physical, biggest;
    size_t interrupt_at, fail_at;
    int all_interrupt;
};

static unsigned char byte_at(size_t pos) { return (unsigned char)((pos * 13 + 7) % 251); }
static uint64_t expected(size_t start, size_t amount) {
    uint64_t sum = 0;
    for (size_t i = 0; i < amount; ++i) sum += byte_at(start + i);
    return sum;
}

static int make_pattern(size_t length) {
    CHECK(length <= DEMO_LIMIT);
    char name[] = "/tmp/la019-owned-XXXXXX";
    int fd = mkstemp(name); CHECK(fd >= 0 && unlink(name) == 0);
    unsigned char b[128];
    for (size_t p = 0; p < length;) {
        size_t n = length - p < sizeof b ? length - p : sizeof b;
        for (size_t i = 0; i < n; ++i) b[i] = byte_at(p + i);
        ssize_t k = write(fd, b, n); int e = errno;
        if (k == -1 && e == EINTR) continue;
        CHECK(k > 0 && (size_t)k <= n);
        p += (size_t)k;
    }
    return fd;
}

static ssize_t next(struct source *s, unsigned char *b, size_t n, off_t at) {
    ++s->attempts;
    if (s->all_interrupt || s->attempts == s->interrupt_at) { errno = EINTR; return -1; }
    if (s->attempts == s->fail_at) { errno = EIO; return -1; }
    if (s->cap && n > s->cap) n = s->cap;
    ++s->physical;
    if (s->biggest < n) s->biggest = n;
    return pread(s->fd, b, n, at);
}

static struct receipt scan(struct source *s, struct goals g, struct budget b) {
    struct receipt r = {.state = INVALID};
    size_t span = g.exact ? g.want : b.bytes;
    if (!b.block || b.block > MAX_CHUNK || b.bytes > DEMO_LIMIT ||
        g.start > DEMO_LIMIT || span > DEMO_LIMIT - g.start) return r;
    unsigned char block[MAX_CHUNK];
    for (;;) {
        if (g.exact && r.seen == g.want) { r.state = COMPLETE; return r; }
        if (r.seen == b.bytes) { r.state = BYTE_LIMIT; return r; }
        if (r.tries == b.calls) { r.state = CALL_LIMIT; return r; }
        size_t limit = b.bytes - r.seen;
        if (g.exact && g.want - r.seen < limit) limit = g.want - r.seen;
        if (b.block < limit) limit = b.block;
        CHECK(limit > 0);
        if (r.largest < limit) r.largest = limit;
        ++r.tries;
        ssize_t got = next(s, block, limit, (off_t)(g.start + r.seen));
        int e = errno;
        if (got == -1) {
            if (e == EINTR) continue;
            r.state = FAILURE; r.error = e; return r;
        }
        CHECK(got >= 0 && (size_t)got <= limit);
        if (got == 0) { r.state = g.exact ? EOF_EARLY : EOF_CLEAN; return r; }
        for (size_t i = 0; i < (size_t)got; ++i) r.sum += block[i];
        r.seen += (size_t)got;
    }
}

static void exact(void) {
    struct source s = {.fd = make_pattern(12333), .cap = 199, .interrupt_at = 3};
    struct receipt r = scan(&s, (struct goals){37,9000,1}, (struct budget){1024,9000,100});
    CHECK(r.state == COMPLETE && r.seen == 9000 && r.sum == expected(37,9000));
    CHECK(r.tries == (9000 + 198)/199 + 1 && s.physical == r.tries - 1);
    CHECK(r.largest == 1024 && s.biggest == 199 && lseek(s.fd, 0, SEEK_CUR) == 12333);
    CHECK(close(s.fd) == 0);
    printf("PASS exact: wanted=9000 consumed=%zu attempts=%zu largest_request=%zu actual_adapter_chunk=%zu\n",
           r.seen, r.tries, r.largest, s.biggest);
}

static void eof(void) {
    struct source s = {.fd = make_pattern(8195)};
    struct receipt r = scan(&s, (struct goals){0,0,0}, (struct budget){512,10000,22});
    CHECK(r.state == EOF_CLEAN && r.seen == 8195 && r.sum == expected(0,8195));
    CHECK(r.tries == 18 && s.physical == 18 && r.error == 0 && close(s.fd) == 0);
    puts("PASS EOF: sixteen whole chunks, three bytes, and one positive-size EOF probe");
}

static void bounded(void) {
    struct source s = {.fd = make_pattern(20)};
    struct receipt a = scan(&s, (struct goals){0,8,1}, (struct budget){4,8,2});
    CHECK(a.state == COMPLETE && a.seen == 8 && a.tries == 2 && a.sum == expected(0,8));
    s = (struct source){.fd = s.fd};
    struct receipt z = scan(&s, (struct goals){0,0,0}, (struct budget){4,8,4});
    CHECK(z.state == BYTE_LIMIT && z.seen == 8 && z.tries == 2);
    s = (struct source){.fd = s.fd};
    z = scan(&s, (struct goals){DEMO_LIMIT,1,1}, (struct budget){4,8,4});
    CHECK(z.state == INVALID && s.attempts == 0);
    z = scan(&s, (struct goals){0,0,1}, (struct budget){4,0,0});
    CHECK(z.state == COMPLETE && z.seen == 0 && s.attempts == 0);
    CHECK(close(s.fd) == 0);
    puts("PASS budget: exact target and unknown EOF differ; out-of-window and empty need no I/O");
}

static void bad_early(void) {
    struct source s = {.fd = make_pattern(2049)};
    struct receipt r = scan(&s, (struct goals){0,3000,1}, (struct budget){1024,3000,8});
    CHECK(r.state == EOF_EARLY && r.seen == 2049 && r.tries == 4 &&
          r.sum == expected(0,2049) && close(s.fd) == 0);
    fputs("EXPECTED_BAD 161: request for an exact region ended after a real short prefix\n", stderr);
    exit(161);
}

static void bad_progress(void) {
    struct source s = {.fd = make_pattern(32), .cap = 2};
    unsigned char initial[5], correct[5], skipped[5];
    CHECK(next(&s, initial, 5, 0) == 2 && initial[0] == byte_at(0) && initial[1] == byte_at(1));
    CHECK(next(&s, correct, 5, 2) == 2 && next(&s, skipped, 5, 5) == 2);
    CHECK(correct[0] == byte_at(2) && skipped[0] == byte_at(5) && correct[0] != skipped[0]);
    CHECK(close(s.fd) == 0);
    fputs("EXPECTED_BAD 162: advancing by requested count skipped confirmed next input\n", stderr);
    exit(162);
}

static void bad_error(void) {
    struct source s = {.fd = make_pattern(20), .cap = 3, .fail_at = 2};
    struct receipt r = scan(&s, (struct goals){1,12,1}, (struct budget){8,12,8});
    CHECK(r.state == FAILURE && r.error == EIO && r.seen == 3 && r.tries == 2 &&
          s.physical == 1 && r.sum == expected(1,3) && close(s.fd) == 0);
    fputs("EXPECTED_BAD 163: injected error did not erase earlier progress or certify EOF\n", stderr);
    exit(163);
}

static void bad_eof_cap(void) {
    struct source short_source = {.fd = make_pattern(8)}, long_source = {.fd = make_pattern(9)};
    struct goals g = {0,0,0}; struct budget b = {4,8,4};
    struct receipt x = scan(&short_source, g, b), y = scan(&long_source, g, b);
    CHECK(x.state == BYTE_LIMIT && y.state == BYTE_LIMIT && x.seen == 8 && y.seen == 8 &&
          x.sum == y.sum && x.tries == 2 && y.tries == 2);
    CHECK(close(short_source.fd) == 0 && close(long_source.fd) == 0);
    fputs("EXPECTED_BAD 164: byte-limit prefix did not prove whether another byte exists\n", stderr);
    exit(164);
}

static void bad_calls(void) {
    struct source s = {.fd = make_pattern(10), .all_interrupt = 1};
    struct receipt r = scan(&s, (struct goals){0,8,1}, (struct budget){4,8,4});
    CHECK(r.state == CALL_LIMIT && r.seen == 0 && r.tries == 4 && s.physical == 0);
    CHECK(close(s.fd) == 0);
    fputs("EXPECTED_BAD 165: synthetic interruption could not bypass the attempt budget\n", stderr);
    exit(165);
}

int main(int argc, char **argv) {
    if (argc == 1) { exact(); eof(); bounded(); return 0; }
    if (argc == 2 && !strcmp(argv[1], "bad-early-eof")) bad_early();
    else if (argc == 2 && !strcmp(argv[1], "bad-progress")) bad_progress();
    else if (argc == 2 && !strcmp(argv[1], "bad-error")) bad_error();
    else if (argc == 2 && !strcmp(argv[1], "bad-eof-cap")) bad_eof_cap();
    else if (argc == 2 && !strcmp(argv[1], "bad-call-limit")) bad_calls();
    else {
        fputs("usage: chunks [bad-early-eof|bad-progress|bad-error|bad-eof-cap|bad-call-limit]\n", stderr);
        return 2;
    }
    return 0;
}
