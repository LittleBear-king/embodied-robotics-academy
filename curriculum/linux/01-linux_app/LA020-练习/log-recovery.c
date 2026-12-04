#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

enum { HEAD = 5, TRAIL = 1, MAX_BODY = 16, MAX_LOG = 512, MAX_READ_TRIES = 2048 };
enum kind { CLEAN, CUT_HEAD, CUT_BODY, CUT_CHECK, FORMAT, SIZE, SUM, ORDER, READ_FAIL, OVER_BUDGET };
enum decision { UNCHANGED, COPY_PREFIX, REFUSE };
struct scan { enum kind kind; size_t good, examined, records; unsigned last; int error; };
struct source { int fd; size_t attempt, fail_at; };
struct result { enum decision decision; struct scan scan; int candidate; };
struct pulled { size_t got; int error; };

static int owned(void) {
    char name[] = "/tmp/la020-owned-XXXXXX";
    int fd = mkstemp(name); CHECK(fd >= 0 && unlink(name) == 0);
    return fd;
}
static void write_all(int fd, const unsigned char *b, size_t n) {
    size_t i = 0;
    while (i < n) {
        ssize_t k = write(fd, b + i, n - i); int e = errno;
        if (k == -1 && e == EINTR) continue;
        CHECK(k > 0 && (size_t)k <= n - i);
        i += (size_t)k;
    }
}

static unsigned char sum_of(const unsigned char *a, size_t na, const unsigned char *b, size_t nb) {
    unsigned total = 0;
    for (size_t i = 0; i < na; ++i) total += a[i];
    for (size_t i = 0; i < nb; ++i) total += b[i];
    return (unsigned char)(total & 255);
}
static size_t frame(unsigned char *b, unsigned seq, const char *payload) {
    size_t n = strlen(payload);
    CHECK(n >= 1 && n <= MAX_BODY && seq >= 1 && seq <= 255);
    b[0] = 0x4c; b[1] = 0x47; b[2] = 1; b[3] = (unsigned char)n; b[4] = (unsigned char)seq;
    memcpy(b + HEAD, payload, n);
    b[HEAD + n] = sum_of(b, HEAD, b + HEAD, n);
    return HEAD + n + TRAIL;
}
static int fixture(const unsigned char *b, size_t n) {
    int fd = owned(); write_all(fd, b, n); return fd;
}

static struct pulled pull(struct source *s, unsigned char *b, size_t n, size_t at) {
    size_t i = 0;
    while (i < n) {
        if (s->attempt == MAX_READ_TRIES) return (struct pulled){i, EAGAIN};
        if (++s->attempt == s->fail_at) return (struct pulled){i, EIO};
        ssize_t k = pread(s->fd, b + i, n - i, (off_t)(at + i));
        int e = errno;
        if (k == -1 && e == EINTR) continue;
        if (k == -1) return (struct pulled){i,e};
        CHECK(k >= 0 && (size_t)k <= n - i);
        if (k == 0) break;
        i += (size_t)k;
    }
    return (struct pulled){i,0};
}

static struct scan inspect(int fd, size_t fail_at) {
    struct scan r = {0};
    struct stat st;
    if (fstat(fd, &st) == -1) { r.kind = READ_FAIL; r.error = errno; return r; }
    if (!S_ISREG(st.st_mode) || st.st_size < 0) { r.kind = READ_FAIL; r.error = EINVAL; return r; }
    if (st.st_size > MAX_LOG) { r.kind = OVER_BUDGET; return r; }

    struct source s = {.fd=fd, .fail_at=fail_at};
    for (;;) {
        unsigned char h[HEAD], b[MAX_BODY], tag;
        struct pulled p = pull(&s, h, HEAD, r.examined);
        r.examined += p.got;
        if (p.error) { r.kind = READ_FAIL; r.error = p.error; return r; }
        if (!p.got) { r.kind = CLEAN; return r; }
        if (p.got < HEAD) { r.kind = CUT_HEAD; return r; }
        if (h[0] != 0x4c || h[1] != 0x47 || h[2] != 1) { r.kind = FORMAT; return r; }
        size_t n = h[3];
        if (!n || n > MAX_BODY) { r.kind = SIZE; return r; }
        p = pull(&s, b, n, r.examined);
        r.examined += p.got;
        if (p.error) { r.kind = READ_FAIL; r.error = p.error; return r; }
        if (p.got < n) { r.kind = CUT_BODY; return r; }
        p = pull(&s, &tag, TRAIL, r.examined);
        r.examined += p.got;
        if (p.error) { r.kind = READ_FAIL; r.error = p.error; return r; }
        if (p.got < TRAIL) { r.kind = CUT_CHECK; return r; }
        if (tag != sum_of(h, HEAD, b, n)) { r.kind = SUM; return r; }
        if ((unsigned)h[4] != r.last + 1) { r.kind = ORDER; return r; }
        r.good = r.examined; r.last = h[4]; ++r.records;
    }
}

static struct result recover(int fd, size_t fail_at) {
    struct result out = {.decision=REFUSE, .scan=inspect(fd, fail_at), .candidate=-1};
    struct scan r = out.scan;
    if (r.kind == CLEAN) { out.decision = UNCHANGED; return out; }
    if (!r.records || (r.kind != CUT_HEAD && r.kind != CUT_BODY && r.kind != CUT_CHECK)) return out;
    out.candidate = owned();
    struct source src = {.fd=fd};
    unsigned char block[7];
    for (size_t p = 0; p < r.good;) {
        size_t n = r.good - p < sizeof block ? r.good - p : sizeof block;
        struct pulled got = pull(&src, block, n, p);
        CHECK(!got.error && got.got == n);
        write_all(out.candidate, block, n);
        p += n;
    }
    struct scan s = inspect(out.candidate, 0);
    CHECK(s.kind == CLEAN && s.records == r.records && s.last == r.last && s.good == r.good);
    out.decision = COPY_PREFIX;
    return out;
}

static void same(int fd, const unsigned char *expect, size_t n) {
    unsigned char data[64], extra = 0x55;
    struct source s = {.fd=fd};
    CHECK(n <= sizeof data);
    struct pulled content = pull(&s, data, n, 0);
    CHECK(!content.error && content.got == n && !memcmp(data, expect, n));
    struct pulled z = pull(&s, &extra, 1, n);
    CHECK(!z.got && !z.error && extra == 0x55);
}
static size_t first_two(unsigned char *b) {
    size_t n = frame(b, 1, "AB");
    n += frame(b + n, 2, "CDE");
    CHECK(n == 17);
    return n;
}

static void clean(void) {
    unsigned char b[64]; size_t n = first_two(b);
    n += frame(b + n, 3, "KLMN");
    int fd = fixture(b, n);
    CHECK(lseek(fd, 0, SEEK_CUR) == (off_t)n);
    struct result r = recover(fd, 0);
    CHECK(r.decision == UNCHANGED && r.candidate == -1 && r.scan.kind == CLEAN &&
          r.scan.good == n && r.scan.examined == n && r.scan.records == 3 && r.scan.last == 3);
    CHECK(lseek(fd, 0, SEEK_CUR) == (off_t)n);
    same(fd, b, n); CHECK(close(fd) == 0);
    puts("PASS clean: three complete records, no candidate and no source change");
}

static void cuts(int bad) {
    unsigned char b[64]; size_t prefix = first_two(b);
    size_t full = prefix + frame(b + prefix, 3, "KLMN");
    const size_t ends[] = {prefix + 3, prefix + HEAD + 1, full - 1};
    const enum kind why[] = {CUT_HEAD,CUT_BODY,CUT_CHECK};
    for (size_t i = 0; i < sizeof ends / sizeof ends[0]; ++i) {
        int fd = fixture(b, ends[i]);
        struct result r = recover(fd, 0);
        CHECK(r.decision == COPY_PREFIX && r.candidate >= 0 && r.candidate != fd);
        CHECK(r.scan.kind == why[i] && r.scan.records == 2 && r.scan.last == 2 &&
              r.scan.good == prefix && r.scan.examined == ends[i]);
        same(fd, b, ends[i]); same(r.candidate, b, prefix);
        struct result again = recover(r.candidate, 0);
        CHECK(again.decision == UNCHANGED && again.candidate == -1 && again.scan.good == prefix);
        CHECK(close(r.candidate) == 0 && close(fd) == 0);
    }
    if (bad) {
        fputs("EXPECTED_BAD 171: incomplete final records were never accepted; only a separate prefix was recoverable\n", stderr);
        exit(171);
    }
    puts("PASS tails: three separate candidates were exact valid prefixes; source unchanged; idempotent rescan");
}

static void empty(void) {
    unsigned char b[] = {0};
    int fd = fixture(b, 0);
    struct result r = recover(fd, 0);
    CHECK(r.decision == UNCHANGED && r.candidate == -1 && r.scan.kind == CLEAN && !r.scan.good);
    same(fd, b, 0); CHECK(close(fd) == 0);
    puts("PASS empty: record-boundary EOF without fabricating a recovery");
}

static void refuse(int which) {
    unsigned char b[64]; size_t n = first_two(b);
    size_t fail_at = 0, known = 8; enum kind reject = SUM;
    if (which == 172) {
        n += frame(b + n, 3, "KLMN");
        b[8 + HEAD] ^= 1;
    } else if (which == 173) {
        n = 8 + frame(b + 8, 1, "CDE"); reject = ORDER;
    } else if (which == 174) {
        n = 3; known = 0; reject = CUT_HEAD;
    } else if (which == 175) {
        fail_at = 4; reject = READ_FAIL;
    } else if (which == 176) {
        reject = OVER_BUDGET; known = 0;
    } else CHECK(0);
    int fd = fixture(b, n);
    if (which == 176) CHECK(ftruncate(fd, MAX_LOG + 1) == 0);
    struct result r = recover(fd, fail_at);
    CHECK(r.decision == REFUSE && r.candidate == -1 && r.scan.kind == reject && r.scan.good == known);
    if (which == 175) CHECK(r.scan.error == EIO && r.scan.examined == 8);
    if (which == 176) {
        struct stat st; CHECK(fstat(fd, &st) == 0 && st.st_size == MAX_LOG + 1 && r.scan.examined == 0);
    } else same(fd, b, n);
    CHECK(close(fd) == 0);
    const char *messages[] = {"middle checksum mismatch despite later bytes",
                              "valid checksum did not authorize a duplicate sequence",
                              "truncated first record left no confirmed prefix",
                              "injected I/O error was neither a clean end nor a recoverable tail",
                              "oversized fixture refused before scanning"};
    fprintf(stderr, "EXPECTED_BAD %d: %s; source unchanged; no candidate\n",
            which, messages[which - 172]);
    exit(which);
}

int main(int argc, char **argv) {
    if (argc == 1) { clean(); cuts(0); empty(); return 0; }
    if (argc == 2) {
        const char *s = argv[1];
        if (!strcmp(s, "bad-tail")) cuts(1);
        else if (!strcmp(s, "bad-checksum")) refuse(172);
        else if (!strcmp(s, "bad-sequence")) refuse(173);
        else if (!strcmp(s, "bad-no-prefix")) refuse(174);
        else if (!strcmp(s, "bad-read-error")) refuse(175);
        else if (!strcmp(s, "bad-budget")) refuse(176);
    }
    fputs("usage: log-recovery [bad-tail|bad-checksum|bad-sequence|bad-no-prefix|bad-read-error|bad-budget]\n", stderr);
    return 2;
}
