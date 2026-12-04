#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

static int fresh(const char *seed) {
    char name[] = "/tmp/la008-owned-XXXXXX";
    int fd = mkstemp(name); CHECK(fd >= 0);
    CHECK(unlink(name) == 0);
    size_t n = strlen(seed);
    CHECK(write(fd, seed, n) == (ssize_t)n);
    CHECK(lseek(fd, 0, SEEK_SET) == 0);
    return fd;
}

static void observe(int fd, const char *expect) {
    char b[16]; size_t n = strlen(expect);
    CHECK(n < sizeof b);
    CHECK(pread(fd, b, sizeof b, 0) == (ssize_t)n && memcmp(b, expect, n) == 0);
}

static int absent(int fd) {
    int r = fcntl(fd, F_GETFD); int e = errno;
    return r == -1 && e == EBADF;
}

static void reuse_gap(void) {
    int a = fresh("old");
    observe(a, "old");
    CHECK(close(a) == 0);
    CHECK(absent(a));
    char x = '?';
    CHECK(read(a, &x, 1) == -1 && errno == EBADF && x == '?');
    int b = fresh("new");
    CHECK(b == a);
    observe(b, "new");
    CHECK(close(b) == 0);
    puts("PASS gap: released slot is invalid, then reused for a new file");
}

static void lease(void) {
    int a = fresh("old");
    int held = fcntl(a, F_DUPFD_CLOEXEC, 0);
    CHECK(held >= 0 && held != a);
    int flags = fcntl(held, F_GETFD); CHECK(flags >= 0 && (flags & FD_CLOEXEC));
    CHECK(close(a) == 0);
    int b = fresh("new"); CHECK(b == a);
    observe(held, "old");
    observe(b, "new");
    CHECK(close(held) == 0);
    observe(b, "new");
    CHECK(close(b) == 0);
    puts("PASS lease: independently owned duplicate holds the old file across slot reuse");
}

struct owner { int fd; unsigned long long generation; };
struct ticket { int fd; unsigned long long generation; };

static void install(struct owner *o, int fd) {
    CHECK(o->fd == -1 && fd >= 0 && o->generation != ULLONG_MAX);
    ++o->generation;
    o->fd = fd;
}

static int retire(struct owner *o) {
    int fd = o->fd;
    o->fd = -1;
    if (fd == -1) return 0;
    return close(fd);
}

static struct ticket ticket_of(const struct owner *o) {
    CHECK(o->fd >= 0);
    return (struct ticket){o->fd, o->generation};
}

/* Teaching model: every operation on the single owner is serialized. */
static int act(const struct owner *o, struct ticket t, char mark) {
    if (o->fd < 0 || t.fd != o->fd || t.generation != o->generation) return 0;
    CHECK(pwrite(o->fd, &mark, 1, 0) == 1);
    return 1;
}

static void generations(void) {
    struct owner o = {-1, 0};
    install(&o, fresh("old")); struct ticket stale = ticket_of(&o);
    CHECK(retire(&o) == 0 && o.fd == -1);
    CHECK(act(&o, stale, 'X') == 0 && retire(&o) == 0);
    install(&o, fresh("new")); struct ticket current = ticket_of(&o);
    CHECK(current.fd == stale.fd && current.generation != stale.generation);
    CHECK(act(&o, stale, 'X') == 0);
    observe(o.fd, "new");
    CHECK(act(&o, current, 'Y') == 1);
    observe(o.fd, "Yew");
    CHECK(retire(&o) == 0 && retire(&o) == 0);
    puts("PASS generation: stale work rejected before I/O, current work accepted, owner retires once");
}

static void replacement(void) {
    int target = fresh("old");
    int held = dup(target); CHECK(held >= 0);
    int source = fresh("new"); CHECK(source != target && source != held);
    CHECK(dup2(source, target) == target);
    observe(target, "new");
    observe(held, "old");
    CHECK(lseek(target, 1, SEEK_SET) == 1 && lseek(source, 0, SEEK_CUR) == 1);
    CHECK(close(target) == 0 && close(source) == 0 && close(held) == 0);
    puts("PASS replacement: known target slot redirected atomically; old alias untouched");
}

static void bad_stale_callback(void) {
    int old = fresh("old");
    int cached = old;
    CHECK(close(old) == 0);
    old = -1; CHECK(old == -1);
    int now = fresh("new"); CHECK(now == cached);
    CHECK(pwrite(cached, "X", 1, 0) == 1);
    observe(now, "Xew");
    CHECK(close(now) == 0);
    fputs("EXPECTED_BAD stale-callback: old integer wrote into the replacement temporary file\n", stderr);
    exit(51);
}

static void bad_validity_probe(void) {
    int old = fresh("A");
    int status = fcntl(old, F_GETFL); CHECK(status >= 0);
    CHECK(fcntl(old, F_GETFD) >= 0);
    CHECK(close(old) == 0);
    int now = fresh("B"); CHECK(now == old);
    CHECK(fcntl(old, F_GETFD) >= 0 && fcntl(old, F_GETFL) == status);
    char b = '?'; CHECK(read(old, &b, 1) == 1 && b == 'B');
    CHECK(close(now) == 0);
    fputs("EXPECTED_BAD validity-probe: same valid slot and mode did not identify original file\n", stderr);
    exit(52);
}

static int simulated_late_error(int fd) {
    /* Close is real and successful; only the error report is injected. */
    CHECK(close(fd) == 0);
    errno = EIO;
    return -1;
}

static void bad_close_retry(void) {
    int old = fresh("old");
    CHECK(simulated_late_error(old) == -1 && errno == EIO);
    CHECK(absent(old));
    int now = fresh("new"); CHECK(now == old);
    observe(now, "new");
    CHECK(close(old) == 0);
    CHECK(absent(now));
    fputs("EXPECTED_BAD close-retry: simulated late error then retry closed a different file\n", stderr);
    exit(53);
}

int main(int argc, char **argv) {
    if (argc == 1) { reuse_gap(); lease(); generations(); replacement(); return 0; }
    if (argc == 2 && strcmp(argv[1], "bad-stale-callback") == 0) bad_stale_callback();
    else if (argc == 2 && strcmp(argv[1], "bad-validity-probe") == 0) bad_validity_probe();
    else if (argc == 2 && strcmp(argv[1], "bad-close-retry") == 0) bad_close_retry();
    else {
        fputs("usage: reuse [bad-stale-callback|bad-validity-probe|bad-close-retry]\n", stderr);
        return 2;
    }
    return 0;
}
