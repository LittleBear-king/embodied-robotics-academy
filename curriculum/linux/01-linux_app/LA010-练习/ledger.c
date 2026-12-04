#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

struct box { int dir; char path[48]; };
struct slot { int fd, group; unsigned generation, calls; const char *role; };
struct key { int fd, group; unsigned generation; };

enum op { RD, WR, PRD, PWR };
enum fault { NATIVE, INJECT_NO_SPACE, DRIFT };
enum rule { OK, OWNER, RESULT, POSITION };
struct row { enum rule rule; size_t count; ssize_t got; int error; off_t before, after; };

static struct box box(void) {
    struct box b = {.dir = -1, .path = "/tmp/la010-owned-XXXXXX"};
    CHECK(mkdtemp(b.path) != NULL);
    b.dir = open(b.path, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (b.dir == -1) { int e = errno; (void)rmdir(b.path); errno = e; }
    CHECK(b.dir >= 0);
    int f = fcntl(b.dir, F_GETFD); CHECK(f >= 0 && (f & FD_CLOEXEC));
    return b;
}
static void box_close(struct box *b) {
    CHECK(close(b->dir) == 0);
    CHECK(rmdir(b->path) == 0);
    b->dir = -1;
}
static off_t tell(int fd) { off_t o = lseek(fd, 0, SEEK_CUR); CHECK(o >= 0); return o; }

static off_t move(struct slot *s, off_t target) {
    off_t before = tell(s->fd);
    off_t after = lseek(s->fd, target, SEEK_SET);
    CHECK(after == target);
    printf("SEEK %-6s group=%d generation=%u fd=%d before=%" PRIdMAX
           " after=%" PRIdMAX "\n", s->role, s->group, s->generation,
           s->fd, (intmax_t)before, (intmax_t)after);
    return after;
}

static void install(struct slot *s, int fd, int group, int mode) {
    CHECK(fd >= 0 && s->fd == -1 && s->generation < UINT_MAX);
    int f = fcntl(fd, F_GETFD), st = fcntl(fd, F_GETFL);
    CHECK(f >= 0 && (f & FD_CLOEXEC) && st >= 0 && (st & O_ACCMODE) == mode);
    CHECK(!(st & O_APPEND));
    s->fd = fd; s->group = group; ++s->generation; s->calls = 0;
    printf("ACQUIRE %-6s group=%d generation=%u fd=%d mode=%d cloexec=1\n",
           s->role, s->group, s->generation, s->fd, mode);
}

static int create_at(int dir, const char *name) {
    int fd = openat(dir, name, O_RDWR | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    CHECK(fd >= 0);
    CHECK(unlinkat(dir, name, 0) == 0);
    return fd;
}

static void retire(struct slot *s) {
    CHECK(s->fd >= 0);
    int fd = s->fd; s->fd = -1;
    int rc = close(fd); int e = rc == -1 ? errno : 0;
    printf("RELEASE %-6s group=%d generation=%u fd=%d rc=%d error=%d\n",
           s->role, s->group, s->generation, fd, rc, e);
    CHECK(rc == 0);
}

static struct key key(const struct slot *s) {
    return (struct key){s->fd, s->group, s->generation};
}

static int has_key(const struct slot *s, struct key k) {
    return s->fd >= 0 && s->fd == k.fd && s->group == k.group &&
           s->generation == k.generation;
}

static enum rule check_row(enum op op, const struct row *r) {
    if (r->got < -1 || (r->got == -1 && r->error == 0) ||
        (r->got >= 0 && (r->error || (size_t)r->got > r->count))) return RESULT;
    if (op == PRD || op == PWR || r->got == 0) {
        if (r->before != r->after) return POSITION;
    } else if (r->got > 0 &&
               (r->after < r->before || r->after - r->before != r->got)) return POSITION;
    return OK;
}

static struct row transfer(struct slot *s, struct key k, enum op op,
                           char *b, size_t n, off_t at, enum fault fault) {
    static const char *names[] = {"read", "write", "pread", "pwrite"};
    if (!has_key(s, k)) {
        printf("REJECT %-6s generation=%u stale=%u no-io\n", s->role, s->generation, k.generation);
        return (struct row){.rule = OWNER};
    }
    if (n == 0) {
        printf("SKIP %-6s generation=%u zero request no-io\n", s->role, s->generation);
        return (struct row){.rule = OK};
    }
    CHECK(n <= 16 && at >= 0 && at <= 64);
    struct row r = {.count = n, .before = tell(s->fd)};
    if (fault == INJECT_NO_SPACE) {
        CHECK(op == WR);
        errno = ENOSPC; r.got = -1;
    } else {
        ++s->calls;
        if (fault == DRIFT) {
            CHECK(op == PRD && lseek(s->fd, at, SEEK_SET) == at);
            r.got = read(s->fd, b, n);
        } else {
            switch (op) {
            case RD: r.got = read(s->fd, b, n); break;
            case WR: r.got = write(s->fd, b, n); break;
            case PRD: r.got = pread(s->fd, b, n, at); break;
            case PWR: r.got = pwrite(s->fd, b, n, at); break;
            }
        }
    }
    r.error = r.got == -1 ? errno : 0;
    r.after = tell(s->fd);
    r.rule = check_row(op, &r);
    printf("IO %-6s group=%d generation=%u fd=%d op=%s req=%zu ret=%zd err=%d before=%" PRIdMAX
           " after=%" PRIdMAX " target=%" PRIdMAX " source=%s rule=%d\n",
           s->role, s->group, s->generation, s->fd, names[op], n, r.got, r.error,
           (intmax_t)r.before, (intmax_t)r.after, (intmax_t)at,
           fault == INJECT_NO_SPACE ? "injected" : (fault == DRIFT ? "mutant" : "native"), r.rule);
    return r;
}

static int complete(size_t plan, size_t done, int stopped) { return !stopped && plan == done; }

static void observe(int fd, const char *expect) {
    char b[16]; size_t n = strlen(expect);
    CHECK(n < sizeof b && pread(fd, b, sizeof b, 0) == (ssize_t)n);
    CHECK(memcmp(b, expect, n) == 0);
}

static void normal(void) {
    struct box b = box();
    struct slot s = {.fd=-1, .role="record"}, d = {.fd=-1, .role="alias"};
    install(&s, create_at(b.dir, "record"), 1, O_RDWR);
    char data[] = "ABCDEF", got[9] = "????????";
    CHECK(transfer(&s, key(&s), WR, data, 0, 0, NATIVE).rule == OK && s.calls == 0);
    size_t done = 0;
    while (done < sizeof data - 1) {
        size_t rest = sizeof data - 1 - done;
        struct row r = transfer(&s, key(&s), WR, data + done, rest < 2 ? rest : 2, 0, NATIVE);
        CHECK(r.rule == OK && r.got > 0);
        done += (size_t)r.got;
    }
    CHECK(complete(sizeof data - 1, done, 0) && tell(s.fd) == 6);
    install(&d, fcntl(s.fd, F_DUPFD_CLOEXEC, 3), s.group, O_RDWR);
    errno = EIO;
    struct row r = transfer(&d, key(&d), PRD, got, 2, 1, NATIVE);
    CHECK(r.rule == OK && r.got == 2 && r.error == 0 && memcmp(got, "BC", 2) == 0);
    CHECK(tell(s.fd) == 6 && move(&s, 0) == 0 && tell(d.fd) == 0);
    memset(got, '?', sizeof got);
    r = transfer(&d, key(&d), RD, got, sizeof got, 0, NATIVE);
    CHECK(r.rule == OK && r.got == 6 && got[6] == '?' &&
          memcmp(got, data, 6) == 0 && tell(s.fd) == 6);
    r = transfer(&s, key(&s), RD, got, 1, 0, NATIVE);
    CHECK(r.rule == OK && r.got == 0 && r.error == 0);
    retire(&d); observe(s.fd, "ABCDEF");
    retire(&s); box_close(&b);
    puts("PASS ledger: anchored open, capped chunks, shared cursor, positional read, short read and EOF");
}

static void denied(void) {
    struct box b = box();
    int w = openat(b.dir, "readonly", O_RDWR | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    CHECK(w >= 0 && write(w, "A", 1) == 1);
    int ro = openat(b.dir, "readonly", O_RDONLY | O_CLOEXEC);
    int removed = unlinkat(b.dir, "readonly", 0);
    CHECK(removed == 0 && close(w) == 0 && ro >= 0);
    struct slot s = {.fd=-1, .role="reader"}; install(&s, ro, 2, O_RDONLY);
    char mark = 'X';
    struct row r = transfer(&s, key(&s), WR, &mark, 1, 0, NATIVE);
    CHECK(r.rule == OK && r.got == -1 && r.error == EBADF && r.before == r.after);
    observe(s.fd, "A");
    retire(&s); box_close(&b);
    puts("PASS failure provenance: real EBADF captured before observations; no content change");
}

static void partial(int bad) {
    struct box b = box();
    struct slot s = {.fd=-1, .role="draft"};
    install(&s, create_at(b.dir, "draft"), 3, O_RDWR);
    char data[] = "ABCD";
    struct row x = transfer(&s, key(&s), WR, data, 2, 0, NATIVE);
    CHECK(x.rule == OK && x.got == 2);
    struct row y = transfer(&s, key(&s), WR, data + 2, 2, 0, INJECT_NO_SPACE);
    CHECK(y.rule == OK && y.got == -1 && y.error == ENOSPC && s.calls == 1);
    CHECK(!complete(4, (size_t)x.got, y.got < 0));
    observe(s.fd, "AB");
    retire(&s); box_close(&b);
    if (bad) {
        fputs("EXPECTED_BAD publish: earlier progress did not authorize the complete record\n", stderr);
        exit(73);
    }
    puts("PASS partial: confirmed prefix remains; injected error stops simulated publication");
}

static void reused(int bad) {
    struct box b = box();
    struct slot s = {.fd=-1, .role="record"};
    install(&s, create_at(b.dir, "old"), 4, O_RDWR);
    struct key stale = key(&s);
    retire(&s);
    install(&s, create_at(b.dir, "new"), 5, O_RDWR);
    CHECK(s.fd == stale.fd);
    char mark = 'N';
    struct row r = transfer(&s, stale, PWR, &mark, 1, 0, NATIVE);
    CHECK(r.rule == OWNER && s.calls == 0 && tell(s.fd) == 0);
    observe(s.fd, "");
    r = transfer(&s, key(&s), PWR, &mark, 1, 0, NATIVE);
    CHECK(r.rule == OK && r.got == 1 && s.calls == 1);
    observe(s.fd, "N");
    retire(&s); box_close(&b);
    if (bad) {
        fputs("EXPECTED_BAD ownership: same integer was not the same live generation\n", stderr);
        exit(74);
    }
    puts("PASS reuse: stale request rejected before syscall; current request succeeds");
}

static void bad_full(void) {
    struct box b = box(); struct slot s = {.fd=-1, .role="record"};
    install(&s, create_at(b.dir, "short"), 6, O_RDWR);
    CHECK(write(s.fd, "AB", 2) == 2);
    char got[5] = "????";
    struct row a = transfer(&s, key(&s), PRD, got, 4, 0, NATIVE);
    CHECK(a.rule == OK && a.got == 2 && got[2] == '?');
    struct row z = transfer(&s, key(&s), PRD, got + 2, 2, 2, NATIVE);
    CHECK(z.rule == OK && z.got == 0 && got[2] == '?' && !complete(4, (size_t)a.got, 0));
    retire(&s); box_close(&b);
    fputs("EXPECTED_BAD full: a positive count and normal EOF left a truncated record\n", stderr);
    exit(71);
}

static void bad_position(void) {
    struct box b = box(); struct slot s = {.fd=-1, .role="record"};
    install(&s, create_at(b.dir, "position"), 7, O_RDWR);
    CHECK(write(s.fd, "ABCDEF", 6) == 6 && lseek(s.fd, 0, SEEK_SET) == 0);
    char x = '?';
    struct row r = transfer(&s, key(&s), PRD, &x, 1, 2, DRIFT);
    CHECK(r.got == 1 && x == 'C' && r.before == 0 && r.after == 3 && r.rule == POSITION);
    retire(&s); box_close(&b);
    fputs("EXPECTED_BAD position: content was correct but the shared cursor moved\n", stderr);
    exit(72);
}

int main(int argc, char **argv) {
    if (argc == 1) { normal(); denied(); partial(0); reused(0); return 0; }
    if (argc == 2 && strcmp(argv[1], "bad-full") == 0) bad_full();
    else if (argc == 2 && strcmp(argv[1], "bad-position") == 0) bad_position();
    else if (argc == 2 && strcmp(argv[1], "bad-publish") == 0) partial(1);
    else if (argc == 2 && strcmp(argv[1], "bad-owner") == 0) reused(1);
    else {
        fputs("usage: ledger [bad-full|bad-position|bad-publish|bad-owner]\n", stderr);
        return 2;
    }
    return 0;
}
