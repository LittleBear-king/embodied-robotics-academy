#define _GNU_SOURCE
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

struct endpoint {
    int fd;
    struct sockaddr_in addr;
};

struct link {
    int tx, rx;
};

enum case_kind { STAGES, NO_RECEIPT, WRONG_SAMPLE, WRONG_RECEIPT };
static const unsigned char sample[4] = { 'B', 'A', 'T', '7' };
static const unsigned char bad[4] = { 'C', 'A', 'T', '7' };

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
    sys_ok(close(fd) == 0, "close own TCP socket");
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

static struct sockaddr_in name(int fd, bool peer)
{
    struct sockaddr_in a = { 0 };
    socklen_t len = sizeof a;
    int r = peer ? getpeername(fd, (struct sockaddr *)&a, &len)
                 : getsockname(fd, (struct sockaddr *)&a, &len);
    sys_ok(r == 0, "query own socket tuple");
    require(len == sizeof a && loopback(&a), "fixed 127.0.0.1 endpoint");
    return a;
}

static struct endpoint bind_own(void)
{
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, IPPROTO_TCP);
    sys_ok(fd >= 0, "create own TCP socket");
    const struct sockaddr_in bound = {
        .sin_family = AF_INET, .sin_port = 0,
        .sin_addr = { .s_addr = htonl(INADDR_LOOPBACK) }
    };
    sys_ok(bind(fd, (const struct sockaddr *)&bound, sizeof bound) == 0, "bind own ephemeral port");
    return (struct endpoint){ fd, name(fd, false) };
}

static short await(int fd, short events)
{
    struct pollfd p = { .fd = fd, .events = events, .revents = 0 };
    int r = poll(&p, 1, 5000);
    sys_ok(r >= 0, "poll owned socket");
    require(r == 1 && (p.revents & POLLNVAL) == 0, "owned endpoint did not make expected progress");
    return p.revents;
}

static struct link open_link(void)
{
    struct endpoint listener = bind_own(), sender = bind_own();
    sys_ok(listen(listener.fd, 1) == 0, "listen on our reserved loopback endpoint");
    require(loopback(&listener.addr) && loopback(&sender.addr) &&
            !same(&listener.addr, &sender.addr), "only connect owned distinct endpoints");
    int rc = connect(sender.fd, (const struct sockaddr *)&listener.addr, sizeof listener.addr);
    if (rc != 0) {
        sys_ok(errno == EINPROGRESS, "connect to own listener");
        short ev = await(sender.fd, POLLOUT);
        require((ev & (POLLOUT | POLLERR | POLLHUP)) != 0, "connect completion event");
        int error = -1;
        socklen_t len = sizeof error;
        sys_ok(getsockopt(sender.fd, SOL_SOCKET, SO_ERROR, &error, &len) == 0, "SO_ERROR");
        require(len == sizeof error && error == 0, "connect success after readiness");
    }
    short ev = await(listener.fd, POLLIN);
    require((ev & POLLIN) != 0 && (ev & (POLLERR | POLLHUP)) == 0, "listener expected its own client");
    struct sockaddr_in peer = { 0 };
    socklen_t size = sizeof peer;
    int receiver = accept4(listener.fd, (struct sockaddr *)&peer, &size, SOCK_NONBLOCK | SOCK_CLOEXEC);
    sys_ok(receiver >= 0, "accept on our own listener");
    if (size != sizeof peer || !same(&peer, &sender.addr)) {
        close_own(receiver);
        require(false, "unexpected peer closed without stream read or write");
    }
    struct sockaddr_in recv_local = name(receiver, false);
    struct sockaddr_in send_peer = name(sender.fd, true);
    require(same(&recv_local, &listener.addr) && same(&send_peer, &listener.addr),
            "matched both connected tuples before any data");
    close_own(listener.fd);
    return (struct link){ sender.fd, receiver };
}

static void close_link(struct link a)
{
    close_own(a.rx);
    close_own(a.tx);
}

static ssize_t put(int fd, const unsigned char *p, size_t n)
{
    ssize_t r;
    do {
        r = send(fd, p, n, MSG_NOSIGNAL);
    } while (r < 0 && errno == EINTR);
    return r;
}

static ssize_t take(int fd, unsigned char *out, size_t n)
{
    require(n > 0, "nonzero read capacity");
    ssize_t r;
    do {
        r = recv(fd, out, n, 0);
    } while (r < 0 && errno == EINTR);
    return r;
}

static void local_accepts(int fd, const unsigned char *p, size_t count)
{
    ssize_t n = put(fd, p, count);
    require(n > 0 && (size_t)n == count, "the tiny sample must fit this fixture; no partial-send claim");
}

static void await_read(int fd)
{
    short ev = await(fd, POLLIN);
    require((ev & (POLLIN | POLLHUP)) != 0 && (ev & POLLERR) == 0, "read data or ordered EOF");
}

static size_t read_until(int fd, unsigned char *out, size_t wanted)
{
    size_t offset = 0;
    while (offset < wanted) {
        await_read(fd);
        ssize_t n = take(fd, out + offset, wanted - offset);
        sys_ok(n >= 0, "read owned connection");
        if (n == 0)
            break;
        require((size_t)n <= wanted - offset, "received size within capacity");
        offset += (size_t)n;
    }
    return offset;
}

static void write_done(int fd)
{
    sys_ok(shutdown(fd, SHUT_WR) == 0, "finish own writing direction");
}

static void expect_eof(int fd)
{
    unsigned char extra = 0;
    require(read_until(fd, &extra, 1) == 0, "expect positive-capacity EOF, not trailing data");
}

static void expect_no_reply_yet(int fd)
{
    unsigned char b = 0;
    ssize_t n = take(fd, &b, 1);
    require(n == -1 && (errno == EAGAIN || errno == EWOULDBLOCK),
            "sender initially has no reply, but its receive direction is alive");
}

static int unread(int fd)
{
    int n = -1;
    sys_ok(ioctl(fd, FIONREAD, &n) == 0, "query queued unread bytes on owned connection");
    require(n >= 0, "nonnegative unread byte count");
    return n;
}

static int sendbuf(int fd)
{
    int n = -1;
    socklen_t len = sizeof n;
    sys_ok(getsockopt(fd, SOL_SOCKET, SO_SNDBUF, &n, &len) == 0, "get sender buffer option");
    require(len == sizeof n && n > 0, "positive SO_SNDBUF option");
    return n;
}

enum evidence { UNCONFIRMED, INVALID_RECEIPT, ACCEPTED, REFUSED };

static enum evidence interpret(const unsigned char ticket[2], size_t len)
{
    if (len != 2)
        return UNCONFIRMED;
    if (ticket[1] != '7')
        return INVALID_RECEIPT;
    if (ticket[0] == 'Y')
        return ACCEPTED;
    if (ticket[0] == 'N')
        return REFUSED;
    return INVALID_RECEIPT;
}

static int exchange(enum case_kind which)
{
    struct link a = open_link();
    unsigned char taken[sizeof sample], ticket[2];
    size_t received = 0;
    bool completed = false;
    require(unread(a.rx) == 0, "receiver started empty");
    local_accepts(a.tx, which == WRONG_SAMPLE ? bad : sample, sizeof sample);
    require(received == 0 && !completed, "send acceptance did not run receiver or business logic");
    expect_no_reply_yet(a.tx);
    write_done(a.tx);

    await_read(a.rx);
    int queued = unread(a.rx);
    require(queued > 0 && (size_t)queued <= sizeof sample && received == 0,
            "kernel contains some bytes while receiver has consumed none");
    received = read_until(a.rx, taken, sizeof taken);
    require(received == sizeof taken && !completed, "recv is not an application decision");
    expect_eof(a.rx);
    require(unread(a.rx) == 0, "all fixture input drained");
    completed = memcmp(taken, sample, sizeof sample) == 0;
    require(completed == (which != WRONG_SAMPLE), "application validation receipt basis");

    if (which != NO_RECEIPT) {
        const unsigned char ack[2] = {
            (unsigned char)(completed ? 'Y' : 'N'),
            (unsigned char)(which == WRONG_RECEIPT ? '8' : '7')
        };
        local_accepts(a.rx, ack, sizeof ack);
    }
    write_done(a.rx);
    size_t reply_len = read_until(a.tx, ticket, sizeof ticket);
    if (which == NO_RECEIPT) {
        require(reply_len == 0, "missing receipt is EOF, not an application success");
    } else {
        require(reply_len == sizeof ticket, "complete receipt required");
        expect_eof(a.tx);
    }
    close_link(a);
    enum evidence proof = interpret(ticket, reply_len);

    if (which == NO_RECEIPT) {
        require(proof == UNCONFIRMED, "no application evidence on sender side");
        puts("REJECT missing receipt: send=4 read=4 reverse EOF; sender unconfirmed");
        return 241;
    }
    if (which == WRONG_SAMPLE) {
        require(proof == REFUSED && ticket[0] == 'N' && ticket[1] == '7', "explicit business refusal");
        puts("REJECT sample: send=4 read=4 receipt=N7");
        return 242;
    }
    if (which == WRONG_RECEIPT) {
        require(proof == INVALID_RECEIPT && ticket[0] == 'Y' && ticket[1] == '8', "wrong epoch is not confirmation");
        puts("REJECT wrong receipt epoch: Y8 does not confirm request 7");
        return 243;
    }
    require(completed && proof == ACCEPTED && ticket[0] == 'Y' && ticket[1] == '7', "semantic success and matching receipt");
    puts("PASS stages: send=4 queued-before-read>0 read=4 completed=1 receipt=Y7");
    return 0;
}

static int buffer_demo(void)
{
    struct link a = open_link();
    const int requested = 4096;
    sys_ok(setsockopt(a.tx, SOL_SOCKET, SO_SNDBUF, &requested, sizeof requested) == 0,
           "set optional buffer hint on this socket only");
    int before = sendbuf(a.tx);
    require(before > (int)sizeof sample && unread(a.rx) == 0, "option is not current data");
    local_accepts(a.tx, sample, sizeof sample);
    write_done(a.tx);
    await_read(a.rx);
    int available = unread(a.rx);
    require(sendbuf(a.tx) == before && available > 0 && (size_t)available <= sizeof sample,
            "same option, different queued receive count");
    unsigned char copied[sizeof sample];
    require(read_until(a.rx, copied, sizeof copied) == sizeof copied &&
            memcmp(copied, sample, sizeof copied) == 0, "drain exactly the accepted material");
    expect_eof(a.rx);
    require(unread(a.rx) == 0 && sendbuf(a.tx) == before, "unchanged option and receive data drained");
    close_link(a);
    puts("PASS buffer: capacity option unchanged while receive occupancy changes");
    return 0;
}

struct cursor {
    size_t sent, total;
};

static void step(struct cursor *c, ssize_t got, int error)
{
    if (got == -1 && error == EAGAIN)
        return;
    require(got > 0 && (size_t)got <= c->total - c->sent, "model progress stays within requested suffix");
    c->sent += (size_t)got;
}

static int partial(void)
{
    static const unsigned char material[] = { 1, 2, 3, 4, 5, 6, 7, 8 };
    const ssize_t returns[] = { 3, -1, 2, 3 };
    const size_t expected[] = { 3, 3, 5, 8 };
    unsigned char queue[sizeof material] = { 0 };
    struct cursor c = { 0, sizeof material };
    for (size_t i = 0; i < sizeof returns / sizeof returns[0]; ++i) {
        size_t from = c.sent;
        step(&c, returns[i], returns[i] < 0 ? EAGAIN : 0);
        require(c.sent == expected[i], "advance only after positive accepted prefix");
        if (c.sent != from)
            memcpy(queue + from, material + from, c.sent - from);
    }
    require(c.sent == c.total && memcmp(queue, material, sizeof material) == 0,
            "all eight accounted for exactly once");
    puts("PASS partial ledger: 3 + EAGAIN + 2 + 3 -> 8");
    return 0;
}

static int dropped(void)
{
    struct cursor correct = { 0, 8 };
    step(&correct, 3, 0);
    const size_t wrong = correct.total;
    require(correct.sent == 3 && wrong > correct.sent && wrong - correct.sent == 5,
            "false completion would drop five bytes");
    puts("REJECT skipped suffix: requested=8 accepted=3; 5 still pending");
    return 244;
}

int main(int argc, char **argv)
{
    require(argc == 2, "select one fixed mode; no target or data arguments");
    if (strcmp(argv[1], "--stages") == 0)
        return exchange(STAGES);
    if (strcmp(argv[1], "--buffer") == 0)
        return buffer_demo();
    if (strcmp(argv[1], "--partial-ledger") == 0)
        return partial();
    if (strcmp(argv[1], "--no-receipt") == 0)
        return exchange(NO_RECEIPT);
    if (strcmp(argv[1], "--wrong-sample") == 0)
        return exchange(WRONG_SAMPLE);
    if (strcmp(argv[1], "--wrong-receipt") == 0)
        return exchange(WRONG_RECEIPT);
    if (strcmp(argv[1], "--drop-remainder") == 0)
        return dropped();
    require(false, "unknown fixed mode");
    return EXIT_FAILURE;
}
