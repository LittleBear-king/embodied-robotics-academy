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

enum { LINK_CAP = 2, INPUT_CAP = 4, REPLY_SIZE = 2 };
enum { AGAIN = -1 };
struct endpoint { int fd; struct sockaddr_in addr; };
struct service { struct endpoint listener; bool accepting; size_t live; };
struct link { int client, server; };
struct exchange {
    unsigned char input[INPUT_CAP], reply[REPLY_SIZE];
    size_t used, sent;
    bool input_end, ready, valid, output_end;
};

static const unsigned char simple[] = { 'A', 'B', 'C' };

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
    sys_ok(r == 0, "inspect own TCP tuple");
    require(len == sizeof a && loopback(&a), "fixed 127.0.0.1 and nonzero ephemeral port");
    return a;
}

static struct endpoint own_endpoint(void)
{
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, IPPROTO_TCP);
    sys_ok(fd >= 0, "create own ephemeral socket");
    const struct sockaddr_in a = {
        .sin_family = AF_INET, .sin_port = 0,
        .sin_addr = { .s_addr = htonl(INADDR_LOOPBACK) }
    };
    sys_ok(bind(fd, (const struct sockaddr *)&a, sizeof a) == 0, "bind self-owned loopback");
    return (struct endpoint){ fd, name(fd, false) };
}

static short wait_one(int fd, short interest)
{
    struct pollfd p = { .fd = fd, .events = interest, .revents = 0 };
    int r = poll(&p, 1, 5000);
    sys_ok(r >= 0, "bounded wait on owned endpoint");
    require(r == 1 && (p.revents & POLLNVAL) == 0, "expected owned socket event");
    return p.revents;
}

static struct service start_service(void)
{
    struct service s = { own_endpoint(), true, 0 };
    sys_ok(listen(s.listener.fd, LINK_CAP) == 0, "listen only on own held address");
    return s;
}

static bool admit_owned(struct service *s, struct link *out)
{
    if (!s->accepting)
        return false; /* Never connects to a released address. */
    require(s->live < LINK_CAP, "test fixture only admits two owned connections");
    struct endpoint src = own_endpoint();
    require(loopback(&s->listener.addr) && loopback(&src.addr) &&
            !same(&src.addr, &s->listener.addr), "connect only the reserved own endpoint");
    int r = connect(src.fd, (const struct sockaddr *)&s->listener.addr, sizeof s->listener.addr);
    if (r != 0) {
        sys_ok(errno == EINPROGRESS, "connect own pair");
        short ev = wait_one(src.fd, POLLOUT);
        require((ev & (POLLOUT | POLLERR | POLLHUP)) != 0, "connect completion event");
        int err = -1;
        socklen_t len = sizeof err;
        sys_ok(getsockopt(src.fd, SOL_SOCKET, SO_ERROR, &err, &len) == 0, "get connect result");
        require(len == sizeof err && err == 0, "own connect actually successful");
    }
    short ev = wait_one(s->listener.fd, POLLIN);
    require((ev & POLLIN) != 0 && (ev & (POLLERR | POLLHUP)) == 0, "owned accept opportunity");
    struct sockaddr_in peer = { 0 };
    socklen_t len = sizeof peer;
    int dst = accept4(s->listener.fd, (struct sockaddr *)&peer, &len, SOCK_NONBLOCK | SOCK_CLOEXEC);
    sys_ok(dst >= 0, "accept preselected local client");
    if (len != sizeof peer || !same(&peer, &src.addr)) {
        close_own(dst);
        require(false, "unexpected peer closed before any payload I/O");
    }
    struct sockaddr_in server = name(dst, false), remote = name(src.fd, true);
    require(same(&server, &s->listener.addr) && same(&remote, &s->listener.addr),
            "verified owned endpoints before sending data");
    *out = (struct link){ src.fd, dst };
    ++s->live;
    return true;
}

static void stop_intake(struct service *s)
{
    require(s->accepting && s->listener.fd >= 0, "intake still held");
    s->accepting = false;
    close_own(s->listener.fd);
    s->listener.fd = -1;
}

static void release_link(struct service *s, struct link c)
{
    require(!s->accepting && s->live > 0, "only release our admitted link after closing intake");
    close_own(c.server);
    close_own(c.client);
    --s->live;
}

static void write_known(int fd, const unsigned char *data, size_t wanted)
{
    while (wanted != 0) {
        ssize_t n = send(fd, data, wanted, MSG_NOSIGNAL);
        if (n < 0 && errno == EINTR)
            continue;
        require(n > 0 && (size_t)n <= wanted, "send only fixed fixture data");
        data += (size_t)n;
        wanted -= (size_t)n;
    }
}

static void stop_write(int fd)
{
    sys_ok(shutdown(fd, SHUT_WR) == 0, "end only own writing direction");
}

static void wait_read(int fd)
{
    short ev = wait_one(fd, POLLIN);
    require((ev & (POLLIN | POLLHUP)) != 0 && (ev & POLLERR) == 0,
            "ordinary data or orderly EOF expected");
}

static ssize_t read_now(int fd, unsigned char *out, size_t cap)
{
    require(cap != 0, "positive-capacity read");
    ssize_t n;
    do {
        n = recv(fd, out, cap, 0);
    } while (n < 0 && errno == EINTR);
    if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK))
        return AGAIN;
    sys_ok(n >= 0, "read owned link");
    return n;
}

static void read_input(int fd, struct exchange *x, size_t stop)
{
    require(x->used <= stop && stop <= sizeof x->input && !x->input_end, "bounded fixture prefix");
    while (x->used < stop) {
        wait_read(fd);
        ssize_t n = read_now(fd, x->input + x->used, stop - x->used);
        require(n > 0 && (size_t)n <= stop - x->used, "input prefix arrives as checked bytes");
        x->used += (size_t)n;
    }
}

static bool input_tail_now(int fd, struct exchange *x)
{
    unsigned char none = 0;
    ssize_t n = read_now(fd, &none, 1);
    require(n == 0 || n == AGAIN, "no bytes beyond this bounded fixture prefix");
    if (n == 0)
        x->input_end = true;
    return x->input_end;
}

static bool prepare_reply(struct exchange *x)
{
    if (!x->input_end || x->ready)
        return false;
    x->valid = x->used == sizeof simple && memcmp(x->input, simple, sizeof simple) == 0;
    x->reply[0] = (unsigned char)(x->valid ? 'O' : 'N');
    x->reply[1] = (unsigned char)(x->valid ? 'K' : 'O');
    x->ready = true;
    return true;
}

static void send_piece(int fd, struct exchange *x)
{
    require(x->ready && !x->output_end && x->sent < REPLY_SIZE, "known one-byte output step");
    write_known(fd, &x->reply[x->sent], 1);
    ++x->sent; /* Here exactly one was accepted; never advance on failure. */
}

static bool seal_output(int fd, struct exchange *x)
{
    if (!x->input_end || !x->ready || x->sent != REPLY_SIZE || x->output_end)
        return false;
    stop_write(fd);
    x->output_end = true;
    return true;
}

static void client_byte(int fd, unsigned char want)
{
    unsigned char actual = 0;
    wait_read(fd);
    require(read_now(fd, &actual, 1) == 1 && actual == want, "client gets actual expected reply byte");
}

static void client_end(int fd)
{
    unsigned char extra = 0;
    wait_read(fd);
    require(read_now(fd, &extra, 1) == 0, "real reply EOF, no stray bytes");
}

static void drain_exchange(struct link c, struct exchange *x, bool valid)
{
    wait_read(c.server);
    require(input_tail_now(c.server, x) && prepare_reply(x) && x->valid == valid, "true request tail and policy");
    send_piece(c.server, x);
    send_piece(c.server, x);
    require(seal_output(c.server, x), "seal only locally emptied output");
    client_byte(c.client, (unsigned char)(valid ? 'O' : 'N'));
    client_byte(c.client, (unsigned char)(valid ? 'K' : 'O'));
    client_end(c.client);
}

static int graceful(void)
{
    struct service s = start_service();
    struct link c, unattached = { -1, -1 };
    require(admit_owned(&s, &c), "first authorized fixture link");
    struct exchange x = { 0 };
    write_known(c.client, simple, 1);
    read_input(c.server, &x, 1);
    stop_intake(&s);
    require(!admit_owned(&s, &unattached) && unattached.client == -1 &&
            unattached.server == -1 && s.live == 1, "policy rejects new admission without network");
    write_known(c.client, simple + 1, 2);
    stop_write(c.client);
    read_input(c.server, &x, sizeof simple);
    drain_exchange(c, &x, true);
    release_link(&s, c);
    require(s.live == 0 && s.listener.fd == -1, "all owned references released");
    puts("PASS graceful: admission closed; request ABC/EOF; reply O,K/EOF");
    return 0;
}

static int two_live(void)
{
    struct service s = start_service();
    struct link a, b;
    require(admit_owned(&s, &a) && admit_owned(&s, &b) && s.live == 2, "two old owned links");
    stop_intake(&s);
    const struct link pairs[] = { b, a };
    for (size_t k = 0; k < sizeof pairs / sizeof pairs[0]; ++k) {
        struct exchange x = { 0 };
        write_known(pairs[k].client, simple, sizeof simple);
        stop_write(pairs[k].client);
        read_input(pairs[k].server, &x, sizeof simple);
        drain_exchange(pairs[k], &x, true);
        release_link(&s, pairs[k]);
        require(s.live == LINK_CAP - k - 1, "separate resource accounted for each admitted link");
    }
    puts("PASS live links: two owned connections drain after listener close");
    return 0;
}

enum fixture { SHORT, LATE_EOF, EARLY_SEAL, EXTRA };

static int refusal(enum fixture which)
{
    const unsigned char trailer[] = { 'A', 'B', 'C', 'Z' };
    struct service s = start_service();
    struct link c;
    require(admit_owned(&s, &c), "owned link for rejection");
    stop_intake(&s);
    struct exchange x = { 0 };
    size_t supplied = which == SHORT ? 2 : (which == EXTRA ? sizeof trailer : sizeof simple);
    write_known(c.client, which == EXTRA ? trailer : simple, supplied);
    if (which != LATE_EOF)
        stop_write(c.client);
    read_input(c.server, &x, supplied);
    if (which == LATE_EOF) {
        require(!input_tail_now(c.server, &x) && !prepare_reply(&x) &&
                !x.ready && x.sent == 0, "EAGAIN cannot finalize complete-looking input");
        stop_write(c.client);
    }
    if (which == EARLY_SEAL) {
        wait_read(c.server);
        require(input_tail_now(c.server, &x) && prepare_reply(&x) && x.valid, "complete input before output");
        send_piece(c.server, &x);
        require(!seal_output(c.server, &x) && x.sent == 1 && !x.output_end, "one unsent response byte");
        client_byte(c.client, 'O');
        unsigned char b = 0;
        require(read_now(c.client, &b, 1) == AGAIN, "not EOF before remaining output");
        send_piece(c.server, &x);
        require(seal_output(c.server, &x), "both response bytes sent");
        client_byte(c.client, 'K');
        client_end(c.client);
    } else {
        drain_exchange(c, &x, which == LATE_EOF);
    }
    release_link(&s, c);
    require(s.live == 0, "rejection also returns owned endpoints");
    if (which == SHORT) {
        puts("REJECT short input: two bytes and EOF; clean NO reply");
        return 241;
    }
    if (which == LATE_EOF) {
        puts("REJECT missing tail: EAGAIN; preparation waits for input EOF");
        return 242;
    }
    if (which == EARLY_SEAL) {
        puts("REJECT early write seal: one response byte pending; recovered in order");
        return 243;
    }
    puts("REJECT trailing input: four bytes and EOF; clean NO reply");
    return 246;
}

struct facts { bool accepting, input_end, output_end, peer_confirmed; size_t queued; };
enum plan { DRAIN, RELEASE, FORCE };

static enum plan decide(struct facts f, unsigned now, unsigned end)
{
    if (now >= end)
        return FORCE;
    return !f.accepting && f.input_end && f.output_end && f.queued == 0 ? RELEASE : DRAIN;
}

static int exit_ledger(void)
{
    struct facts f = { true, false, false, false, 2 };
    require(decide(f, 100, 110) == DRAIN, "cannot release while intake open");
    f.accepting = false;
    require(decide(f, 102, 110) == DRAIN, "stopping intake alone does not release");
    f.input_end = true;
    --f.queued;
    require(decide(f, 105, 110) == DRAIN, "the remaining response is still owned");
    --f.queued;
    require(decide(f, 106, 110) == DRAIN, "local queue emptiness is not output ending");
    f.output_end = true;
    require(decide(f, 107, 110) == RELEASE, "local drain evidence is ready before deadline");
    puts("PASS model: stop intake -> input end -> write drain -> half-close -> release");
    return 0;
}

static int deadline(void)
{
    const struct facts f = { false, false, false, false, 1 };
    require(decide(f, 109, 110) == DRAIN && decide(f, 110, 110) == FORCE &&
            !f.input_end && !f.output_end && f.queued == 1, "expiry does not erase missing evidence");
    puts("REJECT deadline: missing input end plus one queued byte; forced is not drained");
    return 244;
}

static int peer_confirmation(void)
{
    struct facts observed = { false, true, true, false, 0 };
    require(decide(observed, 107, 110) == RELEASE && !observed.peer_confirmed,
            "local legality to release is not remote application confirmation");
    observed.peer_confirmed = true;
    require(decide(observed, 107, 110) == RELEASE,
            "peer receipt dimension changes without changing local drain");
    puts("REJECT confirmation claim: local drain does not prove peer business receipt");
    return 245;
}

int main(int argc, char **argv)
{
    require(argc == 2, "one fixed mode; no target, address, or payload arguments");
    if (strcmp(argv[1], "--graceful") == 0)
        return graceful();
    if (strcmp(argv[1], "--two-live") == 0)
        return two_live();
    if (strcmp(argv[1], "--exit-ledger") == 0)
        return exit_ledger();
    if (strcmp(argv[1], "--short-input") == 0)
        return refusal(SHORT);
    if (strcmp(argv[1], "--missing-tail") == 0)
        return refusal(LATE_EOF);
    if (strcmp(argv[1], "--early-seal") == 0)
        return refusal(EARLY_SEAL);
    if (strcmp(argv[1], "--deadline") == 0)
        return deadline();
    if (strcmp(argv[1], "--peer-confirmation") == 0)
        return peer_confirmation();
    if (strcmp(argv[1], "--trailing-input") == 0)
        return refusal(EXTRA);
    require(false, "unknown fixed mode");
    return EXIT_FAILURE;
}
