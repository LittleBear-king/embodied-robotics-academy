#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (captured errno=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

static void nb(int fd) {
    int f = fcntl(fd, F_GETFL); CHECK(f >= 0);
    CHECK(fcntl(fd, F_SETFL, f | O_NONBLOCK) == 0);
}

static int would_block(ssize_t n, int e) {
    return n == -1 && (e == EAGAIN || e == EWOULDBLOCK);
}

static void regular(void) {
    FILE *fp = tmpfile(); CHECK(fp != NULL);
    int fd = fileno(fp); CHECK(fd >= 0);
    CHECK(write(fd, "ABC", 3) == 3);
    CHECK(lseek(fd, 0, SEEK_SET) == 0);
    char b[4] = "???";
    CHECK(read(fd, b, 0) == 0 && b[0] == '?');
    CHECK(lseek(fd, 0, SEEK_CUR) == 0);
    CHECK(read(fd, b, 1) == 1 && b[0] == 'A');
    CHECK(lseek(fd, 2, SEEK_SET) == 2);
    CHECK(read(fd, b, 3) == 1 && b[0] == 'C' && b[1] == '?');
    CHECK(read(fd, b, sizeof b) == 0);
    CHECK(pwrite(fd, "D", 1, 3) == 1);
    CHECK(read(fd, b, sizeof b) == 1 && b[0] == 'D');
    CHECK(fclose(fp) == 0);
    puts("PASS file: zero request, short read, EOF, read after extension");
}

static void pipes(void) {
    int p[2]; CHECK(pipe(p) == 0); nb(p[0]);
    int copy = dup(p[1]); CHECK(copy >= 0);
    char b = '?';
    ssize_t n = read(p[0], &b, 1); int e = errno;
    CHECK(would_block(n, e));
    CHECK(read(p[0], &b, 0) == 0 && b == '?');
    CHECK(close(p[1]) == 0);
    n = read(p[0], &b, 1); e = errno; CHECK(would_block(n, e));
    CHECK(write(copy, "P", 1) == 1);
    CHECK(close(copy) == 0);
    CHECK(read(p[0], &b, 1) == 1 && b == 'P');
    CHECK(read(p[0], &b, 1) == 0);
    CHECK(close(p[0]) == 0);
    puts("PASS pipe: EAGAIN while a write reference survives; data before EOF");
}

static void stream(void) {
    int s[2]; CHECK(socketpair(AF_UNIX, SOCK_STREAM, 0, s) == 0); nb(s[0]);
    char b = '?';
    CHECK(send(s[1], "S", 1, 0) == 1);
    CHECK(recv(s[0], &b, 0, 0) == 0 && b == '?');
    CHECK(shutdown(s[1], SHUT_WR) == 0);
    CHECK(recv(s[0], &b, 1, 0) == 1 && b == 'S');
    CHECK(recv(s[0], &b, 1, 0) == 0);
    CHECK(send(s[0], "R", 1, 0) == 1);
    CHECK(recv(s[1], &b, 1, MSG_DONTWAIT) == 1 && b == 'R');
    CHECK(close(s[0]) == 0 && close(s[1]) == 0);
    puts("PASS stream: zero request, drain, read EOF, reverse direction intact");
}

static void datagram(int bad_classifier) {
    int s[2]; CHECK(socketpair(AF_UNIX, SOCK_DGRAM, 0, s) == 0); nb(s[0]);
    char b = '?';
    CHECK(send(s[1], "", 0, 0) == 0);
    CHECK(send(s[1], "D", 1, 0) == 1);
    struct pollfd p = {.fd=s[0], .events=POLLIN};
    CHECK(poll(&p, 1, 0) == 1 && (p.revents & POLLIN));
    CHECK(recv(s[0], &b, 1, MSG_PEEK) == 0 && b == '?');
    CHECK(recv(s[0], &b, 1, 0) == 0 && b == '?');
    if (bad_classifier) {
        CHECK(recv(s[0], &b, 1, MSG_PEEK) == 1 && b == 'D');
        CHECK(close(s[0]) == 0 && close(s[1]) == 0);
        fputs("EXPECTED_BAD classify: empty message mistaken for EOF; D was not read\n", stderr);
        exit(21);
    }
    CHECK(recv(s[0], &b, 1, 0) == 1 && b == 'D');
    ssize_t n = recv(s[0], &b, 1, 0); int e = errno;
    CHECK(would_block(n, e));
    CHECK(close(s[0]) == 0 && close(s[1]) == 0);
    puts("PASS datagram: peek empty, consume empty, read nonempty, then EAGAIN");
}

static void truncation(void) {
    int s[2]; CHECK(socketpair(AF_UNIX, SOCK_DGRAM, 0, s) == 0); nb(s[0]);
    CHECK(send(s[1], "XYZ", 3, 0) == 3);
    char b = '?';
    struct iovec iv = {.iov_base=&b, .iov_len=1};
    struct msghdr m = {.msg_iov=&iv, .msg_iovlen=1};
    CHECK(recvmsg(s[0], &m, 0) == 1 && b == 'X' && (m.msg_flags & MSG_TRUNC));
    ssize_t n = recv(s[0], &b, 1, 0); int e = errno;
    CHECK(would_block(n, e));
    CHECK(close(s[0]) == 0 && close(s[1]) == 0);
    puts("PASS truncation: MSG_TRUNC and no second chunk");
}

static void bad_zero_probe(void) {
    int p[2]; CHECK(pipe(p) == 0); nb(p[0]);
    char b = '?';
    CHECK(write(p[1], "X", 1) == 1);
    CHECK(read(p[0], &b, 0) == 0);
    CHECK(read(p[0], &b, 1) == 1 && b == 'X');
    CHECK(close(p[1]) == 0 && close(p[0]) == 0);
    fputs("EXPECTED_BAD zero-probe: alleged EOF still had X waiting\n", stderr);
    exit(22);
}

static void bad_pipe_lifetime(void) {
    int p[2]; CHECK(pipe(p) == 0); nb(p[0]);
    int k = dup(p[1]); CHECK(k >= 0);
    CHECK(close(p[1]) == 0);
    char b = '?'; ssize_t n = read(p[0], &b, 1); int e = errno;
    CHECK(would_block(n, e));
    CHECK(close(k) == 0);
    CHECK(read(p[0], &b, 1) == 0);
    CHECK(close(p[0]) == 0);
    fputs("EXPECTED_BAD pipe-lifetime: closing one descriptor did not produce EOF\n", stderr);
    exit(23);
}

int main(int argc, char **argv) {
    if (argc == 1) { regular(); pipes(); stream(); datagram(0); truncation(); return 0; }
    if (argc == 2 && strcmp(argv[1], "bad-classify") == 0) datagram(1);
    else if (argc == 2 && strcmp(argv[1], "bad-zero-probe") == 0) bad_zero_probe();
    else if (argc == 2 && strcmp(argv[1], "bad-pipe-lifetime") == 0) bad_pipe_lifetime();
    else { fputs("usage: eof [bad-classify|bad-zero-probe|bad-pipe-lifetime]\n", stderr); return 2; }
    return 0;
}
