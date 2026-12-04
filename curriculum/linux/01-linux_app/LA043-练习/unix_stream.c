#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <unistd.h>

static char private_dir[] = "/tmp/la043-private.XXXXXX";
static char private_path[sizeof(((struct sockaddr_un *)0)->sun_path)];
static bool own_dir, own_name;

static void error(const char *name)
{
    perror(name);
    exit(70);
}

static void need(bool condition, const char *reason)
{
    if (!condition) {
        fprintf(stderr, "HARNESS: %s\n", reason);
        exit(71);
    }
}

static void cleanup(void)
{
    if (own_name)
        (void)unlink(private_path);
    if (own_dir)
        (void)rmdir(private_dir);
}

static void drop(int fd)
{
    if (close(fd) < 0)
        error("close");
}

static void pair(int ends[2])
{
    if (socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, ends) < 0)
        error("socketpair");
}

static void send_all(int fd, const char *text, size_t len)
{
    size_t done = 0;
    while (done < len) {
        ssize_t n = send(fd, text + done, len - done, MSG_NOSIGNAL);
        if (n < 0 && errno == EINTR)
            continue;
        if (n < 0)
            error("send");
        need(n > 0, "positive send must advance");
        done += (size_t)n;
    }
}

static ssize_t receive(int fd, char *buf, size_t len, int flags)
{
    ssize_t n;
    do {
        n = recv(fd, buf, len, flags);
    } while (n < 0 && errno == EINTR);
    return n;
}

static void expect_literal(int fd, const char *text, size_t length)
{
    char got[8];
    need(length > 0 && length <= sizeof got, "fixture receive length");
    ssize_t n = receive(fd, got, length, MSG_WAITALL);
    if (n < 0)
        error("recv");
    need((size_t)n == length && memcmp(got, text, length) == 0,
         "unexpected stream bytes");
}

static void eof(int fd)
{
    char one = 0;
    need(receive(fd, &one, 1, 0) == 0, "positive capacity recv did not reach EOF");
}

static void no_data(int fd)
{
    char one = 0;
    ssize_t n = receive(fd, &one, 1, 0);
    int saved = errno;
    need(n < 0 && (saved == EAGAIN || saved == EWOULDBLOCK),
         "expected nonblocking empty but live socket");
}

static void shut_write(int fd)
{
    if (shutdown(fd, SHUT_WR) < 0)
        error("shutdown write");
}

static int stream(bool negative)
{
    int ends[2];
    pair(ends);
    send_all(ends[0], "ABCD", 4);
    send_all(ends[0], "efg", 3);
    shut_write(ends[0]);
    expect_literal(ends[1], "ABC", 3);
    expect_literal(ends[1], "Defg", 4);
    eof(ends[1]);
    drop(ends[1]);
    drop(ends[0]);

    if (negative) {
        puts("REJECT send-makes-message: ABCD and efg were received as ABC and Defg");
        return 241;
    }
    puts("PASS pair-stream: ordered bytes survived split and cross-send receives");
    return 0;
}

static int half(bool negative)
{
    int ends[2];
    pair(ends);
    send_all(ends[0], "GET", 3);
    shut_write(ends[0]);
    expect_literal(ends[1], "GET", 3);
    eof(ends[1]);
    send_all(ends[1], "OK", 2);
    shut_write(ends[1]);
    expect_literal(ends[0], "OK", 2);
    eof(ends[0]);
    drop(ends[0]);
    drop(ends[1]);

    if (negative) {
        puts("REJECT EOF-closes-both-directions: peer returned OK after request-direction EOF");
        return 242;
    }
    puts("PASS half-close: GET drained to EOF, reverse OK and separate EOF succeeded");
    return 0;
}

static int new_socket(void)
{
    int fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (fd < 0)
        error("socket");
    return fd;
}

static int client(const struct sockaddr_un *address, socklen_t length)
{
    int fd = new_socket();
    if (connect(fd, (const struct sockaddr *)address, length) < 0)
        error("connect own pathname");
    return fd;
}

static int accept_owned(int listener)
{
    int fd;
    do {
        fd = accept4(listener, NULL, NULL, SOCK_CLOEXEC);
    } while (fd < 0 && errno == EINTR);
    if (fd < 0)
        error("accept own connection");
    return fd;
}

static int named(bool negative)
{
    if (atexit(cleanup) != 0)
        exit(72);
    if (mkdtemp(private_dir) == NULL)
        error("mkdtemp");
    own_dir = true;

    int n = snprintf(private_path, sizeof private_path, "%s/inlet", private_dir);
    need(n > 0 && (size_t)n < sizeof private_path, "pathname length");
    struct sockaddr_un address = { .sun_family = AF_UNIX };
    memcpy(address.sun_path, private_path, (size_t)n + 1);
    socklen_t length = (socklen_t)(offsetof(struct sockaddr_un, sun_path) +
                                   (size_t)n + 1);
    int listener = new_socket();
    if (bind(listener, (const struct sockaddr *)&address, length) < 0)
        error("bind private pathname");
    own_name = true;
    struct stat status;
    if (lstat(private_path, &status) < 0)
        error("lstat own pathname");
    need(S_ISSOCK(status.st_mode), "private name should be a socket");
    if (listen(listener, 2) < 0)
        error("listen");

    int a = client(&address, length);
    int sa = accept_owned(listener);
    int b = client(&address, length);
    int sb = accept_owned(listener);
    need(sa != sb && sa != listener && sb != listener, "descriptor roles");

    if (unlink(private_path) < 0)
        error("unlink own pathname");
    own_name = false;
    int late = new_socket();
    int rc = connect(late, (const struct sockaddr *)&address, length);
    int saved = errno;
    need(rc == -1 && saved == ENOENT, "own unlinked pathname should reject new lookup");
    drop(late);
    send_all(a, "A", 1);
    expect_literal(sa, "A", 1);

    drop(listener);
    send_all(b, "B", 1);
    expect_literal(sb, "B", 1);
    send_all(sa, "1", 1);
    expect_literal(a, "1", 1);
    send_all(sb, "2", 1);
    expect_literal(b, "2", 1);

    drop(sa);
    drop(sb);
    drop(a);
    drop(b);
    if (rmdir(private_dir) < 0)
        error("rmdir own empty directory");
    own_dir = false;

    if (negative) {
        puts("REJECT unlink-ends-connections: later lookup failed, both accepted streams still carried bytes");
        return 243;
    }
    puts("PASS private-listener: own name removed, new lookup ENOENT, accepted streams survive unlink and listener close");
    return 0;
}

static int idle(bool negative)
{
    int ends[2];
    pair(ends);
    int flags = fcntl(ends[1], F_GETFL);
    if (flags < 0 || fcntl(ends[1], F_SETFL, flags | O_NONBLOCK) < 0)
        error("set own read nonblocking");
    no_data(ends[1]);
    shut_write(ends[0]);
    eof(ends[1]);
    drop(ends[0]);
    drop(ends[1]);

    if (negative) {
        puts("REJECT empty-is-EOF: open empty gave EAGAIN; write shutdown then gave positive-capacity EOF");
        return 244;
    }
    puts("PASS idle-state: nonblocking empty was EAGAIN, half-closed empty was EOF");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "pair-stream") == 0 || strcmp(mode, "--bad-record") == 0)
        return stream(strcmp(mode, "pair-stream") != 0);
    if (strcmp(mode, "half-close") == 0 || strcmp(mode, "--bad-half") == 0)
        return half(strcmp(mode, "half-close") != 0);
    if (strcmp(mode, "private-listener") == 0 || strcmp(mode, "--bad-name") == 0)
        return named(strcmp(mode, "private-listener") != 0);
    if (strcmp(mode, "idle-state") == 0 || strcmp(mode, "--bad-idle") == 0)
        return idle(strcmp(mode, "idle-state") != 0);
    return 64;
}
