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

struct packet {
    size_t size;
    int flags;
    unsigned credentials;
    struct ucred origin;
    char text[8];
};

enum decision { accept_check, bad_payload, bad_control, missing_origin,
                unexpected_origin, operation_not_allowed };

static void error(const char *name)
{
    perror(name);
    exit(70);
}

static void need(bool good, const char *message)
{
    if (!good) {
        fprintf(stderr, "HARNESS: %s\n", message);
        exit(71);
    }
}

static void drop(int fd)
{
    if (close(fd) < 0)
        error("close");
}

static void pair(int ends[2], bool want_origin)
{
    if (socketpair(AF_UNIX, SOCK_DGRAM | SOCK_CLOEXEC, 0, ends) < 0)
        error("socketpair");
    if (want_origin) {
        int on = 1;
        if (setsockopt(ends[1], SOL_SOCKET, SO_PASSCRED, &on, sizeof on) < 0)
            error("setsockopt on owned receiver");
    }
}

static bool one_send(int fd, const char *bytes, size_t size)
{
    ssize_t n;
    do {
        n = send(fd, bytes, size, MSG_DONTWAIT | MSG_NOSIGNAL);
    } while (n < 0 && errno == EINTR);
    return n == (ssize_t)size;
}

static void send_one(int fd, const char *bytes, size_t size)
{
    need(one_send(fd, bytes, size), "one datagram must be accepted whole in fixture");
}

static struct packet read_one(int fd, size_t data_size, bool give_control)
{
    union {
        struct cmsghdr align;
        unsigned char bytes[CMSG_SPACE(sizeof(struct ucred))];
    } control;
    struct packet out = {0};
    need(data_size > 0 && data_size <= sizeof out.text, "bounded data buffer");
    struct iovec part = { .iov_base = out.text, .iov_len = data_size };
    struct msghdr msg = { .msg_iov = &part, .msg_iovlen = 1 };
    if (give_control) {
        memset(&control, 0, sizeof control);
        msg.msg_control = control.bytes;
        msg.msg_controllen = sizeof control.bytes;
    }
    ssize_t n;
    do {
        n = recvmsg(fd, &msg, MSG_DONTWAIT);
    } while (n < 0 && errno == EINTR);
    if (n < 0)
        error("recvmsg");
    need((size_t)n <= data_size, "unexpected receive length");
    out.size = (size_t)n;
    out.flags = msg.msg_flags;
    if (!(out.flags & MSG_CTRUNC)) {
        for (struct cmsghdr *c = CMSG_FIRSTHDR(&msg); c != NULL;
             c = CMSG_NXTHDR(&msg, c)) {
            if (c->cmsg_level == SOL_SOCKET && c->cmsg_type == SCM_CREDENTIALS) {
                need(c->cmsg_len == CMSG_LEN(sizeof out.origin),
                     "unexpected kernel credential length in fixture");
                ++out.credentials;
                memcpy(&out.origin, CMSG_DATA(c), sizeof out.origin);
            }
        }
    }
    return out;
}

static struct ucred expected(pid_t pid)
{
    return (struct ucred){ .pid = pid, .uid = getuid(), .gid = getgid() };
}

static bool same_origin(struct ucred actual, struct ucred allowed)
{
    return actual.pid == allowed.pid && actual.uid == allowed.uid &&
           actual.gid == allowed.gid;
}

static enum decision classify(const struct packet *p, struct ucred allowed)
{
    if (p->flags & MSG_TRUNC)
        return bad_payload;
    if (p->flags & MSG_CTRUNC)
        return bad_control;
    if (p->credentials != 1)
        return missing_origin;
    if (!same_origin(p->origin, allowed))
        return unexpected_origin;
    if (p->size != 5 || memcmp(p->text, "CHECK", 5) != 0)
        return operation_not_allowed;
    return accept_check;
}

static void empty_inbox(int fd)
{
    char one;
    ssize_t n;
    do {
        n = recv(fd, &one, 1, MSG_DONTWAIT);
    } while (n < 0 && errno == EINTR);
    int saved = errno;
    need(n == -1 && (saved == EAGAIN || saved == EWOULDBLOCK),
         "expected empty datagram queue after consuming packets");
}

static void reap(pid_t child)
{
    int status = 0;
    pid_t p;
    do {
        p = waitpid(child, &status, 0);
    } while (p < 0 && errno == EINTR);
    if (p < 0)
        error("waitpid");
    need(p == child && WIFEXITED(status) && WEXITSTATUS(status) == 17,
         "trusted sender failed");
}

static int boundaries(bool negative)
{
    int ends[2];
    pair(ends, false);
    send_one(ends[0], "abcd", 4);
    send_one(ends[0], "", 0);
    send_one(ends[0], "efg", 3);
    struct packet a = read_one(ends[1], 8, false);
    struct packet b = read_one(ends[1], 8, false);
    struct packet c = read_one(ends[1], 8, false);
    need(a.size == 4 && memcmp(a.text, "abcd", 4) == 0 && b.size == 0 &&
         c.size == 3 && memcmp(c.text, "efg", 3) == 0 &&
         ((a.flags | b.flags | c.flags) & (MSG_TRUNC | MSG_CTRUNC)) == 0,
         "datagram boundaries were not preserved");
    empty_inbox(ends[1]);
    drop(ends[0]);
    drop(ends[1]);
    if (negative) {
        puts("REJECT zero-is-stream-EOF: an actual empty datagram was followed by a real three-byte datagram");
        return 241;
    }
    puts("PASS datagram-boundaries: three sends yielded packets of length 4/0/3, then EAGAIN");
    return 0;
}

static int origin_policy(bool negative)
{
    int ends[2];
    pair(ends, true);
    pid_t child = fork();
    if (child < 0)
        error("fork trusted sender");
    if (child == 0) {
        if (close(ends[1]) < 0 || !one_send(ends[0], "CHECK", 5) ||
            !one_send(ends[0], "OTHER", 5) || close(ends[0]) < 0)
            _exit(90);
        _exit(17);
    }
    drop(ends[0]);
    reap(child);
    struct ucred allowed = expected(child);
    struct packet first = read_one(ends[1], 8, true);
    struct packet second = read_one(ends[1], 8, true);
    need(first.credentials == 1 && second.credentials == 1 &&
         same_origin(first.origin, allowed) && same_origin(second.origin, allowed),
         "expected kernel origin for trusted fixture sender");
    need(classify(&first, allowed) == accept_check &&
         classify(&second, allowed) == operation_not_allowed,
         "valid origin alone must not approve a different operation");
    struct ucred wrong_role = allowed;
    wrong_role.pid = getpid();
    need(classify(&first, wrong_role) == unexpected_origin,
         "application should compare observed origin to its known role");
    empty_inbox(ends[1]);
    drop(ends[1]);
    if (negative) {
        puts("REJECT valid-credential-means-authorized: same kernel origin sent CHECK and OTHER, only CHECK authorized");
        return 245;
    }
    puts("PASS origin-policy: kernel credential matched owned sender; operation and role checked separately");
    return 0;
}

static int truncated(int negative)
{
    int ends[2];
    pair(ends, true);
    send_one(ends[0], "CHECK", 5);
    send_one(ends[0], "CHECK", 5);
    send_one(ends[0], "CHECK", 5);
    struct packet data_short = read_one(ends[1], 1, true);
    struct packet control_short = read_one(ends[1], 8, false);
    struct packet good = read_one(ends[1], 8, true);
    struct ucred allowed = expected(getpid());
    need(data_short.size == 1 && data_short.text[0] == 'C' &&
         (data_short.flags & MSG_TRUNC) && !(data_short.flags & MSG_CTRUNC) &&
         classify(&data_short, allowed) == bad_payload, "payload truncation not rejected");
    need(control_short.size == 5 && memcmp(control_short.text, "CHECK", 5) == 0 &&
         (control_short.flags & MSG_CTRUNC) && !(control_short.flags & MSG_TRUNC) &&
         classify(&control_short, allowed) == bad_control, "control truncation not rejected");
    need(good.size == 5 && classify(&good, allowed) == accept_check,
         "subsequent intact packet should stay a separate record");
    empty_inbox(ends[1]);
    drop(ends[0]);
    drop(ends[1]);

    if (negative == 242) {
        puts("REJECT text-alone-is-enough: full CHECK with MSG_CTRUNC did not pass defensive policy");
        return 242;
    }
    if (negative == 243) {
        puts("REJECT next-recv-continues-truncated-datagram: next packet was a separate full CHECK, not the tail");
        return 243;
    }
    puts("PASS truncation: MSG_TRUNC and MSG_CTRUNC rejected independently; next intact datagram accepted");
    return 0;
}

static int no_metadata(bool negative)
{
    int ends[2];
    pair(ends, false);
    send_one(ends[0], "CHECK", 5);
    struct packet p = read_one(ends[1], 8, true);
    need(p.size == 5 && p.credentials == 0 &&
         !(p.flags & (MSG_TRUNC | MSG_CTRUNC)) &&
         classify(&p, expected(getpid())) == missing_origin,
         "missing credentials are not a defensible affirmative decision");
    drop(ends[0]);
    drop(ends[1]);
    if (negative) {
        puts("REJECT no-truncation-is-proof: complete text with no credential and no truncation was still denied");
        return 244;
    }
    puts("PASS missing-control: no SO_PASSCRED, complete data, no credential, denied safely");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "datagram-boundaries") == 0 || strcmp(mode, "--bad-zero") == 0)
        return boundaries(strcmp(mode, "datagram-boundaries") != 0);
    if (strcmp(mode, "origin-policy") == 0 || strcmp(mode, "--bad-authorization") == 0)
        return origin_policy(strcmp(mode, "origin-policy") != 0);
    if (strcmp(mode, "truncation") == 0)
        return truncated(0);
    if (strcmp(mode, "--bad-control") == 0)
        return truncated(242);
    if (strcmp(mode, "--bad-tail") == 0)
        return truncated(243);
    if (strcmp(mode, "missing-control") == 0 || strcmp(mode, "--bad-missing") == 0)
        return no_metadata(strcmp(mode, "missing-control") != 0);
    return 64;
}
