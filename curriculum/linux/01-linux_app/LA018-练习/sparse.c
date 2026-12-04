#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

enum { FAR = 32768, LOGICAL = 65536, CHUNK = 4096 };

static int file(void) {
    char path[] = "/tmp/la018-owned-XXXXXX";
    int fd = mkstemp(path); CHECK(fd >= 0 && unlink(path) == 0);
    return fd;
}
static struct stat stats(int fd) {
    struct stat s; CHECK(fstat(fd, &s) == 0 && s.st_size >= 0 && s.st_blocks >= 0);
    return s;
}
static void block_view(const char *name, struct stat s) {
    uintmax_t b = (uintmax_t)s.st_blocks;
    CHECK(b <= UINTMAX_MAX / 512);
    printf("OBSERVE %s logical=%" PRIdMAX " st_blocks=%" PRIuMAX
           " linux_accounted_bytes=%" PRIuMAX "\n", name, (intmax_t)s.st_size, b, b * 512);
}
static size_t take(int fd, unsigned char *b, size_t n, off_t at) {
    size_t done = 0;
    while (done < n) {
        ssize_t k = pread(fd, b + done, n - done, at + (off_t)done);
        int e = errno;
        if (k == -1 && e == EINTR) continue;
        CHECK(k >= 0);
        if (k == 0) break;
        done += (size_t)k;
    }
    return done;
}
static void zero_bytes(int fd, off_t at, size_t n) {
    unsigned char b[CHUNK]; CHECK(n <= sizeof b && take(fd, b, n, at) == n);
    for (size_t i = 0; i < n; ++i) CHECK(b[i] == 0);
}
static void mark(int fd, off_t at, unsigned char want) {
    unsigned char c = '?'; CHECK(take(fd, &c, 1, at) == 1 && c == want);
}
static void no_byte(int fd, off_t at) {
    unsigned char c = '?'; CHECK(take(fd, &c, 1, at) == 0 && c == '?');
}
static void write_zero_file(int fd) {
    unsigned char b[CHUNK] = {0};
    for (size_t p = 0; p < LOGICAL;) {
        size_t k = LOGICAL - p < sizeof b ? LOGICAL - p : sizeof b;
        ssize_t w = write(fd, b, k); int e = errno;
        if (w == -1 && e == EINTR) continue;
        CHECK(w > 0 && (size_t)w <= k);
        p += (size_t)w;
    }
}
static void extent_view(int fd, const char *name, int kind, const char *kname) {
    off_t p = lseek(fd, 0, kind); int e = errno;
    if (p == -1)
        printf("OBSERVE %s %s from 0 unavailable or no result (errno=%d)\n", name, kname, e);
    else {
        CHECK(p >= 0 && p <= stats(fd).st_size);
        printf("OBSERVE %s %s from 0 -> %" PRIdMAX " (filesystem classification)\n",
               name, kname, (intmax_t)p);
    }
}

static void extended(void) {
    int fd = file();
    CHECK(lseek(fd, FAR, SEEK_SET) == FAR && stats(fd).st_size == 0);
    no_byte(fd, FAR);
    CHECK(write(fd, "K", 1) == 1 && stats(fd).st_size == FAR + 1);
    zero_bytes(fd, 0, CHUNK); zero_bytes(fd, FAR - 2, 2);
    mark(fd, FAR, 'K'); no_byte(fd, FAR + 1);
    block_view("far-write", stats(fd));
    CHECK(close(fd) == 0);
    puts("PASS extension: seeking did not extend; one far write did, with logical zeros before K");
}

static void forms(int bad) {
    int implicit = file(), written = file();
    CHECK(ftruncate(implicit, LOGICAL) == 0 && lseek(implicit, 0, SEEK_CUR) == 0);
    write_zero_file(written);
    CHECK(fsync(implicit) == 0 && fsync(written) == 0);
    struct stat a = stats(implicit), b = stats(written);
    CHECK(a.st_size == LOGICAL && b.st_size == LOGICAL);
    for (off_t p = 0; p < LOGICAL; p += CHUNK) {
        zero_bytes(implicit, p, CHUNK); zero_bytes(written, p, CHUNK);
    }
    no_byte(implicit, LOGICAL); no_byte(written, LOGICAL);
    block_view("ftruncate-form", a); block_view("explicit-zero-form", b);
    extent_view(implicit, "ftruncate-form", SEEK_DATA, "SEEK_DATA");
    extent_view(implicit, "ftruncate-form", SEEK_HOLE, "SEEK_HOLE");
    extent_view(written, "explicit-zero-form", SEEK_DATA, "SEEK_DATA");
    extent_view(written, "explicit-zero-form", SEEK_HOLE, "SEEK_HOLE");
    CHECK(close(implicit) == 0 && close(written) == 0);
    if (bad) {
        fprintf(stderr, "EXPECTED_BAD 153: identical zero bytes had distinct construction histories; "
                        "block reports here %s\n", a.st_blocks == b.st_blocks ? "equal" : "different");
        exit(153);
    }
    puts("PASS forms: identical complete bytes and length; allocation reports not hard-coded");
}

static void regrow(void) {
    int fd = file();
    CHECK(pwrite(fd, "A", 1, 0) == 1 && pwrite(fd, "Z", 1, FAR) == 1);
    CHECK(lseek(fd, 3, SEEK_SET) == 3);
    CHECK(ftruncate(fd, 1) == 0 && stats(fd).st_size == 1);
    no_byte(fd, FAR);
    CHECK(ftruncate(fd, FAR + 1) == 0 && stats(fd).st_size == FAR + 1);
    CHECK(lseek(fd, 0, SEEK_CUR) == 3);
    mark(fd, 0, 'A'); zero_bytes(fd, FAR, 1);
    CHECK(close(fd) == 0);
    puts("PASS regrow: removed former tail did not return when logical length grew");
}

static void bad_position(void) {
    int fd = file();
    CHECK(lseek(fd, FAR, SEEK_SET) == FAR && stats(fd).st_size == 0);
    no_byte(fd, 0); no_byte(fd, FAR);
    CHECK(close(fd) == 0);
    fputs("EXPECTED_BAD 151: a seek alone did not add bytes to the file\n", stderr);
    exit(151);
}
static void bad_eof(void) {
    int fd = file(); CHECK(pwrite(fd, "Z", 1, FAR) == 1);
    zero_bytes(fd, FAR - 4, 4); mark(fd, FAR, 'Z'); no_byte(fd, FAR + 1);
    CHECK(close(fd) == 0);
    fputs("EXPECTED_BAD 152: four zero-valued bytes were not a zero-byte EOF return\n", stderr);
    exit(152);
}
static void bad_tail_copy(void) {
    int src = file(), dst = file();
    CHECK(ftruncate(src, LOGICAL) == 0 && pwrite(src, "A", 1, 0) == 1);
    unsigned char c = '?';
    CHECK(take(src, &c, 1, 0) == 1 && c == 'A' && write(dst, &c, 1) == 1);
    CHECK(lseek(dst, LOGICAL, SEEK_SET) == LOGICAL);
    CHECK(stats(src).st_size == LOGICAL && stats(dst).st_size == 1);
    zero_bytes(src, LOGICAL - 1, 1); no_byte(dst, LOGICAL - 1);
    CHECK(ftruncate(dst, LOGICAL) == 0 && stats(dst).st_size == LOGICAL);
    mark(dst, 0, 'A'); zero_bytes(dst, LOGICAL - 1, 1);
    CHECK(close(dst) == 0 && close(src) == 0);
    fputs("EXPECTED_BAD 154: skipping trailing zeros needed an explicit logical length\n", stderr);
    exit(154);
}

int main(int argc, char **argv) {
    if (argc == 1) { extended(); forms(0); regrow(); return 0; }
    if (argc == 2 && !strcmp(argv[1], "bad-position")) bad_position();
    else if (argc == 2 && !strcmp(argv[1], "bad-eof")) bad_eof();
    else if (argc == 2 && !strcmp(argv[1], "bad-zero-origin")) forms(1);
    else if (argc == 2 && !strcmp(argv[1], "bad-tail-copy")) bad_tail_copy();
    else {
        fputs("usage: sparse [bad-position|bad-eof|bad-zero-origin|bad-tail-copy]\n", stderr);
        return 2;
    }
    return 0;
}
