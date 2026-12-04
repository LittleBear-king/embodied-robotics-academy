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

enum { WIRE_PLAN = 4, WORD = 3, JOBS = 6, HORIZON = 8, WAIT_CAP = 2, BUDGET = 5 };
struct endpoint { int fd; struct sockaddr_in addr; };
struct link { int tx, rx; };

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
    sys_ok(close(fd) == 0, "close own fixture descriptor");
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
    sys_ok(r == 0, "query own socket address");
    require(len == sizeof a && loopback(&a), "only 127.0.0.1 ephemeral tuples");
    return a;
}

static struct endpoint make_local(void)
{
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, IPPROTO_TCP);
    sys_ok(fd >= 0, "make only own TCP socket");
    const struct sockaddr_in ask = {
        .sin_family = AF_INET, .sin_port = 0,
        .sin_addr = { .s_addr = htonl(INADDR_LOOPBACK) }
    };
    sys_ok(bind(fd, (const struct sockaddr *)&ask, sizeof ask) == 0, "bind own ephemeral port");
    return (struct endpoint){ fd, name(fd, false) };
}

static short wait_one(int fd, short interest)
{
    struct pollfd p = { .fd = fd, .events = interest, .revents = 0 };
    int r = poll(&p, 1, 5000);
    sys_ok(r >= 0, "bounded poll on own descriptor");
    require(r == 1 && (p.revents & POLLNVAL) == 0, "expected own progress");
    return p.revents;
}

static struct link make_link(void)
{
    struct endpoint listener = make_local(), sender = make_local();
    sys_ok(listen(listener.fd, 1) == 0, "listen on own loopback only");
    require(loopback(&listener.addr) && loopback(&sender.addr) &&
            !same(&listener.addr, &sender.addr), "only distinct own addresses");
    int r = connect(sender.fd, (const struct sockaddr *)&listener.addr, sizeof listener.addr);
    if (r != 0) {
        sys_ok(errno == EINPROGRESS, "connect only to self-owned listener");
        short ev = wait_one(sender.fd, POLLOUT);
        require((ev & (POLLOUT | POLLERR | POLLHUP)) != 0, "connect completion event");
        int err = -1;
        socklen_t size = sizeof err;
        sys_ok(getsockopt(sender.fd, SOL_SOCKET, SO_ERROR, &err, &size) == 0, "read connect result");
        require(size == sizeof err && err == 0, "own client actually connected");
    }
    short ev = wait_one(listener.fd, POLLIN);
    require((ev & POLLIN) != 0 && (ev & (POLLERR | POLLHUP)) == 0, "pending owned link");
    struct sockaddr_in observed = { 0 };
    socklen_t len = sizeof observed;
    int rx = accept4(listener.fd, (struct sockaddr *)&observed, &len, SOCK_CLOEXEC | SOCK_NONBLOCK);
    sys_ok(rx >= 0, "accept only at self-owned listener");
    if (len != sizeof observed || !same(&observed, &sender.addr)) {
        close_own(rx);
        require(false, "unmatched candidate closed before data I/O");
    }
    struct sockaddr_in local = name(rx, false), peer = name(sender.fd, true);
    require(same(&local, &listener.addr) && same(&peer, &listener.addr), "verify both fixture roles");
    close_own(listener.fd);
    return (struct link){ sender.fd, rx };
}

static void write_exact(int fd, const unsigned char *data, size_t size)
{
    while (size != 0) {
        ssize_t n = send(fd, data, size, MSG_NOSIGNAL);
        if (n < 0 && errno == EINTR)
            continue;
        require(n > 0 && (size_t)n <= size, "tiny fixture send advances");
        data += (size_t)n;
        size -= (size_t)n;
    }
}

static ssize_t read_piece(int fd, unsigned char *dest, size_t cap)
{
    require(cap != 0, "positive receive capacity");
    short ev = wait_one(fd, POLLIN);
    require((ev & (POLLIN | POLLHUP)) != 0 && (ev & POLLERR) == 0, "data or ordered EOF");
    ssize_t n;
    do {
        n = recv(fd, dest, cap, 0);
    } while (n < 0 && errno == EINTR);
    sys_ok(n >= 0, "read own link");
    require((size_t)n <= cap, "receive size within buffer");
    return n;
}

static void receive_word(int fd, unsigned char out[WORD])
{
    size_t used = 0;
    while (used < WORD) {
        ssize_t n = read_piece(fd, out + used, WORD - used);
        require(n > 0, "complete fixed fixture word");
        used += (size_t)n;
    }
}

static void end_write(int fd)
{
    sys_ok(shutdown(fd, SHUT_WR) == 0, "end own sending direction");
}

static void expect_eof(int fd)
{
    unsigned char b = 0;
    require(read_piece(fd, &b, 1) == 0, "actual EOF at the declared boundary");
}

struct wire_ledger { unsigned offered, verified, peak; };

static void offer(struct link c, struct wire_ledger *s)
{
    require(s->offered < WIRE_PLAN && s->verified <= s->offered, "fixed tiny workload");
    unsigned id = s->offered + 1;
    const unsigned char word[WORD] = { 'Q', (unsigned char)id, (unsigned char)(20 + id) };
    write_exact(c.tx, word, sizeof word);
    ++s->offered;
    unsigned outstanding = s->offered - s->verified;
    if (outstanding > s->peak)
        s->peak = outstanding;
}

static void confirm(struct link c, struct wire_ledger *s)
{
    require(s->verified < s->offered, "only confirm an actually offered identity");
    unsigned id = s->verified + 1;
    unsigned char req[WORD], back[WORD];
    receive_word(c.rx, req);
    require(req[0] == 'Q' && req[1] == id && req[2] == 20 + id, "check request identity and data");
    const unsigned char reply[WORD] = { 'R', req[1], (unsigned char)(req[2] + 1u) };
    write_exact(c.rx, reply, sizeof reply);
    receive_word(c.tx, back);
    require(back[0] == 'R' && back[1] == id && back[2] == 21 + id, "match complete business receipt");
    ++s->verified;
}

static int wire_run(bool batch, unsigned issued)
{
    require(issued == WIRE_PLAN || issued == 2, "fixed number of toy requests");
    struct link c = make_link();
    struct wire_ledger s = { 0 };
    for (unsigned k = 0; k < issued; ++k) {
        offer(c, &s);
        if (!batch)
            confirm(c, &s);
    }
    while (s.verified < s.offered)
        confirm(c, &s);
    end_write(c.tx);
    expect_eof(c.rx);
    end_write(c.rx);
    expect_eof(c.tx);
    close_own(c.rx);
    close_own(c.tx);
    require(s.offered == issued && s.verified == issued && s.peak == (batch ? issued : 1),
            "actual wire counters, results and peak");
    if (issued != WIRE_PLAN) {
        require(WIRE_PLAN - s.offered == 2, "unissued work remains in the planned denominator");
        puts("REJECT missing planned work: verified=2/4; two never offered");
        return 241;
    }
    if (batch)
        puts("PASS real microbatch: planned=4 verified=4 peak outstanding=4");
    else
        puts("PASS real serial: planned=4 verified=4 peak outstanding=1");
    return 0;
}

struct job { unsigned id, arrival, cost; };
enum phase { UNISSUED, WAITING, WORKING, DONE, REFUSED };
struct record { enum phase phase; unsigned finish; };
struct ledger { struct record row[JOBS]; };
struct summary {
    unsigned complete, timely, late, waiting, working, refused, unissued, p90;
};

static const struct job fixed[JOBS] = {
    { 1, 0, 4 }, { 2, 1, 1 }, { 3, 2, 2 }, { 4, 3, 1 }, { 5, 4, 3 }, { 6, 5, 1 }
};

static bool same_jobs(const struct job a[JOBS], const struct job b[JOBS])
{
    for (size_t k = 0; k < JOBS; ++k)
        if (a[k].id != b[k].id || a[k].arrival != b[k].arrival || a[k].cost != b[k].cost)
            return false;
    return true;
}

static struct ledger simulate(const struct job task[JOBS], unsigned slots)
{
    require(slots == 1 || slots == 2, "only two fixed model configurations");
    struct ledger log = { 0 };
    for (unsigned t = 0; t <= HORIZON; ++t) {
        unsigned active = 0, pending = 0;
        for (size_t k = 0; k < JOBS; ++k) {
            struct record *r = &log.row[k];
            if (r->phase == WORKING && r->finish == t)
                r->phase = DONE;
            active += r->phase == WORKING;
            pending += r->phase == WAITING;
        }
        for (size_t k = 0; k < JOBS && active < slots; ++k) {
            struct record *r = &log.row[k];
            if (r->phase == WAITING) {
                *r = (struct record){ WORKING, t + task[k].cost };
                ++active;
                --pending;
            }
        }
        for (size_t k = 0; k < JOBS; ++k) {
            struct record *r = &log.row[k];
            if (task[k].arrival != t)
                continue;
            require(task[k].id == k + 1 && task[k].cost != 0 && r->phase == UNISSUED,
                    "one fixed arrival per planned identity");
            if (active < slots) {
                *r = (struct record){ WORKING, t + task[k].cost };
                ++active;
            } else if (pending < WAIT_CAP) {
                r->phase = WAITING;
                ++pending;
            } else {
                r->phase = REFUSED;
            }
        }
        require(active <= slots && pending <= WAIT_CAP, "bounded model during every tick");
    }
    return log;
}

static bool timely(const struct job *j, const struct record *r)
{
    return r->phase == DONE && r->finish >= j->arrival && r->finish - j->arrival < BUDGET;
}

static struct summary summarize(const struct job tasks[JOBS], struct ledger l)
{
    struct summary s = { 0 };
    unsigned duration[JOBS] = { 0 };
    for (size_t k = 0; k < JOBS; ++k) {
        struct record *r = &l.row[k];
        switch (r->phase) {
        case DONE: {
            require(r->finish >= tasks[k].arrival, "nonnegative measured model duration");
            unsigned d = r->finish - tasks[k].arrival;
            unsigned m = s.complete;
            while (m > 0 && duration[m - 1] > d) {
                duration[m] = duration[m - 1];
                --m;
            }
            duration[m] = d;
            ++s.complete;
            if (timely(&tasks[k], r))
                ++s.timely;
            else
                ++s.late;
            break;
        }
        case WAITING: ++s.waiting; break;
        case WORKING: ++s.working; break;
        case REFUSED: ++s.refused; break;
        case UNISSUED: ++s.unissued; break;
        }
    }
    require(s.complete == s.timely + s.late &&
            JOBS == s.complete + s.waiting + s.working + s.refused + s.unissued,
            "finite cohort conservation");
    if (s.complete != 0) {
        unsigned rank = (9 * s.complete + 9) / 10;
        s.p90 = duration[rank - 1];
    }
    return s;
}

static int matched(void)
{
    struct job b[JOBS];
    memcpy(b, fixed, sizeof b);
    require(same_jobs(b, fixed), "one variable only in the matched comparison");
    struct ledger a = simulate(fixed, 1), b_result = simulate(b, 2);
    require(a.row[0].finish == 4 && a.row[1].finish == 5 && a.row[2].finish == 7 &&
            a.row[3].phase == REFUSED && a.row[4].phase == WORKING && a.row[5].phase == WAITING,
            "exact one-slot trace");
    struct summary sa = summarize(fixed, a), sb = summarize(b, b_result);
    require(sa.complete == 3 && sa.timely == 2 && sa.late == 1 && sa.refused == 1 &&
            sa.working == 1 && sa.waiting == 1 && sa.unissued == 0 && sa.p90 == 5,
            "one-slot cohort and completed-only P90");
    require(sb.complete == 6 && sb.timely == 6 && sb.refused == 0 && sb.p90 == 4,
            "two-slot cohort and completed-only P90");
    puts("PASS matched model: timely=2/6 vs 6/6; completion P90=5 vs 4");
    return 0;
}

static int survivors(void)
{
    struct ledger a = { 0 }, b = { 0 };
    for (size_t k = 0; k < JOBS; ++k) {
        b.row[k] = (struct record){ DONE, fixed[k].arrival + 2 };
        if (k < 3)
            a.row[k] = b.row[k];
    }
    a.row[3].phase = REFUSED;
    a.row[4].phase = WORKING;
    a.row[5].phase = WAITING;
    struct summary x = summarize(fixed, a), y = summarize(fixed, b);
    require(x.p90 == 2 && y.p90 == 2 && x.timely == 3 && y.timely == 6 &&
            x.working == 1 && x.waiting == 1 && x.refused == 1,
            "same observed tail cannot replace the planned cohort");
    puts("REJECT completed-only: equal P90=2; timely=3/6 vs 6/6");
    return 242;
}

static int different(void)
{
    struct job changed[JOBS];
    memcpy(changed, fixed, sizeof changed);
    require(same_jobs(changed, fixed), "same cohort before the single change");
    ++changed[1].cost;
    require(!same_jobs(changed, fixed), "reject causal contrast with incompatible workload");
    puts("REJECT comparison: one work cost changed");
    return 243;
}

static int deadline(void)
{
    const struct job j = { 1, 1, 1 };
    const struct record earlier = { DONE, 5 }, exact = { DONE, 6 }, later = { DONE, 7 };
    require(timely(&j, &earlier) && !timely(&j, &exact) && !timely(&j, &later) &&
            exact.phase == DONE, "business window is exclusive, completion remains a fact");
    puts("REJECT deadline equality: complete but not timely");
    return 244;
}

int main(int argc, char **argv)
{
    require(argc == 2, "one fixed case; no address, count, concurrency, or payload arguments");
    if (strcmp(argv[1], "--wire-serial") == 0)
        return wire_run(false, WIRE_PLAN);
    if (strcmp(argv[1], "--wire-batch") == 0)
        return wire_run(true, WIRE_PLAN);
    if (strcmp(argv[1], "--matched-model") == 0)
        return matched();
    if (strcmp(argv[1], "--missing-planned") == 0)
        return wire_run(true, 2);
    if (strcmp(argv[1], "--survivors") == 0)
        return survivors();
    if (strcmp(argv[1], "--different-input") == 0)
        return different();
    if (strcmp(argv[1], "--deadline-tie") == 0)
        return deadline();
    require(false, "unknown fixed mode");
    return EXIT_FAILURE;
}
