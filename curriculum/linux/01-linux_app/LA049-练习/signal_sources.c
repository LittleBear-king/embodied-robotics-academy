#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/signalfd.h>
#include <time.h>
#include <unistd.h>

_Static_assert(ATOMIC_INT_LOCK_FREE == 2, "handler descriptor needs a lock-free atomic");
_Static_assert(sizeof(struct signalfd_siginfo) == 128, "Linux signalfd record width");

static const int signals[] = { SIGUSR1, SIGUSR2 };
static _Atomic int handler_fd = -1;
static volatile sig_atomic_t requested;
static volatile sig_atomic_t pipe_full;
static volatile sig_atomic_t handler_error;

static void require(int ok, const char *what)
{
    if (!ok) {
        fprintf(stderr, "ERROR %s\n", what);
        exit(EXIT_FAILURE);
    }
}

static void sys_ok(int ok, const char *what)
{
    if (!ok) {
        perror(what);
        exit(EXIT_FAILURE);
    }
}

static void close_owned(int fd)
{
    sys_ok(close(fd) == 0, "close owned fd");
}

static sigset_t select_signals(int include_second)
{
    sigset_t set;
    sys_ok(sigemptyset(&set) == 0, "sigemptyset");
    sys_ok(sigaddset(&set, SIGUSR1) == 0, "sigaddset USR1");
    if (include_second)
        sys_ok(sigaddset(&set, SIGUSR2) == 0, "sigaddset USR2");
    return set;
}

static int pending(int signo)
{
    sigset_t set;
    sys_ok(sigpending(&set) == 0, "sigpending");
    int member = sigismember(&set, signo);
    sys_ok(member >= 0, "sigismember");
    return member;
}

static void own_raise(int signo)
{
    require(signo == SIGUSR1 || signo == SIGUSR2, "only owned test signals");
    require(raise(signo) == 0, "raise to this caller");
}

static ssize_t read_again(int fd, void *dest, size_t len)
{
    ssize_t result;
    do {
        result = read(fd, dest, len);
    } while (result < 0 && errno == EINTR);
    return result;
}

static void expect_empty(int fd)
{
    unsigned char storage[sizeof(struct signalfd_siginfo)];
    ssize_t r = read_again(fd, storage, sizeof storage);
    require(r < 0 && errno == EAGAIN, "live nonblocking descriptor must be empty");
}

static int readable(int fd)
{
    struct pollfd p = { .fd = fd, .events = POLLIN, .revents = 0 };
    int r;
    do {
        r = poll(&p, 1, 0);
    } while (r < 0 && errno == EINTR);
    sys_ok(r >= 0, "poll owned fd");
    require((r == 0 && p.revents == 0) || (r == 1 && p.revents == POLLIN),
            "unexpected readiness bits");
    return r == 1;
}

static void check_flags(int fd)
{
    int a = fcntl(fd, F_GETFD);
    int b = fcntl(fd, F_GETFL);
    require(a >= 0 && (a & FD_CLOEXEC) != 0, "expected CLOEXEC");
    require(b >= 0 && (b & O_NONBLOCK) != 0, "expected NONBLOCK");
}

static void notice(int signo)
{
    int before = errno;
    if (signo == SIGUSR1) {
        const unsigned char marker = 'N';
        requested = 1;
        ssize_t n = write(handler_fd, &marker, 1);
        if (n != 1) {
            if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK))
                pipe_full = 1;
            else
                handler_error = 1;
        }
    }
    errno = before;
}

struct self_pipe {
    int end[2];
    sigset_t one, saved;
    struct sigaction action;
};

static void self_open(struct self_pipe *s)
{
    s->one = select_signals(0);
    sys_ok(sigprocmask(SIG_BLOCK, &s->one, &s->saved) == 0, "block setup");
    require(!pending(SIGUSR1), "fixture starts without prior USR1");
    sys_ok(pipe2(s->end, O_NONBLOCK | O_CLOEXEC) == 0, "own pipe2");
    check_flags(s->end[0]);
    check_flags(s->end[1]);
    handler_fd = s->end[1];
    requested = pipe_full = handler_error = 0;
    struct sigaction fresh = { .sa_handler = notice };
    sys_ok(sigemptyset(&fresh.sa_mask) == 0, "handler mask");
    sys_ok(sigaction(SIGUSR1, &fresh, &s->action) == 0, "install own handler");
    sys_ok(sigprocmask(SIG_UNBLOCK, &s->one, NULL) == 0, "enable own handler");
}

static void self_close(struct self_pipe *s)
{
    sys_ok(sigprocmask(SIG_BLOCK, &s->one, NULL) == 0, "block own cleanup");
    require(!pending(SIGUSR1), "drain any owned signal before restore");
    sys_ok(sigaction(SIGUSR1, &s->action, NULL) == 0, "restore own USR1 disposition");
    handler_fd = -1;
    close_owned(s->end[1]);
    close_owned(s->end[0]);
    sys_ok(sigprocmask(SIG_SETMASK, &s->saved, NULL) == 0, "restore original mask");
}

static int self_pipe(void)
{
    struct self_pipe p;
    self_open(&p);
    require(!readable(p.end[0]) && !requested, "fresh pipe and predicate");
    own_raise(SIGUSR1);
    require(requested && !pipe_full && !handler_error, "handler receipt");
    require(readable(p.end[0]), "self-pipe becomes readable");
    unsigned char b = 0;
    require(read_again(p.end[0], &b, 1) == 1 && b == 'N', "one marker only");
    expect_empty(p.end[0]);
    require(!readable(p.end[0]) && requested, "drain is not clearing the predicate");
    self_close(&p);
    puts("PASS self-pipe: own handler -> one byte -> empty");
    return 0;
}

static int saturated_pipe(void)
{
    struct self_pipe p;
    self_open(&p);
    int cap = fcntl(p.end[1], F_GETPIPE_SZ);
    require(cap > 0 && cap <= 1024 * 1024, "require bounded fixture pipe capacity");
    unsigned char buffer[4096];
    memset(buffer, 'F', sizeof buffer);
    size_t filled = 0;
    while (filled < (size_t)cap) {
        size_t chunk = (size_t)cap - filled;
        if (chunk > sizeof buffer)
            chunk = sizeof buffer;
        ssize_t w = write(p.end[1], buffer, chunk);
        if (w < 0 && errno == EINTR)
            continue;
        require(w > 0 && (size_t)w <= chunk, "fill exactly own capacity");
        filled += (size_t)w;
    }
    own_raise(SIGUSR1);
    require(requested && pipe_full && !handler_error, "unsubmitted marker leaves request");
    require(readable(p.end[0]), "existing bytes still provide a wake hint");
    size_t drained = 0;
    while (drained < filled) {
        size_t chunk = filled - drained;
        if (chunk > sizeof buffer)
            chunk = sizeof buffer;
        ssize_t r = read_again(p.end[0], buffer, chunk);
        require(r > 0 && (size_t)r <= chunk, "drain bounded fixture prefill");
        for (ssize_t i = 0; i < r; ++i)
            require(buffer[i] == 'F', "no inserted signal marker in prefill");
        drained += (size_t)r;
    }
    expect_empty(p.end[0]);
    require(!readable(p.end[0]) && requested, "request persists after drain");
    self_close(&p);
    puts("REJECT full self-pipe: no byte added; request preserved");
    return 245;
}

struct sink {
    int fd;
    sigset_t saved;
    struct sigaction action[2];
};

static void sink_open(struct sink *s, int include_second)
{
    sigset_t blocked = select_signals(1);
    sigset_t observed = select_signals(include_second);
    sys_ok(sigprocmask(SIG_BLOCK, &blocked, &s->saved) == 0, "block tested signals");
    struct sigaction use_default = { .sa_handler = SIG_DFL };
    sys_ok(sigemptyset(&use_default.sa_mask) == 0, "empty action mask");
    for (size_t i = 0; i < sizeof signals / sizeof signals[0]; ++i) {
        require(!pending(signals[i]), "fixture starts without prior test signals");
        sys_ok(sigaction(signals[i], &use_default, &s->action[i]) == 0, "own blocked action");
    }
    s->fd = signalfd(-1, &observed, SFD_NONBLOCK | SFD_CLOEXEC);
    sys_ok(s->fd >= 0, "signalfd");
    check_flags(s->fd);
}

static void sink_close(struct sink *s)
{
    for (size_t i = 0; i < sizeof signals / sizeof signals[0]; ++i)
        require(!pending(signals[i]), "consume owned pending signals before restoring");
    close_owned(s->fd);
    for (size_t i = 0; i < sizeof signals / sizeof signals[0]; ++i) {
        sys_ok(sigaction(signals[i], &s->action[i], NULL) == 0, "restore blocked disposition");
    }
    sys_ok(sigprocmask(SIG_SETMASK, &s->saved, NULL) == 0, "restore original sink mask");
}

static int take_signal(int fd)
{
    struct signalfd_siginfo entry;
    require(read_again(fd, &entry, sizeof entry) == (ssize_t)sizeof entry, "read full signal record");
    require(entry.ssi_signo == (uint32_t)SIGUSR1 || entry.ssi_signo == (uint32_t)SIGUSR2,
            "record contains a fixture signal kind");
    require(entry.ssi_pid == (uint32_t)getpid(), "record reports this fixture process");
    return (int)entry.ssi_signo;
}

static int signal_fd(void)
{
    struct sink s;
    sink_open(&s, 0);
    require(!readable(s.fd), "fresh signal fd not readable");
    own_raise(SIGUSR1);
    require(pending(SIGUSR1) && readable(s.fd), "USR1 now pending and readable");
    require(take_signal(s.fd) == SIGUSR1, "expected USR1");
    require(!pending(SIGUSR1) && !readable(s.fd), "read consumes pending signal");
    expect_empty(s.fd);
    sink_close(&s);
    puts("PASS signalfd: blocked -> pending -> read -> consumed");
    return 0;
}

static int two_signals(void)
{
    struct sink s;
    sink_open(&s, 1);
    own_raise(SIGUSR2);
    own_raise(SIGUSR1);
    require(pending(SIGUSR1) && pending(SIGUSR2), "two distinct pending kinds");
    int first = take_signal(s.fd);
    int second = take_signal(s.fd);
    require(first != second, "both kinds read once in either order");
    expect_empty(s.fd);
    sink_close(&s);
    puts("PASS two signal kinds: USR1 and USR2; no order assumed");
    return 0;
}

static int empty(void)
{
    struct sink s;
    sink_open(&s, 0);
    require(!readable(s.fd), "empty signal fd not readable");
    expect_empty(s.fd);
    own_raise(SIGUSR1);
    require(take_signal(s.fd) == SIGUSR1, "live descriptor accepts a later test signal");
    sink_close(&s);
    puts("REJECT empty signalfd: EAGAIN, not EOF");
    return 241;
}

static int short_buffer(void)
{
    struct sink s;
    sink_open(&s, 0);
    own_raise(SIGUSR1);
    unsigned char buf[sizeof(struct signalfd_siginfo) - 1];
    ssize_t r = read_again(s.fd, buf, sizeof buf);
    require(r < 0 && errno == EINVAL, "short signal buffer rejected");
    require(pending(SIGUSR1) && readable(s.fd), "short request did not consume");
    require(take_signal(s.fd) == SIGUSR1, "full request consumes saved signal");
    sink_close(&s);
    puts("REJECT short buffer: EINVAL, signal still pending");
    return 242;
}

static int unmatched(void)
{
    struct sink s;
    sink_open(&s, 0);
    own_raise(SIGUSR2);
    require(pending(SIGUSR2) && !readable(s.fd), "unmatched pending does not make sink ready");
    expect_empty(s.fd);
    sigset_t one;
    sys_ok(sigemptyset(&one) == 0 && sigaddset(&one, SIGUSR2) == 0, "wait set for USR2");
    const struct timespec now = { .tv_sec = 0, .tv_nsec = 0 };
    require(sigtimedwait(&one, NULL, &now) == SIGUSR2, "consume own other pending signal");
    sink_close(&s);
    puts("REJECT unmatched signal: pending but not readable here");
    return 243;
}

static int coalesced(void)
{
    struct sink s;
    sink_open(&s, 0);
    for (unsigned i = 0; i < 3; ++i)
        own_raise(SIGUSR1);
    require(pending(SIGUSR1) && readable(s.fd), "at least one matched signal pending");
    require(take_signal(s.fd) == SIGUSR1, "one coalesced signal record");
    expect_empty(s.fd);
    sink_close(&s);
    puts("REJECT exact tally: 3 standard raises -> 1 record");
    return 244;
}

int main(int argc, char **argv)
{
    static const struct {
        const char *key;
        int (*run)(void);
    } cases[] = {
        { "--self-pipe", self_pipe }, { "--signal-fd", signal_fd },
        { "--two-signals", two_signals }, { "--empty", empty },
        { "--short", short_buffer }, { "--unmatched", unmatched },
        { "--coalesced", coalesced }, { "--pipe-full", saturated_pipe }
    };
    require(argc == 2, "supply one fixed mode");
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i)
        if (strcmp(cases[i].key, argv[1]) == 0)
            return cases[i].run();
    require(0, "unknown fixed mode");
    return EXIT_FAILURE;
}
