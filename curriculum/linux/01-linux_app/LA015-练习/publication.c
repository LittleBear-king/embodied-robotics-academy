#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

struct house { int dir; char name[48]; };

static struct house house(void) {
    struct house h = {.dir=-1, .name="/tmp/la015-owned-XXXXXX"};
    CHECK(mkdtemp(h.name) != NULL);
    h.dir = open(h.name, O_RDONLY | O_DIRECTORY | O_CLOEXEC); CHECK(h.dir >= 0);
    return h;
}
static void house_end(struct house h) {
    CHECK(close(h.dir) == 0 && rmdir(h.name) == 0);
}

static void put(int dir, const char *name, const char *text) {
    int fd = openat(dir, name, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    CHECK(fd >= 0);
    size_t n = strlen(text);
    CHECK(write(fd, text, n) == (ssize_t)n);
    CHECK(close(fd) == 0);
}
static int get(int dir, const char *name) {
    int fd = openat(dir, name, O_RDONLY | O_CLOEXEC); CHECK(fd >= 0); return fd;
}

static size_t read_small(int fd, char *data, size_t cap) {
    size_t i = 0;
    while (i < cap) {
        ssize_t n = pread(fd, data + i, cap - i, (off_t)i);
        int e = errno;
        if (n == -1 && e == EINTR) continue;
        CHECK(n >= 0);
        if (n == 0) break;
        i += (size_t)n;
    }
    return i;
}
static void expect(int fd, const char *text) {
    char b[24]; size_t n = strlen(text);
    CHECK(n < sizeof b && read_small(fd, b, sizeof b) == n && !memcmp(b, text, n));
}
static void named(int dir, const char *name, const char *text) {
    int fd = get(dir, name); expect(fd, text); CHECK(close(fd) == 0);
}
static int gone(int dir, const char *name) {
    struct stat st; int rc = fstatat(dir, name, &st, 0); int e = errno;
    return rc == -1 && e == ENOENT;
}

static void old_and_new(void) {
    struct house h = house();
    put(h.dir, "live", "old-complete\n");
    put(h.dir, "next", "new-complete\n");
    int old = get(h.dir, "live"), next = get(h.dir, "next");
    struct stat a,b,c;
    CHECK(fstat(old, &a) == 0 && fstat(next, &b) == 0);
    CHECK(a.st_dev == b.st_dev && a.st_ino != b.st_ino);
    CHECK(renameat(h.dir, "next", h.dir, "live") == 0);
    CHECK(gone(h.dir, "next"));
    int now = get(h.dir, "live"); CHECK(fstat(now, &c) == 0);
    CHECK(c.st_dev == b.st_dev && c.st_ino == b.st_ino);
    expect(old, "old-complete\n"); expect(next, "new-complete\n"); expect(now, "new-complete\n");
    CHECK(close(now) == 0 && close(next) == 0 && close(old) == 0);
    CHECK(unlinkat(h.dir, "live", 0) == 0);
    house_end(h);
    puts("PASS binding: prior descriptor sees old object; a new open sees replacement");
}

static void dir_boundary(void) {
    struct house h = house();
    CHECK(mkdirat(h.dir, "A", 0700) == 0 && mkdirat(h.dir, "B", 0700) == 0);
    int a = openat(h.dir, "A", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    int b = openat(h.dir, "B", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    CHECK(a >= 0 && b >= 0);
    struct stat sa,sb;
    CHECK(fstat(a, &sa) == 0 && fstat(b, &sb) == 0 &&
          sa.st_dev == sb.st_dev && sa.st_ino != sb.st_ino);
    put(a, "live", "A-live"); put(b, "live", "B-live"); put(a, "next", "B-new");
    int old_b = get(b, "live");
    CHECK(renameat(a, "next", b, "live") == 0 && gone(a, "next"));
    named(a, "live", "A-live"); named(b, "live", "B-new"); expect(old_b, "B-live");
    CHECK(close(old_b) == 0);
    CHECK(unlinkat(a, "live", 0) == 0 && unlinkat(b, "live", 0) == 0);
    CHECK(close(a) == 0 && close(b) == 0);
    CHECK(unlinkat(h.dir, "A", AT_REMOVEDIR) == 0 && unlinkat(h.dir, "B", AT_REMOVEDIR) == 0);
    house_end(h);
    puts("PASS directory: two equal basenames stayed distinct; same-mount cross-directory replacement");
}

struct job { int dir; pthread_barrier_t *start; unsigned checks; };
static void gate(pthread_barrier_t *b) {
    int r = pthread_barrier_wait(b);
    CHECK(r == 0 || r == PTHREAD_BARRIER_SERIAL_THREAD);
}
static void *watch(void *opaque) {
    struct job *j = opaque;
    gate(j->start);
    for (unsigned i = 0; i < 128; ++i) {
        int fd = get(j->dir, "live");
        char text[24]; size_t n = read_small(fd, text, sizeof text);
        CHECK(n == 8 && (!memcmp(text,"A-stage\n",8) || !memcmp(text,"B-stage\n",8)));
        CHECK(close(fd) == 0);
        ++j->checks;
    }
    return NULL;
}
static void visibility(void) {
    struct house h = house();
    put(h.dir, "live", "A-stage\n");
    named(h.dir, "live", "A-stage\n");
    pthread_barrier_t barrier;
    CHECK(pthread_barrier_init(&barrier, NULL, 2) == 0);
    struct job j = {h.dir, &barrier, 0};
    pthread_t reader;
    CHECK(pthread_create(&reader, NULL, watch, &j) == 0);
    gate(&barrier);
    for (unsigned i = 0; i < 31; ++i) {
        put(h.dir, "next", i % 2 == 0 ? "B-stage\n" : "A-stage\n");
        CHECK(renameat(h.dir, "next", h.dir, "live") == 0);
    }
    CHECK(pthread_join(reader, NULL) == 0 && j.checks == 128);
    CHECK(pthread_barrier_destroy(&barrier) == 0);
    named(h.dir, "live", "B-stage\n");
    CHECK(unlinkat(h.dir, "live", 0) == 0);
    house_end(h);
    puts("PASS visibility: 128 known-name opens saw only complete allowed versions; no schedule required");
}

static void unlink_first(void) {
    struct house h = house();
    put(h.dir, "live", "old"); put(h.dir, "next", "new");
    CHECK(unlinkat(h.dir, "live", 0) == 0);
    CHECK(openat(h.dir, "live", O_RDONLY | O_CLOEXEC) == -1 && errno == ENOENT);
    named(h.dir, "next", "new");
    CHECK(renameat(h.dir, "next", h.dir, "live") == 0);
    named(h.dir, "live", "new");
    CHECK(unlinkat(h.dir, "live", 0) == 0);
    house_end(h);
    fputs("EXPECTED_BAD unlink-first: normal reader saw a real name gap\n", stderr);
    exit(121);
}
static void in_place(void) {
    struct house h = house();
    put(h.dir, "live", "old-full");
    int old = get(h.dir, "live");
    int edit = openat(h.dir, "live", O_WRONLY | O_TRUNC | O_CLOEXEC); CHECK(edit >= 0);
    named(h.dir, "live", "");
    CHECK(write(edit, "new-", 4) == 4); expect(old, "new-"); named(h.dir, "live", "new-");
    CHECK(write(edit, "full", 4) == 4 && close(edit) == 0);
    expect(old, "new-full"); CHECK(close(old) == 0);
    CHECK(unlinkat(h.dir, "live", 0) == 0);
    house_end(h);
    fputs("EXPECTED_BAD in-place: name remained, but existing and new readers saw a prefix\n", stderr);
    exit(122);
}
static void two_names(void) {
    struct house h = house();
    put(h.dir, "left", "old-left"); put(h.dir, "right", "old-right");
    put(h.dir, "next-left", "new-left"); put(h.dir, "next-right", "new-right");
    CHECK(renameat(h.dir, "next-left", h.dir, "left") == 0);
    named(h.dir, "left", "new-left"); named(h.dir, "right", "old-right");
    CHECK(renameat(h.dir, "next-right", h.dir, "right") == 0);
    named(h.dir, "left", "new-left"); named(h.dir, "right", "new-right");
    CHECK(unlinkat(h.dir, "left", 0) == 0 && unlinkat(h.dir, "right", 0) == 0);
    house_end(h);
    fputs("EXPECTED_BAD two-names: individual replacement did not publish a pair together\n", stderr);
    exit(123);
}

int main(int argc, char **argv) {
    if (argc == 1) { old_and_new(); dir_boundary(); visibility(); return 0; }
    if (argc == 2 && !strcmp(argv[1], "bad-unlink-first")) unlink_first();
    else if (argc == 2 && !strcmp(argv[1], "bad-in-place")) in_place();
    else if (argc == 2 && !strcmp(argv[1], "bad-two-names")) two_names();
    else {
        fputs("usage: publication [bad-unlink-first|bad-in-place|bad-two-names]\n", stderr);
        return 2;
    }
    return 0;
}
