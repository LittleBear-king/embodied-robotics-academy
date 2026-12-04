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

enum { TOTAL = 65536, SEND_CHUNK = 1024, READ_QUOTA = 512, BUFFER_HINT = 4096 };

struct endpoint { int fd; struct sockaddr_in address; };
struct link { int tx, rx; };
struct progress { size_t accepted, consumed, blocked; };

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
    sys_ok(close(fd) == 0, "close own TCP descriptor");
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
    sys_ok(r == 0, "read own endpoint address");
    require(len == sizeof a && loopback(&a), "fixed 127.0.0.1 with ephemeral port");
    return a;
}

static struct endpoint bind_own(void)
{
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, IPPROTO_TCP);
    sys_ok(fd >= 0, "create only our loopback TCP socket");
    const struct sockaddr_in ask = {
        .sin_family = AF_INET, .sin_port = 0,
        .sin_addr = { .s_addr = htonl(INADDR_LOOPBACK) }
    };
    sys_ok(bind(fd, (const struct sockaddr *)&ask, sizeof ask) == 0, "bind our ephemeral port");
    return (struct endpoint){ fd, name(fd, false) };
}

static void configure(int fd, int option)
{
    const int small = BUFFER_HINT;
    sys_ok(setsockopt(fd, SOL_SOCKET, option, &small, sizeof small) == 0,
           "configure only this private socket");
}

static int option_int(int fd, int option)
{
    int value = 0;
    socklen_t len = sizeof value;
    sys_ok(getsockopt(fd, SOL_SOCKET, option, &value, &len) == 0, "get owned socket option");
    require(len == sizeof value, "complete socket option");
    return value;
}

static short wait_event(int fd, short events)
{
    struct pollfd p = { .fd = fd, .events = events, .revents = 0 };
    int r = poll(&p, 1, 5000);
    sys_ok(r >= 0, "poll our socket");
    require(r == 1 && (p.revents & POLLNVAL) == 0, "bounded fixture progress not observed");
    return p.revents;
}

static struct link open_link(void)
{
    struct endpoint listener = bind_own(), sender = bind_own();
    configure(listener.fd, SO_RCVBUF);
    configure(sender.fd, SO_SNDBUF);
    sys_ok(listen(listener.fd, 1) == 0, "listen on the reserved own endpoint");
    require(loopback(&listener.address) && loopback(&sender.address) &&
            !same(&listener.address, &sender.address), "only connect to the distinct own endpoint");
    int r = connect(sender.fd, (const struct sockaddr *)&listener.address, sizeof listener.address);
    if (r != 0) {
        sys_ok(errno == EINPROGRESS, "connect the private fixture");
        short ev = wait_event(sender.fd, POLLOUT);
        require((ev & (POLLOUT | POLLHUP | POLLERR)) != 0 &&
                option_int(sender.fd, SO_ERROR) == 0, "connect completion");
    }
    short ev = wait_event(listener.fd, POLLIN);
    require((ev & POLLIN) != 0 && (ev & (POLLHUP | POLLERR)) == 0, "own accept is pending");
    struct sockaddr_in peer = { 0 };
    socklen_t size = sizeof peer;
    int receiver = accept4(listener.fd, (struct sockaddr *)&peer, &size, SOCK_NONBLOCK | SOCK_CLOEXEC);
    sys_ok(receiver >= 0, "accept on own listener");
    if (size != sizeof peer || !same(&peer, &sender.address)) {
        close_own(receiver);
        require(false, "unexpected peer rejected before stream read or write");
    }
    struct sockaddr_in rx_local = name(receiver, false);
    struct sockaddr_in tx_remote = name(sender.fd, true);
    require(same(&rx_local, &listener.address) && same(&tx_remote, &listener.address),
            "verify both ends before sending any fixture bytes");
    close_own(listener.fd);
    int snd = option_int(sender.fd, SO_SNDBUF), rcv = option_int(receiver, SO_RCVBUF);
    require(snd > 0 && snd <= TOTAL / 4 && rcv > 0 && rcv <= TOTAL / 4,
            "private socket buffer readbacks outside the fixture contract");
    return (struct link){ sender.fd, receiver };
}

static unsigned char sample(size_t index)
{
    return (unsigned char)((index * 29u + (index / 256u) * 17u + 7u) % 256u);
}

static bool send_piece(int fd, struct progress *s)
{
    require(s->accepted < TOTAL, "send within fixed payload budget");
    unsigned char data[SEND_CHUNK];
    size_t want = TOTAL - s->accepted;
    if (want > sizeof data)
        want = sizeof data;
    for (size_t i = 0; i < want; ++i)
        data[i] = sample(s->accepted + i);
    ssize_t n;
    do {
        n = send(fd, data, want, MSG_NOSIGNAL);
    } while (n < 0 && errno == EINTR);
    if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
        ++s->blocked;
        return false;
    }
    require(n > 0 && (size_t)n <= want, "send must report a real prefix or EAGAIN");
    s->accepted += (size_t)n;
    return true;
}

static void drain_to(int fd, struct progress *s, size_t stop)
{
    require(s->consumed <= stop && stop <= s->accepted, "drain only already accepted bytes");
    unsigned char bytes[READ_QUOTA];
    while (s->consumed < stop) {
        short ev = wait_event(fd, POLLIN);
        require((ev & (POLLIN | POLLHUP)) != 0 && (ev & POLLERR) == 0, "read expected own data");
        size_t want = stop - s->consumed;
        if (want > sizeof bytes)
            want = sizeof bytes;
        ssize_t n;
        do {
            n = recv(fd, bytes, want, 0);
        } while (n < 0 && errno == EINTR);
        require(n > 0 && (size_t)n <= want, "only real matching progress before expected prefix");
        for (size_t i = 0; i < (size_t)n; ++i)
            require(bytes[i] == sample(s->consumed + i), "byte order and content");
        s->consumed += (size_t)n;
    }
}

static void write_done(int fd)
{
    sys_ok(shutdown(fd, SHUT_WR) == 0, "end our one direction");
}

static void end_link(struct link a)
{
    short ev = wait_event(a.rx, POLLIN);
    require((ev & (POLLIN | POLLHUP)) != 0 && (ev & POLLERR) == 0, "read ordered EOF");
    unsigned char extra = 0;
    require(recv(a.rx, &extra, 1, 0) == 0, "real EOF, no stray suffix");
    close_own(a.rx);
    close_own(a.tx);
}

static void initial_pause(struct link a, struct progress *s)
{
    while (s->accepted < TOTAL) {
        const size_t previous = s->accepted;
        if (!send_piece(a.tx, s)) {
            require(s->accepted == previous, "EAGAIN must preserve the pending suffix");
            break;
        }
    }
    require(s->blocked == 1 && s->consumed == 0 && s->accepted > 0 && s->accepted < TOTAL,
            "bounded pause did not demonstrate nonzero accepted prefix plus EAGAIN");
}

static void one_turn(struct link a, struct progress *s)
{
    require(s->accepted == s->consumed && s->accepted < TOTAL, "turn starts after previous prefix drained");
    if (!send_piece(a.tx, s)) {
        short ev = wait_event(a.tx, POLLOUT);
        require((ev & POLLOUT) != 0 && (ev & (POLLERR | POLLHUP)) == 0, "write opportunity");
        require(send_piece(a.tx, s), "own writer did not advance after expected prefix drained");
    }
    require(s->accepted - s->consumed <= SEND_CHUNK, "at most one send slice ahead this turn");
    drain_to(a.rx, s, s->accepted);
}

static int slow(bool resume)
{
    struct link a = open_link();
    struct progress s = { 0 };
    initial_pause(a, &s);
    size_t prefix = s.accepted;
    if (!resume) {
        write_done(a.tx);
        drain_to(a.rx, &s, prefix);
        require(s.consumed == prefix && prefix < TOTAL, "only previously accepted prefix delivered");
        end_link(a);
        puts("REJECT write-all: no reads -> EAGAIN with pending suffix");
        return 241;
    }
    drain_to(a.rx, &s, prefix);
    require(s.consumed == prefix && s.accepted == prefix, "reader reopened before more sends");
    one_turn(a, &s);
    require(s.accepted > prefix, "sender later progressed after reader drained");
    while (s.accepted < TOTAL)
        one_turn(a, &s);
    require(s.accepted == TOTAL && s.consumed == TOTAL, "all planned bytes accepted and observed");
    write_done(a.tx);
    end_link(a);
    puts("PASS paused/resumed: EAGAIN before app recv; drained prefix; 65536 verified");
    return 0;
}

static int interleave(void)
{
    struct link a = open_link();
    struct progress s = { 0 };
    while (s.accepted < TOTAL)
        one_turn(a, &s);
    require(s.accepted == TOTAL && s.consumed == TOTAL, "same payload with one-step read quota");
    write_done(a.tx);
    end_link(a);
    puts("PASS interleaved: at most 1024 accepted-unread; 65536 verified");
    return 0;
}

enum { CAP = 8, HIGH = 6, LOW = 2 };
struct queue { size_t pending; bool held; };
enum admission { QUEUED, PAUSED, FULL };

static enum admission offer(struct queue *q, size_t size)
{
    require(q->pending <= CAP, "model capacity invariant");
    if (q->held)
        return PAUSED;
    if (size > CAP - q->pending)
        return FULL;
    q->pending += size;
    if (q->pending >= HIGH)
        q->held = true;
    return QUEUED;
}

static void retire(struct queue *q, size_t size)
{
    require(size <= q->pending, "model retire existing bytes only");
    q->pending -= size;
    if (q->pending <= LOW)
        q->held = false;
}

static int watermarks(void)
{
    struct queue q = { 0, false };
    require(offer(&q, 3) == QUEUED && offer(&q, 3) == QUEUED &&
            q.pending == HIGH && q.held, "closing high-water gate");
    retire(&q, 2);
    require(q.pending == 4 && offer(&q, 1) == PAUSED && q.pending == 4, "no rapid reopen below HIGH");
    retire(&q, 2);
    require(q.pending == LOW && !q.held && offer(&q, 2) == QUEUED && q.pending == 4,
            "reopen only at low water");
    puts("PASS watermarks: high=6 paused; below high still paused; low=2 resumed");
    return 0;
}

static int overflow_model(void)
{
    struct queue q = { 5, false };
    require(offer(&q, 4) == FULL && q.pending == 5 && !q.held,
            "each admission must check projected size, even below HIGH");
    puts("REJECT admission: pending=5 frame=4 cap=8; no enqueue");
    return 242;
}

static size_t unit_if_space(size_t accepted, size_t taken)
{
    require(taken <= accepted && accepted - taken <= 4, "pure lane capacity invariant");
    return accepted + (accepted - taken < 4 ? 1u : 0u);
}

static int spin_model(void)
{
    size_t accepted = 4, taken = 0;
    for (unsigned i = 0; i < 5; ++i) {
        accepted = unit_if_space(accepted, taken);
        require(accepted == 4, "retry-only cannot release pure model capacity");
    }
    taken += 2;
    require(unit_if_space(accepted, taken) == 5, "actual modeled drain restores a unit");
    puts("REJECT retry-only model: 5 retries, no progress without drain");
    return 243;
}

int main(int argc, char **argv)
{
    require(argc == 2, "choose a fixed mode; no targets or load arguments");
    if (strcmp(argv[1], "--slow-read") == 0)
        return slow(true);
    if (strcmp(argv[1], "--interleave") == 0)
        return interleave();
    if (strcmp(argv[1], "--watermarks") == 0)
        return watermarks();
    if (strcmp(argv[1], "--paused") == 0)
        return slow(false);
    if (strcmp(argv[1], "--overflow-model") == 0)
        return overflow_model();
    if (strcmp(argv[1], "--spin-model") == 0)
        return spin_model();
    require(false, "unknown predefined mode");
    return EXIT_FAILURE;
}
