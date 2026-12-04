#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

static FILE *fixture(const char *text) {
    FILE *f = tmpfile(); CHECK(f != NULL);
    int fd = fileno(f); CHECK(fd >= 0);
    size_t len = strlen(text);
    CHECK(write(fd, text, len) == (ssize_t)len);
    CHECK(lseek(fd, 0, SEEK_SET) == 0);
    return f;
}

static off_t tell(int fd) { return lseek(fd, 0, SEEK_CUR); }

static void observe(int fd, const char *want) {
    char b[32]; size_t len = strlen(want);
    CHECK(len < sizeof b);
    CHECK(pread(fd, b, len, 0) == (ssize_t)len && memcmp(b, want, len) == 0);
    CHECK(pread(fd, b, 1, (off_t)len) == 0);
}

static void cursors(void) {
    char path[] = "/tmp/la006-cursors-XXXXXX";
    int a = mkstemp(path); CHECK(a >= 0);
    int b = open(path, O_RDWR);
    int removed = unlink(path); CHECK(removed == 0 && b >= 0);
    int d = dup(a); CHECK(d >= 0);
    CHECK(write(a, "0123456789", 10) == 10);
    CHECK(lseek(a, 2, SEEK_SET) == 2 && tell(d) == 2 && tell(b) == 0);
    char x[3] = "??";
    CHECK(pread(d, x, 2, 7) == 2 && memcmp(x, "78", 2) == 0);
    CHECK(tell(a) == 2 && tell(d) == 2 && tell(b) == 0);
    CHECK(read(a, x, 1) == 1 && x[0] == '2' && tell(d) == 3);
    CHECK(pwrite(d, "UV", 2, 5) == 2 && tell(a) == 3 && tell(d) == 3);
    observe(b, "01234UV789");
    CHECK(read(b, x, 1) == 1 && x[0] == '0' && tell(a) == 3 && tell(b) == 1);
    CHECK(read(d, x, 1) == 1 && x[0] == '3' && tell(a) == 4);
    CHECK(close(d) == 0 && close(b) == 0 && close(a) == 0);
    puts("PASS cursors: dup shares, independent open isolates, positional I/O preserves both");
}

static void bounds_and_extension(void) {
    FILE *f = fixture("ABC"); int fd = fileno(f);
    CHECK(lseek(fd, 1, SEEK_SET) == 1);
    char b[9]; memset(b, '?', sizeof b);
    CHECK(pread(fd, b, 3, 2) == 1 && b[0] == 'C' && b[1] == '?');
    CHECK(pread(fd, b, 1, 3) == 0 && tell(fd) == 1);
    CHECK(pwrite(fd, "K", 1, 7) == 1 && tell(fd) == 1);
    struct stat st; CHECK(fstat(fd, &st) == 0 && st.st_size == 8);
    const char expected[] = {'A','B','C',0,0,0,0,'K'};
    CHECK(pread(fd, b, sizeof b, 0) == (ssize_t)sizeof expected &&
          memcmp(b, expected, sizeof expected) == 0 && b[8] == '?');
    CHECK(tell(fd) == 1 && fclose(f) == 0);
    puts("PASS boundaries: short read, EOF, extension and logically zero gap");
}

enum status { COMPLETE, EARLY_END, STOPPED, NO_PROGRESS, RANGE };
struct result { enum status status; size_t done; int error; };
typedef ssize_t (*step)(void *, char *, size_t, off_t);

static struct result all(step apply, void *ctx, char *buf, size_t n,
                         off_t at, int reading) {
    enum { LIMIT = 64 };
    if (at < 0 || at > LIMIT || n > (size_t)(LIMIT - at))
        return (struct result){RANGE, 0, 0};
    size_t i = 0;
    while (i < n) {
        ssize_t r = apply(ctx, buf + i, n - i, at + (off_t)i);
        int e = errno;
        if (r > 0 && (size_t)r <= n - i) i += (size_t)r;
        else if (r > 0) return (struct result){STOPPED, i, EIO};
        else if (r == 0) return (struct result){reading ? EARLY_END : NO_PROGRESS, i, 0};
        else if (e != EINTR) return (struct result){STOPPED, i, e};
    }
    return (struct result){COMPLETE, i, 0};
}

struct injected { int fd; unsigned call; int fault; };
static ssize_t capped(void *opaque, char *p, size_t n, off_t o) {
    struct injected *s = opaque;
    if (++s->call == 2 && s->fault) {
        if (s->fault == 1) { errno = EINTR; return -1; }
        if (s->fault == 2) { errno = ENOSPC; return -1; }
        return 0;
    }
    return pwrite(s->fd, p, n < 2 ? n : 2, o);
}

static ssize_t actual_read(void *opaque, char *p, size_t n, off_t o) {
    return pread(*(int *)opaque, p, n, o);
}

static void progress(void) {
    FILE *f = fixture("abcdefgh"); int fd = fileno(f);
    CHECK(lseek(fd, 7, SEEK_SET) == 7);
    char data[] = "WXYZK";
    struct injected io = {fd, 0, 1};
    struct result r = all(capped, &io, data, 5, 1, 0);
    CHECK(r.status == COMPLETE && r.done == 5 && io.call == 4 && tell(fd) == 7);
    observe(fd, "aWXYZKgh");
    io = (struct injected){fd, 0, 2};
    r = all(capped, &io, data, 5, 0, 0);
    CHECK(r.status == STOPPED && r.done == 2 && r.error == ENOSPC);
    observe(fd, "WXXYZKgh");
    io = (struct injected){fd, 0, 3};
    r = all(capped, &io, data, 5, 2, 0);
    CHECK(r.status == NO_PROGRESS && r.done == 2);
    observe(fd, "WXWXZKgh");
    char got[4] = "???";
    r = all(actual_read, &fd, got, 3, 7, 1);
    CHECK(r.status == EARLY_END && r.done == 1 && got[0] == 'h' && got[1] == '?');
    r = all(capped, &io, data, 0, 63, 0);
    CHECK(r.status == COMPLETE && r.done == 0 && io.call == 2);
    r = all(capped, &io, data, 5, 63, 0);
    CHECK(r.status == RANGE && r.done == 0 && io.call == 2 && tell(fd) == 7);
    CHECK(fclose(f) == 0);
    puts("PASS progress: capped writes; injected EINTR, ENOSPC, zero; real short read");
}

static void unseekable(void) {
    int p[2]; CHECK(pipe(p) == 0);
    CHECK(write(p[1], "P", 1) == 1);
    char c = '?';
    errno = 0; CHECK(pread(p[0], &c, 1, 0) == -1 && errno == ESPIPE && c == '?');
    errno = 0; CHECK(pwrite(p[1], "Z", 1, 0) == -1 && errno == ESPIPE);
    CHECK(close(p[1]) == 0);
    CHECK(read(p[0], &c, 1) == 1 && c == 'P' && read(p[0], &c, 1) == 0);
    CHECK(close(p[0]) == 0);
    puts("PASS pipe: positional operations fail with ESPIPE and do not move data");
}

static void bad_seek_read(void) {
    FILE *f = fixture("0123456789"); int a = fileno(f);
    int b = dup(a); CHECK(b >= 0);
    char c = '?';
    CHECK(lseek(a, 2, SEEK_SET) == 2);
    CHECK(lseek(b, 6, SEEK_SET) == 6);
    CHECK(read(a, &c, 1) == 1 && c == '6' && tell(a) == 7);
    CHECK(pread(a, &c, 1, 2) == 1 && c == '2' && tell(b) == 7);
    CHECK(close(b) == 0 && fclose(f) == 0);
    fputs("EXPECTED_BAD seek-read: first reader got offset 6, not offset 2\n", stderr);
    exit(31);
}

static void bad_append(void) {
    char path[] = "/tmp/la006-append-XXXXXX";
    int src = mkstemp(path); CHECK(src >= 0);
    int app = open(path, O_RDWR | O_APPEND);
    int removed = unlink(path); CHECK(removed == 0 && app >= 0);
    CHECK(write(src, "ABCD", 4) == 4);
    CHECK(lseek(app, 1, SEEK_SET) == 1);
    int d = dup(app); CHECK(d >= 0);
    int flags = fcntl(d, F_GETFL); CHECK(flags >= 0 && (flags & O_APPEND));
    CHECK(pwrite(d, "X", 1, 1) == 1 && tell(d) == 1 && tell(app) == 1);
    observe(src, "ABCDX");
    CHECK(close(d) == 0 && close(app) == 0 && close(src) == 0);
    fputs("EXPECTED_BAD append: Linux appended X, did not overwrite offset 1\n", stderr);
    exit(32);
}

static void bad_overlap(void) {
    FILE *f = fixture("abcdefgh"); int a = fileno(f);
    int b = dup(a); CHECK(b >= 0);
    CHECK(lseek(a, 7, SEEK_SET) == 7);
    CHECK(pwrite(a, "1234", 4, 2) == 4 && tell(b) == 7);
    CHECK(pwrite(b, "ZZ", 2, 3) == 2 && tell(a) == 7);
    observe(a, "ab1ZZ4gh");
    CHECK(close(b) == 0 && fclose(f) == 0);
    fputs("EXPECTED_BAD overlap: isolated offsets did not preserve overlapping payload\n", stderr);
    exit(33);
}

int main(int argc, char **argv) {
    if (argc == 1) { cursors(); bounds_and_extension(); progress(); unseekable(); return 0; }
    if (argc == 2 && strcmp(argv[1], "bad-seek-read") == 0) bad_seek_read();
    else if (argc == 2 && strcmp(argv[1], "bad-append") == 0) bad_append();
    else if (argc == 2 && strcmp(argv[1], "bad-overlap") == 0) bad_overlap();
    else { fputs("usage: positioned [bad-seek-read|bad-append|bad-overlap]\n", stderr); return 2; }
    return 0;
}
