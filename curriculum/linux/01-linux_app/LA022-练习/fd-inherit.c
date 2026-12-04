#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)
#define CHILD(x) do { if (!(x)) _exit(90); } while (0)

static void nonblock(int fd) {
    int f = fcntl(fd, F_GETFL); CHECK(f >= 0 && fcntl(fd, F_SETFL, f | O_NONBLOCK) == 0);
}
static void await(pid_t p) {
    int raw; pid_t n;
    do { n = waitpid(p, &raw, 0); } while (n == -1 && errno == EINTR);
    CHECK(n == p && WIFEXITED(raw) && WEXITSTATUS(raw) == 0);
}
static void byte(int fd, char value) {
    char b='?'; CHECK(read(fd, &b, 1) == 1 && b == value);
}
static void eof(int fd) {
    char b='?'; CHECK(read(fd, &b, 1) == 0 && b == '?');
}
static void empty_with_writer(int fd) {
    char b='?'; ssize_t k = read(fd, &b, 1); int e=errno;
    CHECK(k == -1 && (e == EAGAIN || e == EWOULDBLOCK) && b == '?');
}

static pid_t producer(const int p[2], int extra, const char *text, size_t n) {
    pid_t c=fork(); CHECK(c >= 0);
    if (c == 0) {
        CHILD(close(p[0]) == 0);
        if (extra >= 0) CHILD(close(extra) == 0);
        CHILD(write(p[1], text, n) == (ssize_t)n && close(p[1]) == 0);
        _exit(0);
    }
    return c;
}

static void one_direction(void) {
    int p[2]; CHECK(pipe(p) == 0);
    pid_t c=producer(p, -1, "P", 1);
    CHECK(close(p[1]) == 0);
    nonblock(p[0]); await(c);
    byte(p[0], 'P'); eof(p[0]);
    CHECK(close(p[0]) == 0);
    puts("PASS one-direction: both writers released, queued byte was drained, then EOF");
}

static void exchange(void) {
    int ask[2],reply[2];
    CHECK(pipe(ask) == 0 && pipe(reply) == 0);
    pid_t p=fork(); CHECK(p >= 0);
    if (p == 0) {
        CHILD(close(ask[1]) == 0 && close(reply[0]) == 0);
        char b='?'; CHILD(read(ask[0], &b, 1) == 1 && b == 'Q');
        CHILD(close(ask[0]) == 0);
        CHILD(write(reply[1], "R", 1) == 1 && close(reply[1]) == 0);
        _exit(0);
    }
    CHECK(close(ask[0]) == 0 && close(reply[1]) == 0);
    CHECK(write(ask[1], "Q", 1) == 1 && close(ask[1]) == 0);
    nonblock(reply[0]); await(p);
    byte(reply[0], 'R'); eof(reply[0]);
    CHECK(close(reply[0]) == 0);
    puts("PASS exchange: two independent pipes, four unwanted roles released, owned reply drained");
}

static void flag_scope(void) {
    int p[2]; CHECK(pipe(p) == 0);
    int fd0=fcntl(p[0],F_GETFD), fl0=fcntl(p[0],F_GETFL);
    CHECK(fd0 >= 0 && fl0 >= 0 && !(fd0 & FD_CLOEXEC) && !(fl0 & O_NONBLOCK));
    pid_t c=fork(); CHECK(c >= 0);
    if (c == 0) {
        CHILD(fcntl(p[0], F_SETFD, fd0 | FD_CLOEXEC) == 0);
        CHILD(fcntl(p[0], F_SETFL, fl0 | O_NONBLOCK) == 0);
        int d=fcntl(p[0],F_GETFD), f=fcntl(p[0],F_GETFL);
        CHILD(d >= 0 && f >= 0 && (d & FD_CLOEXEC) && (f & O_NONBLOCK));
        CHILD(close(p[0]) == 0 && close(p[1]) == 0);
        _exit(0);
    }
    await(c);
    int d=fcntl(p[0],F_GETFD), f=fcntl(p[0],F_GETFL), wr=fcntl(p[1],F_GETFL);
    CHECK(d >= 0 && !(d & FD_CLOEXEC) && f >= 0 && (f & O_NONBLOCK));
    CHECK(wr >= 0 && !(wr & O_NONBLOCK));
    empty_with_writer(p[0]);
    CHECK(close(p[1]) == 0); eof(p[0]);
    CHECK(close(p[0]) == 0);
    puts("PASS flags: inherited open state was shared; per-descriptor flag and close were not");
}

static void left_parent(void) {
    int p[2]; CHECK(pipe(p) == 0);
    pid_t c=producer(p, -1, "P", 1);
    nonblock(p[0]); await(c);
    byte(p[0], 'P'); empty_with_writer(p[0]);
    CHECK(close(p[1]) == 0); eof(p[0]); CHECK(close(p[0]) == 0);
    fputs("EXPECTED_BAD 191: child exit did not close the owner's retained parent writer\n", stderr);
    exit(191);
}

static void left_child(void) {
    int data[2], gate[2]; CHECK(pipe(data) == 0 && pipe(gate) == 0);
    pid_t p=fork(); CHECK(p >= 0);
    if (p == 0) {
        CHILD(close(data[0]) == 0 && close(gate[1]) == 0);
        char b='?'; CHILD(read(gate[0], &b, 1) == 1 && b == 'G');
        CHILD(close(data[1]) == 0 && close(gate[0]) == 0);
        _exit(0);
    }
    CHECK(close(data[1]) == 0 && close(gate[0]) == 0);
    nonblock(data[0]); empty_with_writer(data[0]);
    CHECK(write(gate[1], "G", 1) == 1 && close(gate[1]) == 0);
    await(p); eof(data[0]); CHECK(close(data[0]) == 0);
    fputs("EXPECTED_BAD 192: closing the parent's writer did not close the gated child's writer\n", stderr);
    exit(192);
}

static void alias_left(void) {
    int p[2]; CHECK(pipe(p) == 0);
    int other=dup(p[1]); CHECK(other >= 0);
    pid_t c=producer(p, other, "A", 1);
    CHECK(close(p[1]) == 0);
    nonblock(p[0]); await(c);
    byte(p[0], 'A'); empty_with_writer(p[0]);
    CHECK(close(other) == 0); eof(p[0]); CHECK(close(p[0]) == 0);
    fputs("EXPECTED_BAD 193: an additional write alias still prevented EOF\n", stderr);
    exit(193);
}

static void hangup_has_data(void) {
    int p[2]; CHECK(pipe(p) == 0);
    pid_t c=producer(p, -1, "XY", 2);
    CHECK(close(p[1]) == 0);
    nonblock(p[0]); await(c);
    struct pollfd event = {.fd=p[0],.events=POLLIN};
    CHECK(poll(&event, 1, 0) == 1 && (event.revents & POLLHUP));
    byte(p[0], 'X'); byte(p[0], 'Y'); eof(p[0]);
    CHECK(close(p[0]) == 0);
    fputs("EXPECTED_BAD 194: hangup still left queued bytes to drain\n", stderr);
    exit(194);
}

static void cloexec_not_fork(void) {
    int p[2]; CHECK(pipe(p) == 0);
    int f=fcntl(p[1], F_GETFD); CHECK(f >= 0 && fcntl(p[1],F_SETFD,f | FD_CLOEXEC) == 0);
    pid_t c=producer(p, -1, "F", 1);
    CHECK(close(p[1]) == 0);
    nonblock(p[0]); await(c);
    byte(p[0], 'F'); eof(p[0]); CHECK(close(p[0]) == 0);
    fputs("EXPECTED_BAD 195: FD_CLOEXEC did not close the inherited writer at fork\n", stderr);
    exit(195);
}

int main(int argc, char **argv) {
    struct sigaction own = {0};
    own.sa_handler = SIG_DFL;
    CHECK(sigemptyset(&own.sa_mask) == 0 && sigaction(SIGCHLD, &own, NULL) == 0);
    if (argc == 1) { one_direction(); exchange(); flag_scope(); return 0; }
    if (argc == 2 && !strcmp(argv[1], "bad-parent-writer")) left_parent();
    else if (argc == 2 && !strcmp(argv[1], "bad-child-writer")) left_child();
    else if (argc == 2 && !strcmp(argv[1], "bad-alias-writer")) alias_left();
    else if (argc == 2 && !strcmp(argv[1], "bad-hangup-drop")) hangup_has_data();
    else if (argc == 2 && !strcmp(argv[1], "bad-cloexec-fork")) cloexec_not_fork();
    else {
        fputs("usage: fd-inherit [bad-parent-writer|bad-child-writer|bad-alias-writer|bad-hangup-drop|bad-cloexec-fork]\n", stderr);
        return 2;
    }
    return 0;
}
