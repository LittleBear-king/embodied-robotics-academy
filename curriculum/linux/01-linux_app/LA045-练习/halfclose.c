#define _GNU_SOURCE
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static void error(const char *api)
{
    perror(api);
    exit(70);
}

static void need(bool good, const char *why)
{
    if (!good) {
        fprintf(stderr, "HARNESS: %s\n", why);
        exit(71);
    }
}

static void pair(int fds[2])
{
    if (socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, fds) < 0)
        error("socketpair");
}

static void drop(int fd)
{
    if (close(fd) < 0)
        error("close");
}

static bool put(int fd, const char *p, size_t length)
{
    size_t done = 0;
    while (done < length) {
        ssize_t n = send(fd, p + done, length - done, MSG_DONTWAIT | MSG_NOSIGNAL);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return false;
        done += (size_t)n;
    }
    return true;
}

static ssize_t receive(int fd, char *p, size_t n, int flags)
{
    ssize_t actual;
    do {
        actual = recv(fd, p, n, flags);
    } while (actual < 0 && errno == EINTR);
    return actual;
}

static bool matches(int fd, const char *expected, size_t n, int flags)
{
    size_t done = 0;
    while (done < n) {
        char buf[8];
        size_t request = n - done < sizeof buf ? n - done : sizeof buf;
        ssize_t got = receive(fd, buf, request, flags);
        if (got <= 0 || memcmp(buf, expected + done, (size_t)got) != 0)
            return false;
        done += (size_t)got;
    }
    return true;
}

static bool sees_eof(int fd, int flags)
{
    char byte;
    return receive(fd, &byte, 1, flags) == 0;
}

static void live_empty(int fd)
{
    char byte;
    ssize_t n = receive(fd, &byte, 1, MSG_DONTWAIT);
    int saved = errno;
    need(n == -1 && (saved == EAGAIN || saved == EWOULDBLOCK),
         "expected empty but open direction");
}

static void stop_writing(int fd)
{
    if (shutdown(fd, SHUT_WR) < 0)
        error("shutdown write");
}

static int turns(bool negative)
{
    int ends[2];
    pair(ends);
    need(put(ends[0], "ABCD", 4) && put(ends[1], "x", 1), "initial bytes");
    stop_writing(ends[0]);
    need(matches(ends[1], "AB", 2, MSG_DONTWAIT) &&
         matches(ends[1], "CD", 2, MSG_DONTWAIT) &&
         sees_eof(ends[1], MSG_DONTWAIT), "A to B must drain before EOF");
    need(matches(ends[0], "x", 1, MSG_DONTWAIT), "first reverse bytes");
    live_empty(ends[0]);
    need(put(ends[1], "yz", 2), "second reverse bytes");
    stop_writing(ends[1]);
    need(matches(ends[0], "yz", 2, MSG_DONTWAIT) &&
         sees_eof(ends[0], MSG_DONTWAIT), "B to A must end separately");
    drop(ends[1]);
    drop(ends[0]);
    if (negative) {
        puts("REJECT one-EOF-is-both: A-to-B EOF coexisted with B-to-A EAGAIN and later reverse bytes");
        return 241;
    }
    puts("PASS dual-turn: A drained and EOF; B remained writable through an empty checkpoint, then ended separately");
    return 0;
}

static pid_t wait_of(pid_t id, int *status, int flags)
{
    pid_t got;
    do {
        got = waitpid(id, status, flags);
    } while (got < 0 && errno == EINTR);
    return got;
}

static int fork_case(bool negative)
{
    int ends[2], gate[2];
    pair(ends);
    if (pipe(gate) < 0)
        error("private exit gate");
    pid_t child = fork();
    if (child < 0)
        error("fork owned peer");
    if (child == 0) {
        if (close(ends[0]) < 0 || close(gate[1]) < 0)
            _exit(90);
        if (!matches(ends[1], "REQ", 3, 0) || !sees_eof(ends[1], 0) ||
            !put(ends[1], "ACK", 3) || shutdown(ends[1], SHUT_WR) < 0 ||
            close(ends[1]) < 0)
            _exit(91);
        char byte;
        ssize_t n;
        do {
            n = read(gate[0], &byte, 1);
        } while (n < 0 && errno == EINTR);
        if (n != 0 || close(gate[0]) < 0)
            _exit(92);
        _exit(17);
    }

    drop(ends[1]);
    drop(gate[0]);
    need(put(ends[0], "REQ", 3), "send fixture request");
    stop_writing(ends[0]);
    need(matches(ends[0], "ACK", 3, 0) && sees_eof(ends[0], 0),
         "response and independent EOF not both observed");
    int status = 0;
    need(wait_of(child, &status, WNOHANG) == 0,
         "child must remain alive at its separate exit gate");
    drop(ends[0]);
    drop(gate[1]);
    need(wait_of(child, &status, 0) == child && WIFEXITED(status) &&
         WEXITSTATUS(status) == 17, "owned peer not reaped with expected status");
    if (negative) {
        puts("REJECT direction-EOF-is-process-exit: response EOF preceded gated child exit and wait");
        return 242;
    }
    puts("PASS fork-exchange: REQ/ACK via independent half-closes; child still held after response EOF, then reaped");
    return 0;
}

static int aliases(bool negative)
{
    int ends[2];
    pair(ends);
    int one = dup(ends[0]);
    if (one < 0)
        error("dup first own alias");
    int two = dup(ends[0]);
    if (two < 0)
        error("dup second own alias");
    drop(ends[0]);
    live_empty(ends[1]);
    need(put(one, "HI", 2), "remaining alias should write");
    need(matches(ends[1], "HI", 2, MSG_DONTWAIT), "peer read alias bytes");
    live_empty(ends[1]);
    stop_writing(one);
    need(sees_eof(ends[1], MSG_DONTWAIT), "shutdown affects live aliases");
    need(put(ends[1], "R", 1), "reverse still writable");
    stop_writing(ends[1]);
    need(matches(two, "R", 1, MSG_DONTWAIT) && sees_eof(two, MSG_DONTWAIT),
         "other alias retains reverse direction");
    drop(one);
    drop(two);
    drop(ends[1]);
    if (negative) {
        puts("REJECT close-is-write-shutdown: closing one descriptor kept direction live; shutdown applied despite remaining alias");
        return 243;
    }
    puts("PASS alias-direction: descriptor close, shared write shutdown and reverse receive were distinct");
    return 0;
}

static int short_request(bool negative)
{
    int ends[2];
    pair(ends);
    need(put(ends[0], "4ab", 3), "fixed short request");
    stop_writing(ends[0]);
    need(matches(ends[1], "4", 1, MSG_DONTWAIT), "expected length marker");
    char data[4];
    size_t used = 0;
    for (;;) {
        char byte;
        ssize_t n = receive(ends[1], &byte, 1, MSG_DONTWAIT);
        if (n < 0)
            error("recv short fixture");
        if (n == 0)
            break;
        need(used < sizeof data, "unexpected excess");
        data[used++] = byte;
    }
    need(used == 2 && memcmp(data, "ab", 2) == 0 && used != 4,
         "clean transport EOF must not complete short request");
    need(put(ends[1], "NO", 2), "send toy application rejection");
    stop_writing(ends[1]);
    need(matches(ends[0], "NO", 2, MSG_DONTWAIT) && sees_eof(ends[0], MSG_DONTWAIT),
         "rejection response should finish separately");
    drop(ends[0]);
    drop(ends[1]);
    if (negative) {
        puts("REJECT clean-EOF-is-valid-request: promised four, received two, reverse NO was still delivered");
        return 244;
    }
    puts("PASS short-request: request direction ended cleanly with incomplete payload; reverse NO and EOF verified");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "dual-turn") == 0 || strcmp(mode, "--bad-both") == 0)
        return turns(strcmp(mode, "dual-turn") != 0);
    if (strcmp(mode, "fork-exchange") == 0 || strcmp(mode, "--bad-exit") == 0)
        return fork_case(strcmp(mode, "fork-exchange") != 0);
    if (strcmp(mode, "alias-direction") == 0 || strcmp(mode, "--bad-close") == 0)
        return aliases(strcmp(mode, "alias-direction") != 0);
    if (strcmp(mode, "short-request") == 0 || strcmp(mode, "--bad-valid") == 0)
        return short_request(strcmp(mode, "short-request") != 0);
    return 64;
}
