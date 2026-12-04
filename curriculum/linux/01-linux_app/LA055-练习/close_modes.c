#define _GNU_SOURCE
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

struct endpoint { int fd; struct sockaddr_in address; };
struct link { int a, b; };

enum kind { DATA, TAIL, AGAIN, RESET };
struct observation { enum kind kind; size_t length; };

static void require(bool ok, const char *what)
{
    if (!ok) {
        fprintf(stderr, "ERROR %s\n", what);
        exit(EXIT_FAILURE);
    }
}

static void sys_ok(bool ok, const char *what)
{
    if (!ok) {
        perror(what);
        exit(EXIT_FAILURE);
    }
}

static void close_own(int fd)
{
    sys_ok(close(fd) == 0, "close our own TCP endpoint");
}

static bool loopback(const struct sockaddr_in *a)
{
    return a->sin_family == AF_INET && a->sin_port != 0 &&
           a->sin_addr.s_addr == htonl(INADDR_LOOPBACK);
}

static bool same(const struct sockaddr_in *a, const struct sockaddr_in *b)
{
    return loopback(a) && loopback(b) && a->sin_port == b->sin_port;
}

static struct sockaddr_in tuple(int fd, bool peer)
{
    struct sockaddr_in a = { 0 };
    socklen_t len = sizeof a;
    int r = peer ? getpeername(fd, (struct sockaddr *)&a, &len)
                 : getsockname(fd, (struct sockaddr *)&a, &len);
    sys_ok(r == 0, "inspect only our own tuple");
    require(len == sizeof a && loopback(&a), "fixed loopback address and nonzero owned port");
    return a;
}

static struct endpoint bind_own(void)
{
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, IPPROTO_TCP);
    sys_ok(fd >= 0, "create our TCP socket");
    const struct sockaddr_in want = {
        .sin_family = AF_INET, .sin_port = 0,
        .sin_addr = { .s_addr = htonl(INADDR_LOOPBACK) }
    };
    sys_ok(bind(fd, (const struct sockaddr *)&want, sizeof want) == 0, "bind owned ephemeral port");
    return (struct endpoint){ fd, tuple(fd, false) };
}

static short await(int fd, short events)
{
    struct pollfd p = { .fd = fd, .events = events, .revents = 0 };
    int r = poll(&p, 1, 5000);
    sys_ok(r >= 0, "poll own TCP descriptor");
    require(r == 1 && (p.revents & POLLNVAL) == 0, "expected local readiness within budget");
    return p.revents;
}

static int take_socket_error(int fd)
{
    int error = -1;
    socklen_t len = sizeof error;
    sys_ok(getsockopt(fd, SOL_SOCKET, SO_ERROR, &error, &len) == 0, "take own socket error");
    require(len == sizeof error && error >= 0, "complete socket error");
    return error;
}

static struct link make_link(void)
{
    struct endpoint listener = bind_own(), client = bind_own();
    sys_ok(listen(listener.fd, 1) == 0, "listen on own held endpoint");
    require(loopback(&listener.address) && loopback(&client.address) &&
            !same(&listener.address, &client.address), "two distinct owned endpoints");
    int r = connect(client.fd, (const struct sockaddr *)&listener.address, sizeof listener.address);
    if (r != 0) {
        sys_ok(errno == EINPROGRESS, "connect to our own listener");
        short ev = await(client.fd, POLLOUT);
        require((ev & (POLLOUT | POLLERR | POLLHUP)) != 0 &&
                take_socket_error(client.fd) == 0, "connect actually completed");
    }
    short ev = await(listener.fd, POLLIN);
    require((ev & POLLIN) != 0 && (ev & (POLLHUP | POLLERR)) == 0, "listener expected own client");
    struct sockaddr_in peer = { 0 };
    socklen_t len = sizeof peer;
    int accepted = accept4(listener.fd, (struct sockaddr *)&peer, &len, SOCK_CLOEXEC | SOCK_NONBLOCK);
    sys_ok(accepted >= 0, "accept our own fixture connection");
    if (len != sizeof peer || !same(&peer, &client.address)) {
        close_own(accepted);
        require(false, "unexpected peer closed before any data I/O");
    }
    struct sockaddr_in accepted_local = tuple(accepted, false);
    struct sockaddr_in client_peer = tuple(client.fd, true);
    require(same(&accepted_local, &listener.address) && same(&client_peer, &listener.address),
            "verify corresponding endpoints on both sides");
    close_own(listener.fd);
    return (struct link){ client.fd, accepted };
}

static ssize_t send_once(int fd, const unsigned char *bytes, size_t count)
{
    ssize_t n;
    do {
        n = send(fd, bytes, count, MSG_NOSIGNAL);
    } while (n < 0 && errno == EINTR);
    return n;
}

static void send_all(int fd, const unsigned char *bytes, size_t count)
{
    while (count != 0) {
        ssize_t n = send_once(fd, bytes, count);
        require(n > 0 && (size_t)n <= count, "send fixed sample prefix");
        bytes += (size_t)n;
        count -= (size_t)n;
    }
}

static void end_writing(int fd)
{
    sys_ok(shutdown(fd, SHUT_WR) == 0, "close only own sending direction");
}

static void discard_own_link(int fd)
{
    const struct linger mode = { .l_onoff = 1, .l_linger = 0 };
    sys_ok(setsockopt(fd, SOL_SOCKET, SO_LINGER, &mode, sizeof mode) == 0,
           "use close modifier on our own verified connected socket");
    close_own(fd);
}

static void await_read_evidence(int fd)
{
    short ev = await(fd, POLLIN);
    require((ev & (POLLIN | POLLHUP | POLLERR)) != 0, "something to classify via recv");
}

static struct observation read_now(int fd, unsigned char *out, size_t count)
{
    require(count != 0, "positive-capacity recv for classification");
    ssize_t n;
    do {
        n = recv(fd, out, count, 0);
    } while (n < 0 && errno == EINTR);
    if (n > 0) {
        require((size_t)n <= count, "read bytes within allocation");
        return (struct observation){ DATA, (size_t)n };
    }
    if (n == 0)
        return (struct observation){ TAIL, 0 };
    int error = errno;
    if (error == EAGAIN || error == EWOULDBLOCK)
        return (struct observation){ AGAIN, 0 };
    if (error == ECONNRESET)
        return (struct observation){ RESET, 0 };
    sys_ok(false, "unexpected recv");
    return (struct observation){ AGAIN, 0 };
}

static void read_all(int fd, const unsigned char *expected, size_t count)
{
    size_t taken = 0;
    while (taken < count) {
        unsigned char buffer[4];
        size_t capacity = count - taken;
        if (capacity > sizeof buffer)
            capacity = sizeof buffer;
        await_read_evidence(fd);
        struct observation r = read_now(fd, buffer, capacity);
        require(r.kind == DATA && memcmp(buffer, expected + taken, r.length) == 0,
                "verify actual ordered fixture bytes");
        taken += r.length;
    }
}

static enum kind take_terminal(int fd)
{
    unsigned char byte = 0;
    await_read_evidence(fd);
    return read_now(fd, &byte, 1).kind;
}

static int orderly(void)
{
    struct link c = make_link();
    const unsigned char forward[] = { 'F', '1' }, reply[] = { 'R' };
    send_all(c.a, forward, sizeof forward);
    end_writing(c.a);
    read_all(c.b, forward, sizeof forward);
    require(take_terminal(c.b) == TAIL, "forward true EOF after prefix");
    unsigned char marker = 0;
    require(read_now(c.a, &marker, 1).kind == AGAIN, "reverse not finished");
    send_all(c.b, reply, sizeof reply);
    end_writing(c.b);
    read_all(c.a, reply, sizeof reply);
    require(take_terminal(c.a) == TAIL, "reverse true EOF after receipt");
    close_own(c.b);
    close_own(c.a);
    puts("PASS orderly: forward bytes then EOF; reverse reply then EOF");
    return 0;
}

static int reset(bool with_prefix)
{
    struct link c = make_link();
    if (with_prefix) {
        const unsigned char prefix[] = { 'P', '2' };
        send_all(c.b, prefix, sizeof prefix);
        read_all(c.a, prefix, sizeof prefix);
    }
    discard_own_link(c.b);
    require(take_terminal(c.a) == RESET, "first read after intentional own abort must report ECONNRESET");
    close_own(c.a);
    if (with_prefix)
        puts("PASS prefix/reset: two bytes verified before ECONNRESET");
    else
        puts("PASS reset: first positive-capacity recv reports ECONNRESET");
    return 0;
}

static int idle(void)
{
    struct link c = make_link();
    unsigned char b = 0;
    const unsigned char sample[] = { 'L' };
    require(read_now(c.a, &b, 1).kind == AGAIN, "live socket currently has no data");
    send_all(c.b, sample, sizeof sample);
    read_all(c.a, sample, sizeof sample);
    close_own(c.b);
    close_own(c.a);
    puts("REJECT idle is not EOF: EAGAIN then one byte");
    return 241;
}

static int zero_capacity(void)
{
    struct link c = make_link();
    unsigned char b = 0;
    const unsigned char sample[] = { 'Z' };
    send_all(c.b, sample, sizeof sample);
    await_read_evidence(c.a);
    require(recv(c.a, &b, 0, 0) == 0, "zero request, not evidence of stream close");
    read_all(c.a, sample, sizeof sample);
    close_own(c.b);
    close_own(c.a);
    puts("REJECT zero-size proof: zero result then one unread byte");
    return 242;
}

static int local_epipe(void)
{
    struct link c = make_link();
    const unsigned char ignored[] = { 'N' }, sample[] = { 'V' };
    end_writing(c.a);
    ssize_t n = send_once(c.a, ignored, sizeof ignored);
    require(n == -1 && errno == EPIPE, "local send half closed, not a peer reset");
    require(take_terminal(c.b) == TAIL, "peer sees our ordered EOF");
    send_all(c.b, sample, sizeof sample);
    read_all(c.a, sample, sizeof sample);
    close_own(c.b);
    close_own(c.a);
    puts("REJECT EPIPE is not peer reset: local write half closed; reverse works");
    return 243;
}

static int poll_not_verdict(void)
{
    struct link a = make_link();
    end_writing(a.b);
    enum kind ordered = take_terminal(a.a);
    close_own(a.b);
    close_own(a.a);
    struct link b = make_link();
    discard_own_link(b.b);
    enum kind aborted = take_terminal(b.a);
    close_own(b.a);
    require(ordered == TAIL && aborted == RESET, "both wakeups are accepted, read results differ");
    puts("REJECT polling alone: two wakeups; actual reads gave EOF and ECONNRESET");
    return 244;
}

static int error_slot(void)
{
    struct link c = make_link();
    discard_own_link(c.b);
    await_read_evidence(c.a);
    int first = take_socket_error(c.a);
    int second = take_socket_error(c.a);
    require(first == ECONNRESET && second == 0, "first SO_ERROR observation takes stored error");
    close_own(c.a);
    puts("REJECT stateless SO_ERROR: first ECONNRESET; second zero");
    return 245;
}

enum outcome { CONFIRMED, UNKNOWN };
struct seen_by_sender { enum kind transport; bool matching_receipt; };
struct history { bool receiver_completed; struct seen_by_sender visible; };

static enum outcome sender_view(struct seen_by_sender receipt)
{
    require(receipt.transport == RESET, "pure fixture reports the same transport reset");
    return receipt.matching_receipt ? CONFIRMED : UNKNOWN;
}

static int receipt_model(void)
{
    const struct history before_work = { false, { RESET, false } };
    const struct history after_work = { true, { RESET, false } };
    require(before_work.receiver_completed != after_work.receiver_completed &&
            sender_view(before_work.visible) == UNKNOWN &&
            sender_view(after_work.visible) == UNKNOWN, "distinct histories, same observable receipt");
    puts("UNCONFIRMED same reset observation for two business histories");
    return 246;
}

int main(int argc, char **argv)
{
    require(argc == 2, "one predefined test only; no address, port, or payload allowed");
    if (strcmp(argv[1], "--orderly") == 0)
        return orderly();
    if (strcmp(argv[1], "--reset") == 0)
        return reset(false);
    if (strcmp(argv[1], "--prefix-reset") == 0)
        return reset(true);
    if (strcmp(argv[1], "--empty-live") == 0)
        return idle();
    if (strcmp(argv[1], "--zero-request") == 0)
        return zero_capacity();
    if (strcmp(argv[1], "--local-epipe") == 0)
        return local_epipe();
    if (strcmp(argv[1], "--poll-not-verdict") == 0)
        return poll_not_verdict();
    if (strcmp(argv[1], "--error-slot") == 0)
        return error_slot();
    if (strcmp(argv[1], "--receipt-model") == 0)
        return receipt_model();
    require(false, "unknown fixed test");
    return EXIT_FAILURE;
}
