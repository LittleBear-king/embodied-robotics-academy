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

enum { CLIENTS = 3, BACKLOG = 4, WAIT_CAP = 2, WORK_CAP = 1 };
struct endpoint { int fd; struct sockaddr_in addr; };
struct customer { struct endpoint side; int accepted; };

static void require(bool ok, const char *msg)
{
    if (!ok) {
        fprintf(stderr, "ERROR %s\n", msg);
        exit(EXIT_FAILURE);
    }
}

static void sys_ok(bool ok, const char *msg)
{
    if (!ok) {
        perror(msg);
        exit(EXIT_FAILURE);
    }
}

static void close_own(int fd)
{
    sys_ok(close(fd) == 0, "close own TCP socket");
}

static bool loopback(const struct sockaddr_in *x)
{
    return x->sin_family == AF_INET && x->sin_addr.s_addr == htonl(INADDR_LOOPBACK) &&
           x->sin_port != 0;
}

static bool same(const struct sockaddr_in *x, const struct sockaddr_in *y)
{
    return loopback(x) && loopback(y) && x->sin_port == y->sin_port;
}

static struct sockaddr_in name(int fd, bool peer)
{
    struct sockaddr_in a = { 0 };
    socklen_t len = sizeof a;
    int r = peer ? getpeername(fd, (struct sockaddr *)&a, &len)
                 : getsockname(fd, (struct sockaddr *)&a, &len);
    sys_ok(r == 0, "inspect current own tuple");
    require(len == sizeof a && loopback(&a), "owned IPv4 ephemeral loopback endpoint");
    return a;
}

static struct endpoint local(void)
{
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, IPPROTO_TCP);
    sys_ok(fd >= 0, "create own nonblocking TCP socket");
    const struct sockaddr_in ask = {
        .sin_family = AF_INET, .sin_port = 0,
        .sin_addr = { .s_addr = htonl(INADDR_LOOPBACK) }
    };
    sys_ok(bind(fd, (const struct sockaddr *)&ask, sizeof ask) == 0, "bind only owned loopback");
    return (struct endpoint){ fd, name(fd, false) };
}

static short wait_one(int fd, short events)
{
    struct pollfd p = { .fd = fd, .events = events, .revents = 0 };
    int r = poll(&p, 1, 5000);
    sys_ok(r >= 0, "bounded wait on own socket");
    require(r == 1 && (p.revents & POLLNVAL) == 0, "expected readiness on owned fixture");
    return p.revents;
}

static struct endpoint make_listener(void)
{
    struct endpoint a = local();
    sys_ok(listen(a.fd, BACKLOG) == 0, "listen on own held ephemeral address");
    return a;
}

static struct customer dial(const struct endpoint *listener)
{
    struct customer c = { local(), -1 };
    require(loopback(&listener->addr) && loopback(&c.side.addr) &&
            !same(&listener->addr, &c.side.addr), "reserved local destination only");
    int r = connect(c.side.fd, (const struct sockaddr *)&listener->addr, sizeof listener->addr);
    if (r != 0) {
        sys_ok(errno == EINPROGRESS, "connect only to own listener");
        short ev = wait_one(c.side.fd, POLLOUT);
        require((ev & (POLLOUT | POLLERR | POLLHUP)) != 0, "connect completion event");
        int error = -1;
        socklen_t len = sizeof error;
        sys_ok(getsockopt(c.side.fd, SOL_SOCKET, SO_ERROR, &error, &len) == 0, "connect result");
        require(len == sizeof error && error == 0, "own client transport really connected");
    }
    struct sockaddr_in peer = name(c.side.fd, true);
    require(same(&peer, &listener->addr), "client reached correct owned endpoint");
    return c;
}

static void collect_one(const struct endpoint *listener, struct customer *cohort, size_t count)
{
    short ev = wait_one(listener->fd, POLLIN);
    require((ev & POLLIN) != 0 && (ev & (POLLERR | POLLHUP)) == 0, "known listener ready to accept");
    struct sockaddr_in peer = { 0 };
    socklen_t len = sizeof peer;
    int fd = accept4(listener->fd, (struct sockaddr *)&peer, &len, SOCK_NONBLOCK | SOCK_CLOEXEC);
    sys_ok(fd >= 0, "accept one known pending local connection");
    for (size_t k = 0; k < count; ++k) {
        if (len == sizeof peer && cohort[k].accepted < 0 && same(&peer, &cohort[k].side.addr)) {
            struct sockaddr_in current = name(fd, false);
            require(same(&current, &listener->addr), "accepted local half belongs to our listener");
            cohort[k].accepted = fd;
            return;
        }
    }
    close_own(fd);
    require(false, "unknown or duplicate peer: closed before stream I/O");
}

static void verify_link(const struct customer *c, unsigned char sample)
{
    require(c->accepted >= 0, "a matched accepted connection exists");
    ssize_t n;
    do {
        n = send(c->side.fd, &sample, 1, MSG_NOSIGNAL);
    } while (n < 0 && errno == EINTR);
    require(n == 1, "write one fixed marker only");
    short ev = wait_one(c->accepted, POLLIN);
    require((ev & POLLIN) != 0 && (ev & (POLLERR | POLLHUP)) == 0, "matched data ready");
    unsigned char out = 0;
    do {
        n = recv(c->accepted, &out, 1, 0);
    } while (n < 0 && errno == EINTR);
    require(n == 1 && out == sample, "read the marker on its own accepted connection");
}

static void no_pending_now(int fd)
{
    struct pollfd p = { .fd = fd, .events = POLLIN, .revents = 0 };
    require(poll(&p, 1, 0) == 0 && p.revents == 0, "no pending accept event at this observation");
}

static int exercise(bool interleave)
{
    struct endpoint listener = make_listener();
    struct customer cohort[CLIENTS];
    size_t accepts = 0;
    for (size_t k = 0; k < CLIENTS; ++k) {
        cohort[k] = dial(&listener);
        if (interleave) {
            collect_one(&listener, cohort, k + 1);
            ++accepts;
            no_pending_now(listener.fd);
        }
    }
    if (!interleave) {
        require(accepts == 0, "all own connect results known before first application accept");
        for (size_t k = 0; k < CLIENTS; ++k) {
            collect_one(&listener, cohort, CLIENTS);
            ++accepts;
        }
    }
    require(accepts == CLIENTS, "known matched client cohort fully accepted");
    no_pending_now(listener.fd);
    for (size_t k = 0; k < CLIENTS; ++k)
        verify_link(&cohort[k], (unsigned char)('A' + k));
    for (size_t k = 0; k < CLIENTS; ++k) {
        close_own(cohort[k].accepted);
        close_own(cohort[k].side.fd);
    }
    close_own(listener.fd);
    if (interleave)
        puts("PASS owned interleave: accept each turn; three live connections, no pending accept");
    else
        puts("PASS owned wave: three connected before accept; tuples and bytes verified");
    return 0;
}

static int stale_listener(void)
{
    struct endpoint listener = make_listener();
    struct customer c = dial(&listener);
    short earlier = wait_one(listener.fd, POLLIN);
    require((earlier & POLLIN) != 0, "earlier listener readiness actually observed");
    collect_one(&listener, &c, 1);
    int late = accept4(listener.fd, NULL, NULL, SOCK_NONBLOCK | SOCK_CLOEXEC);
    if (late >= 0) {
        close_own(late);
        require(false, "unexpected extra socket closed without data I/O");
    }
    require(errno == EAGAIN || errno == EWOULDBLOCK, "old readiness is not a fresh accept reservation");
    no_pending_now(listener.fd);
    verify_link(&c, 'R');
    close_own(c.accepted);
    close_own(c.side.fd);
    close_own(listener.fd);
    puts("REJECT old listener readiness: accept drained; EAGAIN; existing link works");
    return 241;
}

struct ledger {
    unsigned offered, admitted, rejected, waiting, working, done, peak;
};

static void consistent(const struct ledger *q)
{
    require(q->waiting <= WAIT_CAP && q->peak <= WAIT_CAP && q->working <= WORK_CAP &&
            q->offered == q->admitted + q->rejected &&
            q->admitted == q->waiting + q->working + q->done, "pure ledger invariants");
}

static void offer(struct ledger *q)
{
    ++q->offered;
    if (q->waiting == WAIT_CAP) {
        ++q->rejected;  /* Explicit teaching policy, not a kernel errno prediction. */
    } else {
        ++q->admitted;
        ++q->waiting;
        if (q->waiting > q->peak)
            q->peak = q->waiting;
    }
    consistent(q);
}

static bool handoff(struct ledger *q)
{
    if (q->waiting == 0 || q->working == WORK_CAP)
        return false;
    --q->waiting;
    ++q->working;
    consistent(q);
    return true;
}

static void finish(struct ledger *q)
{
    require(q->working == 1, "only finish a held work slot");
    --q->working;
    ++q->done;
    consistent(q);
}

static int model_cadence(void)
{
    struct ledger burst = { 0 }, interleaved = { 0 };
    for (unsigned k = 0; k < 4; ++k)
        offer(&burst);
    while (handoff(&burst))
        finish(&burst);
    for (unsigned k = 0; k < 4; ++k) {
        offer(&interleaved);
        require(handoff(&interleaved), "interleaved pure handoff");
        finish(&interleaved);
    }
    require(burst.offered == 4 && burst.admitted == 2 && burst.rejected == 2 &&
            burst.done == 2 && burst.peak == 2, "pure burst ledgers");
    require(interleaved.offered == 4 && interleaved.admitted == 4 && interleaved.rejected == 0 &&
            interleaved.done == 4 && interleaved.peak == 1, "same offers different cadence");
    puts("PASS model cadence: four offers; burst=2 admitted, interleaved=4");
    return 0;
}

static int worker_limit(void)
{
    struct ledger q = { 0 };
    offer(&q);
    require(handoff(&q), "first modeled job occupies sole worker");
    offer(&q);
    require(q.waiting == 1 && q.waiting < WAIT_CAP && q.working == WORK_CAP &&
            !handoff(&q), "free waiting space does not free the worker");
    finish(&q);
    require(handoff(&q), "handoff feasible after actual worker completion");
    finish(&q);
    require(q.done == 2 && q.working == 0 && q.waiting == 0, "pure queue finally drains");
    puts("REJECT waiting-space conflation: waiting=1 of 2; worker still busy");
    return 242;
}

static int receipt_budget(void)
{
    const struct { unsigned connected, accepted, verified; } traces[] = {
        { 1, 5, 6 }, { 1, 6, 8 }, { 2, 7, 11 }
    };
    const unsigned deadline = 8;
    unsigned connect_ok = 0, accepted = 0, verified = 0;
    for (size_t k = 0; k < sizeof traces / sizeof traces[0]; ++k) {
        require(traces[k].connected < traces[k].accepted && traces[k].accepted < traces[k].verified,
                "fixed observer milestone ordering");
        connect_ok += traces[k].connected < deadline;
        accepted += traces[k].accepted < deadline;
        verified += traces[k].verified < deadline;
    }
    require(connect_ok == 3 && accepted == 3 && verified == 1,
            "same cutoff, three different evidence stages");
    puts("REJECT connect as result: three connect successes, one timely receipt");
    return 243;
}

int main(int argc, char **argv)
{
    require(argc == 2, "one fixed test mode only; no host, port, or workload arguments");
    if (strcmp(argv[1], "--owned-wave") == 0)
        return exercise(false);
    if (strcmp(argv[1], "--owned-interleave") == 0)
        return exercise(true);
    if (strcmp(argv[1], "--model-cadence") == 0)
        return model_cadence();
    if (strcmp(argv[1], "--stale-listener") == 0)
        return stale_listener();
    if (strcmp(argv[1], "--worker-limit") == 0)
        return worker_limit();
    if (strcmp(argv[1], "--receipt-budget") == 0)
        return receipt_budget();
    require(false, "unknown fixed mode");
    return EXIT_FAILURE;
}
