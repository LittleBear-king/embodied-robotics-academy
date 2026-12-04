#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

struct endpoint {
    int fd;
    struct sockaddr_in local;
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

static void close_owned(int fd)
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
    return a->sin_family == b->sin_family && a->sin_port == b->sin_port &&
           a->sin_addr.s_addr == b->sin_addr.s_addr;
}

static struct sockaddr_in socket_address(int fd, bool peer)
{
    struct sockaddr_in a = { 0 };
    socklen_t len = sizeof a;
    int r = peer ? getpeername(fd, (struct sockaddr *)&a, &len)
                 : getsockname(fd, (struct sockaddr *)&a, &len);
    sys_ok(r == 0, peer ? "getpeername" : "getsockname");
    require(len == sizeof a && loopback(&a), "only the fixed loopback address is allowed");
    return a;
}

static struct endpoint bind_local(void)
{
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, IPPROTO_TCP);
    sys_ok(fd >= 0, "create own TCP socket");
    const struct sockaddr_in ask = {
        .sin_family = AF_INET, .sin_port = 0,
        .sin_addr = { .s_addr = htonl(INADDR_LOOPBACK) }
    };
    sys_ok(bind(fd, (const struct sockaddr *)&ask, sizeof ask) == 0,
           "bind our own loopback ephemeral port");
    return (struct endpoint){ fd, socket_address(fd, false) };
}

static void start_listening(const struct endpoint *server)
{
    sys_ok(listen(server->fd, 4) == 0, "listen only on our reserved loopback port");
}

static short poll_one(int fd, short events, int timeout)
{
    struct pollfd p = { .fd = fd, .events = events, .revents = 0 };
    int r = poll(&p, 1, timeout);
    sys_ok(r >= 0, "poll owned TCP socket");
    require((r == 0 && p.revents == 0) ||
            (r == 1 && p.revents != 0 && (p.revents & POLLNVAL) == 0),
            "invalid poll result");
    return p.revents;
}

static int socket_error(int fd)
{
    int value = -1;
    socklen_t size = sizeof value;
    sys_ok(getsockopt(fd, SOL_SOCKET, SO_ERROR, &value, &size) == 0, "get connect result");
    require(size == sizeof value && value >= 0, "unexpected SO_ERROR");
    return value;
}

static int join_local(const struct endpoint *client, const struct endpoint *server)
{
    require(loopback(&client->local) && loopback(&server->local) &&
            !same(&client->local, &server->local), "connect only to own distinct loopback endpoint");
    int r = connect(client->fd, (const struct sockaddr *)&server->local, sizeof server->local);
    if (r == 0)
        return 0;  /* synchronous completion is also valid */
    int first_error = errno;
    if (first_error != EINPROGRESS)
        return first_error;
    short ev = poll_one(client->fd, POLLOUT, 5000);
    require((ev & (POLLOUT | POLLERR | POLLHUP)) != 0, "connect completion not observed");
    return socket_error(client->fd);  /* readiness alone is not success */
}

static int state(int fd)
{
    struct tcp_info info = { 0 };
    socklen_t size = sizeof info;
    sys_ok(getsockopt(fd, IPPROTO_TCP, TCP_INFO, &info, &size) == 0, "TCP_INFO on owned socket");
    require((size_t)size >= offsetof(struct tcp_info, tcpi_state) + sizeof info.tcpi_state,
            "TCP_INFO does not contain state");
    return info.tcpi_state;
}

static void no_peer(int fd)
{
    struct sockaddr_in peer = { 0 };
    socklen_t len = sizeof peer;
    int r = getpeername(fd, (struct sockaddr *)&peer, &len);
    require(r == -1 && errno == ENOTCONN, "separate peer absence from connect success");
}

static int accept_ours(const struct endpoint *server, const struct endpoint *client)
{
    short ev = poll_one(server->fd, POLLIN, 5000);
    require((ev & POLLIN) != 0 && (ev & (POLLERR | POLLHUP)) == 0,
            "owned listener has no pending accept");
    struct sockaddr_in remote = { 0 };
    socklen_t len = sizeof remote;
    int fd = accept4(server->fd, (struct sockaddr *)&remote, &len, SOCK_NONBLOCK | SOCK_CLOEXEC);
    sys_ok(fd >= 0, "accept on owned listener");
    if (len != sizeof remote || !same(&remote, &client->local)) {
        close_owned(fd);
        require(false, "unexpected peer: closed without reading or writing");
    }
    struct sockaddr_in server_view = socket_address(fd, false);
    struct sockaddr_in client_view = socket_address(client->fd, true);
    require(same(&server_view, &server->local) && same(&client_view, &server->local),
            "connection endpoint does not match the owned listener");
    int status_flags = fcntl(fd, F_GETFL);
    int fd_flags = fcntl(fd, F_GETFD);
    require(status_flags >= 0 && (status_flags & O_NONBLOCK) != 0 &&
            fd_flags >= 0 && (fd_flags & FD_CLOEXEC) != 0, "accepted descriptor flags");
    return fd;
}

static void established(const struct endpoint *client, int accepted)
{
    require(state(client->fd) == TCP_ESTABLISHED && state(accepted) == TCP_ESTABLISHED,
            "both own TCP halves established");
}

static void send_byte(int fd, unsigned char byte)
{
    ssize_t n = send(fd, &byte, 1, MSG_NOSIGNAL);
    require(n == 1, "send one owned fixture byte");
}

static ssize_t read_ready(int fd, unsigned char *byte)
{
    short ev = poll_one(fd, POLLIN, 5000);
    require((ev & (POLLIN | POLLHUP)) != 0 && (ev & POLLERR) == 0,
            "qualified read not ready");
    ssize_t n = recv(fd, byte, 1, 0);
    sys_ok(n >= 0, "recv one owned byte or EOF");
    return n;
}

static void no_data(int fd)
{
    unsigned char byte = 0;
    require(poll_one(fd, POLLIN, 0) == 0, "unexpected readable input");
    ssize_t n = recv(fd, &byte, 1, 0);
    require(n == -1 && (errno == EAGAIN || errno == EWOULDBLOCK),
            "empty live TCP socket is not EOF");
}

static void close_pair(int accepted, struct endpoint client, struct endpoint server)
{
    close_owned(accepted);
    close_owned(client.fd);
    close_owned(server.fd);
}

static int queued(void)
{
    struct endpoint server = bind_local(), client = bind_local();
    start_listening(&server);
    require(join_local(&client, &server) == 0, "connect to our own listener");
    require(state(client.fd) == TCP_ESTABLISHED && state(server.fd) == TCP_LISTEN,
            "transport established before application accepts");
    int accepted = accept_ours(&server, &client);
    established(&client, accepted);
    close_pair(accepted, client, server);
    puts("PASS queued: client ESTABLISHED before accept; listener LISTEN");
    return 0;
}

static int distinct(void)
{
    struct endpoint server = bind_local(), a = bind_local(), b = bind_local();
    start_listening(&server);
    require(!same(&a.local, &b.local), "live clients have distinct ephemeral ports");
    require(join_local(&a, &server) == 0, "client A connects");
    int accepted_a = accept_ours(&server, &a);
    require(join_local(&b, &server) == 0, "client B connects");
    int accepted_b = accept_ours(&server, &b);
    require(accepted_a != accepted_b && state(server.fd) == TCP_LISTEN, "server keeps all three roles");
    established(&a, accepted_a);
    established(&b, accepted_b);
    send_byte(a.fd, 'A');
    send_byte(b.fd, 'B');
    unsigned char sample = 0;
    require(read_ready(accepted_b, &sample) == 1 && sample == 'B', "B flows on its own connection");
    require(read_ready(accepted_a, &sample) == 1 && sample == 'A', "A flows on its own connection");
    close_owned(accepted_b);
    close_owned(b.fd);
    close_pair(accepted_a, a, server);
    puts("PASS distinct: one listening port; two established tuples");
    return 0;
}

static int half_close(void)
{
    struct endpoint server = bind_local(), client = bind_local();
    start_listening(&server);
    require(join_local(&client, &server) == 0, "connect prior to half-close");
    int accepted = accept_ours(&server, &client);
    established(&client, accepted);
    send_byte(client.fd, 'Q');
    sys_ok(shutdown(client.fd, SHUT_WR) == 0, "client ends only its own sending");
    unsigned char sample = 0;
    require(read_ready(accepted, &sample) == 1 && sample == 'Q', "data precedes forward EOF");
    require(read_ready(accepted, &sample) == 0, "genuine forward EOF");
    require(state(accepted) == TCP_CLOSE_WAIT, "server observes remote FIN without local close");
    no_data(client.fd);
    send_byte(accepted, 'R');
    require(read_ready(client.fd, &sample) == 1 && sample == 'R', "reverse direction still carries data");
    sys_ok(shutdown(accepted, SHUT_WR) == 0, "server ends its own sending");
    require(read_ready(client.fd, &sample) == 0, "genuine reverse EOF");
    close_pair(accepted, client, server);
    puts("PASS half-close: server CLOSE_WAIT after EOF; reverse byte received");
    return 0;
}

static int refused(void)
{
    struct endpoint server = bind_local(), first = bind_local();
    require(join_local(&first, &server) == ECONNREFUSED, "own held port has no listener");
    no_peer(first.fd);
    close_owned(first.fd);
    start_listening(&server);
    struct endpoint next = bind_local();
    require(join_local(&next, &server) == 0, "new socket connects once own listener is ready");
    int accepted = accept_ours(&server, &next);
    established(&next, accepted);
    close_pair(accepted, next, server);
    puts("REJECT no listener: ECONNREFUSED; fresh connect works after listen");
    return 241;
}

static int listener_peer(void)
{
    struct endpoint server = bind_local(), client = bind_local();
    start_listening(&server);
    require(join_local(&client, &server) == 0, "make a real connection for contrast");
    int accepted = accept_ours(&server, &client);
    established(&client, accepted);
    require(state(server.fd) == TCP_LISTEN, "original descriptor is still listening");
    no_peer(server.fd);
    close_pair(accepted, client, server);
    puts("REJECT listener peer: ENOTCONN while accepted fd is ESTABLISHED");
    return 242;
}

static int empty_receive(void)
{
    struct endpoint server = bind_local(), client = bind_local();
    start_listening(&server);
    require(join_local(&client, &server) == 0, "connect before testing empty receive");
    int accepted = accept_ours(&server, &client);
    established(&client, accepted);
    no_data(accepted);
    send_byte(client.fd, 'L');
    unsigned char sample = 0;
    require(read_ready(accepted, &sample) == 1 && sample == 'L', "a later byte arrives on same TCP socket");
    close_pair(accepted, client, server);
    puts("REJECT empty receive: ESTABLISHED -> EAGAIN, then byte");
    return 243;
}

int main(int argc, char **argv)
{
    static const struct {
        const char *mode;
        int (*run)(void);
    } cases[] = {
        { "--queued", queued }, { "--distinct", distinct }, { "--half-close", half_close },
        { "--refused", refused }, { "--listener-peer", listener_peer },
        { "--empty-recv", empty_receive }
    };
    require(argc == 2, "supply one fixed test name; no address or port argument");
    for (size_t k = 0; k < sizeof cases / sizeof cases[0]; ++k)
        if (strcmp(cases[k].mode, argv[1]) == 0)
            return cases[k].run();
    require(false, "unknown fixed test name");
    return EXIT_FAILURE;
}
