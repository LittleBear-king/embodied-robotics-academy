#define _POSIX_C_SOURCE 200809L
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/select.h>
#include <unistd.h>

static void need(int cond, const char *where) {
    if (!cond) { fprintf(stderr, "FAIL %s\n", where); exit(1); }
}
static void sample(int fd, int ready, int mask, const char *label) {
    fd_set r;
    struct timeval t = {0, 0};
    struct pollfd p = {fd, POLLIN, 0};
    need(fd >= 0 && fd < FD_SETSIZE, "select representable");
    FD_ZERO(&r);
    FD_SET(fd, &r);
    need(select(fd + 1, &r, NULL, NULL, &t) == ready, "select count");
    need(!!FD_ISSET(fd, &r) == ready, "select membership");
    need(poll(&p, 1, 0) == !!mask, "poll count");
    need(p.revents == mask, "Linux pipe flags");
    printf("%s select=%d IN=%d HUP=%d\n", label, ready,
           !!(mask & POLLIN), !!(mask & POLLHUP));
}

int main(void) {
    int p[2];
    char c;
    need(pipe(p) == 0, "owned anonymous pipe");
    sample(p[0], 0, 0, "empty-open");
    need(write(p[1], "AB", 2) == 2, "local bytes");
    sample(p[0], 1, POLLIN, "two-bytes");
    need(read(p[0], &c, 1) == 1 && c == 'A', "first");
    sample(p[0], 1, POLLIN, "one-byte");
    need(close(p[1]) == 0, "own writer close");
    sample(p[0], 1, POLLIN | POLLHUP, "buffered-close");
    need(read(p[0], &c, 1) == 1 && c == 'B', "drain");
    sample(p[0], 1, POLLHUP, "drained-close");
    need(read(p[0], &c, 1) == 0, "EOF");
    sample(p[0], 1, POLLHUP, "same-eof");
    need(close(p[0]) == 0, "own reader close");
    struct pollfd f[] = {{-1, POLLIN, 0}, {p[0], POLLIN, 0}};
    need(poll(f, 2, 0) == 1 && f[0].revents == 0 && f[1].revents == POLLNVAL,
         "ignored versus invalid");
    printf("ignored=0 invalid=1\n");
    return 0;
}
