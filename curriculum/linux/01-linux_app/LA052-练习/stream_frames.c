#define _GNU_SOURCE
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

enum { FRAME_SIZE = 4, FRAME_COUNT = 3, ESCAPE = 0x5c, DELIMITER = 0x0a };
enum status { MORE, DONE, UNTERMINATED, DANGLING, BAD_ESCAPE, SIZE_LIMIT, FRAME_LIMIT };

struct frame {
    unsigned char data[FRAME_SIZE];
    size_t length;
};

struct decoder {
    struct frame frames[FRAME_COUNT];
    struct frame current;
    size_t count, seen;
    bool escaped;
    enum status status;
};

struct local {
    int fd;
    struct sockaddr_in address;
};

struct pair {
    int send_fd, read_fd;
};

static const unsigned char wire[] = {
    'A', ESCAPE, 'n', 'B', ESCAPE, ESCAPE, DELIMITER, DELIMITER,
    'X', 0, 'Y', DELIMITER
};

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
    sys_ok(close(fd) == 0, "close own TCP fd");
}

static void add_decoded(struct decoder *d, unsigned char b)
{
    if (d->current.length == FRAME_SIZE) {
        d->status = SIZE_LIMIT;
        return;
    }
    d->current.data[d->current.length++] = b;
}

static void decode(struct decoder *d, const unsigned char *bytes, size_t size)
{
    for (size_t i = 0; i < size && d->status == MORE; ++i) {
        const unsigned char b = bytes[i];
        ++d->seen;
        if (d->escaped) {
            d->escaped = false;
            if (b == 'n')
                add_decoded(d, DELIMITER);
            else if (b == ESCAPE)
                add_decoded(d, ESCAPE);
            else
                d->status = BAD_ESCAPE;
        } else if (b == ESCAPE) {
            d->escaped = true;
        } else if (b == DELIMITER) {
            if (d->count == FRAME_COUNT) {
                d->status = FRAME_LIMIT;
            } else {
                d->frames[d->count++] = d->current;
                d->current = (struct frame){ { 0 }, 0 };
            }
        } else {
            add_decoded(d, b);
        }
    }
}

static void at_eof(struct decoder *d)
{
    if (d->status != MORE)
        return;
    if (d->escaped)
        d->status = DANGLING;
    else if (d->current.length != 0)
        d->status = UNTERMINATED;
    else
        d->status = DONE;
}

static void check_valid(const struct decoder *d)
{
    static const unsigned char first[] = { 'A', DELIMITER, 'B', ESCAPE };
    static const unsigned char third[] = { 'X', 0, 'Y' };
    require(d->status == DONE && d->seen == sizeof wire && d->count == FRAME_COUNT,
            "three complete frames and exact wire size");
    require(d->frames[0].length == sizeof first &&
            memcmp(d->frames[0].data, first, sizeof first) == 0, "escaped first frame");
    require(d->frames[1].length == 0, "explicit empty frame");
    require(d->frames[2].length == sizeof third &&
            memcmp(d->frames[2].data, third, sizeof third) == 0, "binary third frame");
}

static bool owned_loopback(const struct sockaddr_in *a)
{
    return a->sin_family == AF_INET && a->sin_port != 0 &&
           a->sin_addr.s_addr == htonl(INADDR_LOOPBACK);
}

static bool matches(const struct sockaddr_in *a, const struct sockaddr_in *b)
{
    return owned_loopback(a) && owned_loopback(b) &&
           a->sin_port == b->sin_port && a->sin_addr.s_addr == b->sin_addr.s_addr;
}

static struct sockaddr_in socket_name(int fd, bool peer)
{
    struct sockaddr_in a = { 0 };
    socklen_t len = sizeof a;
    int r = peer ? getpeername(fd, (struct sockaddr *)&a, &len)
                 : getsockname(fd, (struct sockaddr *)&a, &len);
    sys_ok(r == 0, "read own socket tuple");
    require(len == sizeof a && owned_loopback(&a), "fixed loopback socket name");
    return a;
}

static struct local local_bind(void)
{
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, IPPROTO_TCP);
    sys_ok(fd >= 0, "create own TCP socket");
    const struct sockaddr_in want = {
        .sin_family = AF_INET, .sin_port = 0,
        .sin_addr = { .s_addr = htonl(INADDR_LOOPBACK) }
    };
    sys_ok(bind(fd, (const struct sockaddr *)&want, sizeof want) == 0, "bind own ephemeral port");
    return (struct local){ fd, socket_name(fd, false) };
}

static short readiness(int fd, short events)
{
    struct pollfd p = { .fd = fd, .events = events, .revents = 0 };
    int n = poll(&p, 1, 5000);
    sys_ok(n >= 0, "poll own socket");
    require(n == 1 && (p.revents & POLLNVAL) == 0, "own socket activity not observed");
    return p.revents;
}

static struct pair make_pair(void)
{
    struct local server = local_bind(), client = local_bind();
    sys_ok(listen(server.fd, 1) == 0, "listen on own temporary endpoint");
    require(owned_loopback(&server.address) && !matches(&server.address, &client.address),
            "connect only to the distinct, reserved loopback endpoint");
    int r = connect(client.fd, (const struct sockaddr *)&server.address, sizeof server.address);
    if (r != 0) {
        sys_ok(errno == EINPROGRESS, "connect to own temporary listener");
        short ev = readiness(client.fd, POLLOUT);
        require((ev & (POLLOUT | POLLERR | POLLHUP)) != 0, "connect completion event");
        int error = -1;
        socklen_t size = sizeof error;
        sys_ok(getsockopt(client.fd, SOL_SOCKET, SO_ERROR, &error, &size) == 0, "SO_ERROR");
        require(size == sizeof error && error == 0, "own TCP connect completed");
    }
    short ev = readiness(server.fd, POLLIN);
    require((ev & POLLIN) != 0 && (ev & (POLLHUP | POLLERR)) == 0, "own listener can accept");
    struct sockaddr_in peer = { 0 };
    socklen_t len = sizeof peer;
    int accepted = accept4(server.fd, (struct sockaddr *)&peer, &len, SOCK_CLOEXEC | SOCK_NONBLOCK);
    sys_ok(accepted >= 0, "accept our own test peer");
    if (len != sizeof peer || !matches(&peer, &client.address)) {
        close_own(accepted);
        require(false, "unexpected peer closed without any stream I/O");
    }
    struct sockaddr_in receiver = socket_name(accepted, false);
    struct sockaddr_in sender_peer = socket_name(client.fd, true);
    require(matches(&receiver, &server.address) && matches(&sender_peer, &server.address),
            "both connected tuples match the owned endpoints");
    close_own(server.fd);
    return (struct pair){ client.fd, accepted };
}

static void send_all(int fd, const unsigned char *bytes, size_t size)
{
    while (size != 0) {
        ssize_t n = send(fd, bytes, size, MSG_NOSIGNAL);
        if (n < 0 && errno == EINTR)
            continue;
        require(n > 0 && (size_t)n <= size, "tiny owned send must advance");
        bytes += (size_t)n;
        size -= (size_t)n;
    }
}

static struct pair fixed_stream(const unsigned char *bytes, size_t size, bool multiple)
{
    struct pair p = make_pair();
    if (multiple) {
        for (size_t i = 0; i < size;) {
            size_t chunk = i == 0 || size - i == 1 ? 1 : 2;
            send_all(p.send_fd, bytes + i, chunk);
            i += chunk;
        }
    } else {
        send_all(p.send_fd, bytes, size);
    }
    sys_ok(shutdown(p.send_fd, SHUT_WR) == 0, "finish own sending");
    return p;
}

static size_t read_chunk(int fd, unsigned char *bytes, size_t size)
{
    require(size != 0, "only positive length reads");
    short ev = readiness(fd, POLLIN);
    require((ev & (POLLIN | POLLHUP)) != 0 && (ev & POLLERR) == 0, "expect readable data or EOF");
    ssize_t n;
    do {
        n = recv(fd, bytes, size, 0);
    } while (n < 0 && errno == EINTR);
    sys_ok(n >= 0, "recv from owned sender");
    require((size_t)n <= size, "returned size fits requested capacity");
    return (size_t)n;
}

static void end_pair(struct pair p)
{
    close_own(p.read_fd);
    close_own(p.send_fd);
}

static struct decoder small_reads(const unsigned char *bytes, size_t size,
                                  size_t cap, size_t *positives)
{
    struct pair p = fixed_stream(bytes, size, false);
    unsigned char buf[3];
    require(cap != 0 && cap <= sizeof buf, "fixed bounded receive capacity");
    struct decoder d = { 0 };
    *positives = 0;
    while (d.status == MORE) {
        size_t n = read_chunk(p.read_fd, buf, cap);
        if (n == 0) {
            at_eof(&d);
        } else {
            ++*positives;
            decode(&d, buf, n);
        }
    }
    end_pair(p);
    return d;
}

static int bytewise(void)
{
    size_t reads;
    struct decoder d = small_reads(wire, sizeof wire, 1, &reads);
    require(reads == sizeof wire, "exactly twelve positive one-byte reads");
    check_valid(&d);
    puts("PASS TCP bytewise: 12 positive reads -> frame lengths 4,0,3");
    return 0;
}

static int batch(void)
{
    struct pair p = fixed_stream(wire, sizeof wire, true);
    unsigned char staging[32];
    size_t used = 0;
    for (;;) {
        require(used < sizeof staging, "fixed test staging cap");
        size_t n = read_chunk(p.read_fd, staging + used, sizeof staging - used);
        if (n == 0)
            break;
        used += n;
    }
    end_pair(p);
    require(used == sizeof wire && memcmp(staging, wire, sizeof wire) == 0, "transported wire exact");
    struct decoder d = { 0 };
    decode(&d, staging, used);
    at_eof(&d);
    check_valid(&d);
    puts("PASS TCP batch: several sends, one decoder batch -> lengths 4,0,3");
    return 0;
}

static int all_splits(void)
{
    const uint32_t limit = UINT32_C(1) << (sizeof wire - 1);
    require(limit == 2048, "cap pure partition combinations");
    for (uint32_t mask = 0; mask < limit; ++mask) {
        struct decoder d = { 0 };
        size_t start = 0;
        for (size_t i = 0; i + 1 < sizeof wire; ++i) {
            if ((mask & (UINT32_C(1) << i)) != 0) {
                decode(&d, wire + start, i + 1 - start);
                start = i + 1;
            }
        }
        decode(&d, wire + start, sizeof wire - start);
        at_eof(&d);
        check_valid(&d);
    }
    puts("PASS decoder: all 2048 partitions agree");
    return 0;
}

static int empty_stream(void)
{
    size_t reads;
    struct decoder d = small_reads(NULL, 0, 1, &reads);
    require(d.status == DONE && d.count == 0 && d.seen == 0 && reads == 0,
            "real EOF on empty stream does not produce a record");
    puts("PASS empty stream: true EOF, zero frames");
    return 0;
}

static int unframed(void)
{
    const unsigned char a[] = { 'A' }, bc[] = { 'B', 'C' };
    const unsigned char ab[] = { 'A', 'B' }, c[] = { 'C' };
    unsigned char first[sizeof a + sizeof bc], second[sizeof ab + sizeof c];
    memcpy(first, a, sizeof a);
    memcpy(first + sizeof a, bc, sizeof bc);
    memcpy(second, ab, sizeof ab);
    memcpy(second + sizeof ab, c, sizeof c);
    require(sizeof a != sizeof ab && sizeof first == sizeof second &&
            memcmp(first, second, sizeof first) == 0, "distinct boundaries, identical stream");
    puts("REJECT unframed: A|BC and AB|C both become ABC");
    return 241;
}

static int rejected(const char *mode)
{
    static const struct {
        const char *key, *line;
        int code;
        unsigned char wire[8];
        size_t size, seen, frames, incomplete_len;
        enum status status;
    } cases[] = {
        { "--unterminated", "REJECT missing delimiter: EOF; one prior frame", 242,
          { 'Z', DELIMITER, 'A' }, 3, 3, 1, 1, UNTERMINATED },
        { "--dangling", "REJECT dangling escape: EOF; one prior frame", 243,
          { 'Z', DELIMITER, 'A', ESCAPE }, 4, 4, 1, 1, DANGLING },
        { "--bad-escape", "REJECT unknown escape: no current frame emitted", 244,
          { 'Z', DELIMITER, 'A', ESCAPE, 'x', DELIMITER }, 6, 5, 1, 1, BAD_ESCAPE },
        { "--decoded-limit", "REJECT decoded length 5: capacity 4; no frame", 245,
          { 'A', ESCAPE, 'n', 'B', ESCAPE, ESCAPE, 'C', DELIMITER }, 8, 7, 0, 4, SIZE_LIMIT },
        { "--frame-budget", "REJECT fourth empty frame: three-frame limit", 246,
          { DELIMITER, DELIMITER, DELIMITER, DELIMITER }, 4, 4, 3, 0, FRAME_LIMIT }
    };
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        if (strcmp(mode, cases[i].key) != 0)
            continue;
        size_t reads;
        struct decoder d = small_reads(cases[i].wire, cases[i].size, 3, &reads);
        require(reads > 0 && d.status == cases[i].status && d.seen == cases[i].seen &&
                d.count == cases[i].frames && d.current.length == cases[i].incomplete_len,
                "wrong failure reason, visited prefix, or partial-frame commitment");
        if (d.count == 1)
            require(d.frames[0].length == 1 && d.frames[0].data[0] == 'Z', "keep only earlier frame");
        if (d.count == FRAME_COUNT)
            for (size_t k = 0; k < d.count; ++k)
                require(d.frames[k].length == 0, "all accepted prefix frames really empty");
        puts(cases[i].line);
        return cases[i].code;
    }
    require(false, "unknown fixed mode");
    return EXIT_FAILURE;
}

int main(int argc, char **argv)
{
    require(argc == 2, "supply one predefined mode; no addresses or payload arguments");
    if (strcmp(argv[1], "--bytewise") == 0)
        return bytewise();
    if (strcmp(argv[1], "--batch") == 0)
        return batch();
    if (strcmp(argv[1], "--all-splits") == 0)
        return all_splits();
    if (strcmp(argv[1], "--empty-stream") == 0)
        return empty_stream();
    if (strcmp(argv[1], "--unframed") == 0)
        return unframed();
    return rejected(argv[1]);
}
