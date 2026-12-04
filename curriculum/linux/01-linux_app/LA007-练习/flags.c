#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

static int fl(int fd) {
    int f = fcntl(fd, F_GETFL); CHECK(f >= 0); return f;
}
static int df(int fd) {
    int f = fcntl(fd, F_GETFD); CHECK(f >= 0); return f;
}

static void readback(int fd, const char *want) {
    char data[16]; size_t n = strlen(want);
    CHECK(n < sizeof data);
    CHECK(pread(fd, data, sizeof data, 0) == (ssize_t)n);
    CHECK(memcmp(data, want, n) == 0);
}

static FILE *fixture(void) {
    FILE *f = tmpfile(); CHECK(f != NULL);
    CHECK(write(fileno(f), "ABC", 3) == 3);
    CHECK(lseek(fileno(f), 0, SEEK_SET) == 0);
    return f;
}

static void modes(void) {
    char path[] = "/tmp/la007-modes-XXXXXX";
    int rw = mkstemp(path); CHECK(rw >= 0);
    int ro = open(path, O_RDONLY | O_NONBLOCK);
    int wo = open(path, O_WRONLY);
    int removed = unlink(path); CHECK(removed == 0 && ro >= 0 && wo >= 0);
    CHECK((fl(rw) & O_ACCMODE) == O_RDWR);
    CHECK((fl(ro) & O_ACCMODE) == O_RDONLY && (fl(ro) & O_NONBLOCK));
    CHECK((fl(wo) & O_ACCMODE) == O_WRONLY);
    CHECK(write(rw, "AB", 2) == 2);
    char x = '?';
    CHECK(pread(rw, &x, 1, 0) == 1 && x == 'A');
    CHECK(read(ro, &x, 1) == 1 && x == 'A');
    CHECK(write(ro, "Z", 1) == -1 && errno == EBADF);
    CHECK(read(wo, &x, 1) == -1 && errno == EBADF);
    CHECK(write(wo, "C", 1) == 1);
    readback(ro, "CB");
    CHECK(close(wo) == 0 && close(ro) == 0 && close(rw) == 0);
    puts("PASS modes: masked readonly/writeonly/readwrite and actual direction checks");
}

static void scopes(void) {
    int p[2]; CHECK(pipe(p) == 0);
    int d = dup(p[0]); CHECK(d >= 0);
    CHECK(!(fl(p[0]) & O_NONBLOCK) && !(fl(d) & O_NONBLOCK));
    CHECK(!(df(p[0]) & FD_CLOEXEC) && !(df(d) & FD_CLOEXEC));
    CHECK(fcntl(d, F_SETFD, df(d) | FD_CLOEXEC) == 0);
    CHECK((df(d) & FD_CLOEXEC) && !(df(p[0]) & FD_CLOEXEC));
    CHECK(!(fl(d) & O_NONBLOCK) && !(fl(p[0]) & O_NONBLOCK));
    int again = dup(d); CHECK(again >= 0 && !(df(again) & FD_CLOEXEC));
    CHECK(fcntl(d, F_SETFL, fl(d) | O_NONBLOCK) == 0);
    CHECK((fl(p[0]) & O_NONBLOCK) && (fl(d) & O_NONBLOCK) &&
          (fl(again) & O_NONBLOCK) && !(fl(p[1]) & O_NONBLOCK));
    CHECK((df(d) & FD_CLOEXEC) && !(df(again) & FD_CLOEXEC));
    char x = '?';
    CHECK(read(p[0], &x, 1) == -1 && (errno == EAGAIN || errno == EWOULDBLOCK));
    CHECK(write(p[1], "P", 1) == 1);
    CHECK(read(again, &x, 1) == 1 && x == 'P');
    CHECK(close(again) == 0 && close(d) == 0 && close(p[1]) == 0 && close(p[0]) == 0);
    puts("PASS scopes: status flags shared by aliases, FD_CLOEXEC per descriptor");
}

static void independent(void) {
    char path[] = "/tmp/la007-independent-XXXXXX";
    int init = mkstemp(path); CHECK(init >= 0);
    int n = open(path, O_RDWR | O_CLOEXEC);
    int a = open(path, O_RDWR | O_APPEND);
    int removed = unlink(path); CHECK(removed == 0 && n >= 0 && a >= 0);
    CHECK((df(n) & FD_CLOEXEC) && !(df(a) & FD_CLOEXEC));
    CHECK(!(fl(n) & (O_CLOEXEC | O_APPEND)) && (fl(a) & O_APPEND));
    CHECK(write(init, "ABC", 3) == 3);
    CHECK(lseek(a, 0, SEEK_SET) == 0 && write(a, "X", 1) == 1);
    CHECK(lseek(n, 0, SEEK_CUR) == 0 && write(n, "Y", 1) == 1);
    readback(init, "YBCX");
    CHECK(close(a) == 0 && close(n) == 0 && close(init) == 0);
    puts("PASS independent: separate opens keep their own status; O_CLOEXEC sets descriptor bit");
}

static void preserve(void) {
    FILE *f = fixture(); int fd = fileno(f);
    CHECK(fcntl(fd, F_SETFL, fl(fd) | O_APPEND) == 0);
    CHECK(fcntl(fd, F_SETFL, fl(fd) | O_NONBLOCK) == 0);
    CHECK((fl(fd) & (O_APPEND | O_NONBLOCK)) == (O_APPEND | O_NONBLOCK));
    CHECK(lseek(fd, 0, SEEK_SET) == 0 && write(fd, "X", 1) == 1);
    readback(fd, "ABCX");
    CHECK(fcntl(fd, F_SETFL, fl(fd) & ~O_APPEND) == 0);
    CHECK(!(fl(fd) & O_APPEND) && (fl(fd) & O_NONBLOCK));
    CHECK(lseek(fd, 0, SEEK_SET) == 0 && write(fd, "Y", 1) == 1);
    readback(fd, "YBCX");
    CHECK(fclose(f) == 0);
    puts("PASS preserve: targeted flag updates keep unrelated state and verified bytes");
}

static void bad_upgrade(void) {
    char path[] = "/tmp/la007-upgrade-XXXXXX";
    int init = mkstemp(path); CHECK(init >= 0);
    int ro = open(path, O_RDONLY);
    int removed = unlink(path); CHECK(removed == 0 && ro >= 0);
    CHECK(write(init, "A", 1) == 1);
    CHECK(fcntl(ro, F_SETFL, fl(ro) | O_NONBLOCK | O_RDWR) == 0);
    CHECK((fl(ro) & O_ACCMODE) == O_RDONLY && (fl(ro) & O_NONBLOCK));
    CHECK(write(ro, "X", 1) == -1 && errno == EBADF);
    readback(init, "A");
    CHECK(close(ro) == 0 && close(init) == 0);
    fputs("EXPECTED_BAD upgrade: accepted flag update did not change access mode\n", stderr);
    exit(41);
}

static void bad_replace(void) {
    FILE *f = fixture(); int fd = fileno(f);
    CHECK(fcntl(fd, F_SETFL, fl(fd) | O_APPEND) == 0 && (fl(fd) & O_APPEND));
    CHECK(fcntl(fd, F_SETFL, O_NONBLOCK) == 0);
    CHECK((fl(fd) & O_NONBLOCK) && !(fl(fd) & O_APPEND));
    CHECK(write(fd, "X", 1) == 1);
    readback(fd, "XBC");
    CHECK(fclose(f) == 0);
    fputs("EXPECTED_BAD replace: writing only O_NONBLOCK erased append policy\n", stderr);
    exit(42);
}

static void bad_stale(void) {
    FILE *f = fixture(); int a = fileno(f);
    int b = dup(a); CHECK(b >= 0);
    int seen_a = fl(a); int seen_b = fl(b);
    CHECK(fcntl(a, F_SETFL, seen_a | O_APPEND) == 0 && (fl(b) & O_APPEND));
    CHECK(fcntl(b, F_SETFL, seen_b | O_NONBLOCK) == 0);
    CHECK((fl(a) & O_NONBLOCK) && !(fl(a) & O_APPEND));
    CHECK(close(b) == 0 && fclose(f) == 0);
    fputs("EXPECTED_BAD stale: two read-modify-write snapshots lost the first update\n", stderr);
    exit(43);
}

static void bad_wrong_channel(void) {
    int p[2]; CHECK(pipe(p) == 0);
    CHECK(fcntl(p[0], F_SETFD, df(p[0]) | FD_CLOEXEC) == 0 && (df(p[0]) & FD_CLOEXEC));
    CHECK(!(fl(p[0]) & O_NONBLOCK));
    CHECK(fcntl(p[0], F_SETFL, fl(p[0]) | O_NONBLOCK) == 0);
    char x = '?';
    CHECK(read(p[0], &x, 1) == -1 && (errno == EAGAIN || errno == EWOULDBLOCK));
    CHECK(close(p[1]) == 0 && close(p[0]) == 0);
    fputs("EXPECTED_BAD wrong-channel: setting descriptor inheritance did not set nonblocking\n", stderr);
    exit(44);
}

int main(int argc, char **argv) {
    if (argc == 1) { modes(); scopes(); independent(); preserve(); return 0; }
    if (argc == 2 && strcmp(argv[1], "bad-upgrade") == 0) bad_upgrade();
    else if (argc == 2 && strcmp(argv[1], "bad-replace") == 0) bad_replace();
    else if (argc == 2 && strcmp(argv[1], "bad-stale") == 0) bad_stale();
    else if (argc == 2 && strcmp(argv[1], "bad-wrong-channel") == 0) bad_wrong_channel();
    else { fputs("usage: flags [bad-upgrade|bad-replace|bad-stale|bad-wrong-channel]\n", stderr); return 2; }
    return 0;
}
