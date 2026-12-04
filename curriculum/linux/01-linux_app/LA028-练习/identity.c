#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#if defined(__linux__)
#include <sys/syscall.h>
#endif
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

enum { unavailable = 77 };

struct owned {
    pid_t pid;
    int gate;
    int handle;
    int expected;
};

enum phase { pending, reaped };

struct object {
    int number;
    int generation;
    enum phase state;
};

struct ticket {
    int fd_number;
    int generation;
};

static void need(bool good, const char *message)
{
    if (!good) {
        fprintf(stderr, "HARNESS: %s\n", message);
        exit(71);
    }
}

#if defined(SYS_pidfd_open) && !defined(LA028_EXERCISE_HIDE_SYS_NR)
static void syscall_error(const char *name, int error)
{
    fprintf(stderr, "HARNESS: %s: %s\n", name, strerror(error));
    exit(70);
}

static void close_owned(int fd)
{
    if (close(fd) < 0)
        syscall_error("close", errno);
}

static struct owned start(int earlier_gate, int earlier_handle, int expected)
{
    int gate[2];
    if (pipe(gate) < 0)
        syscall_error("pipe", errno);

    pid_t p = fork();
    if (p < 0)
        syscall_error("fork", errno);
    if (p == 0) {
        if (close(gate[1]) < 0 ||
            (earlier_gate >= 0 && close(earlier_gate) < 0) ||
            (earlier_handle >= 0 && close(earlier_handle) < 0))
            _exit(90);
        unsigned char byte = 0;
        ssize_t n;
        do {
            n = read(gate[0], &byte, sizeof byte);
        } while (n < 0 && errno == EINTR);
        if (n != 0 || close(gate[0]) < 0)
            _exit(91);
        _exit(expected);
    }

    close_owned(gate[0]);
    return (struct owned){ .pid = p, .gate = gate[1], .handle = -1,
                            .expected = expected };
}

static void release(struct owned *child)
{
    need(child->gate >= 0, "double release");
    close_owned(child->gate);
    child->gate = -1;
}

static void reap(struct owned *child)
{
    int status = 0;
    pid_t p;
    do {
        p = waitpid(child->pid, &status, 0);
    } while (p < 0 && errno == EINTR);
    if (p < 0)
        syscall_error("waitpid", errno);
    need(p == child->pid && WIFEXITED(status) &&
         WEXITSTATUS(status) == child->expected, "wrong child status");
}

static void reject_second_wait(pid_t child)
{
    int status = 0;
    pid_t p;
    do {
        p = waitpid(child, &status, WNOHANG);
    } while (p < 0 && errno == EINTR);
    int saved = errno;
    need(p == -1 && saved == ECHILD, "second wait did not report ECHILD");
}

static int open_handle(struct owned *child)
{
    long raw = syscall(SYS_pidfd_open, child->pid, 0U);
    if (raw < 0)
        return errno;
    child->handle = (int)raw;
    int flags = fcntl(child->handle, F_GETFD);
    if (flags < 0)
        syscall_error("fcntl(F_GETFD)", errno);
    need((flags & FD_CLOEXEC) != 0, "pidfd missing close-on-exec");
    return 0;
}

static const char *blocked_by_runtime(int error)
{
    if (error == ENOSYS)
        return "runtime ENOSYS";
    if (error == EPERM)
        return "runtime EPERM";
    if (error == EACCES)
        return "runtime EACCES";
    return NULL;
}

static void observe(struct owned *child, bool target_ready)
{
    struct pollfd slot = { .fd = child->handle, .events = POLLIN, .revents = 0 };
    int timeout_ms = target_ready ? 10000 : 0;
    int n;
    do {
        n = poll(&slot, 1, timeout_ms);
    } while (n < 0 && errno == EINTR);
    if (n < 0)
        syscall_error("poll", errno);
    if (target_ready)
        need(n == 1 && (slot.revents & POLLIN) &&
             !(slot.revents & (POLLERR | POLLNVAL)), "no pidfd exit readiness");
    else
        need(n == 0 && slot.revents == 0, "held child must not be ready");
}

static void drop_handle(struct owned *child)
{
    close_owned(child->handle);
    child->handle = -1;
}
#endif

static int real_case(const char *mode)
{
#if defined(LA028_EXERCISE_HIDE_SYS_NR)
    (void)mode;
    puts("UNAVAILABLE pidfd_open: simulated missing SYS_pidfd_open");
    return unavailable;
#elif !defined(__linux__)
    (void)mode;
    puts("UNAVAILABLE pidfd_open: build target is not Linux");
    return unavailable;
#elif !defined(SYS_pidfd_open)
    (void)mode;
    puts("UNAVAILABLE pidfd_open: headers lack SYS_pidfd_open");
    return unavailable;
#else
    bool two = strcmp(mode, "ordering") == 0 || strcmp(mode, "--bad-all") == 0;
    struct sigaction disposition;
    if (sigaction(SIGCHLD, NULL, &disposition) < 0)
        syscall_error("sigaction query", errno);
    need(disposition.sa_handler != SIG_IGN &&
         !(disposition.sa_flags & SA_NOCLDWAIT), "auto-reap is outside fixture");
    struct owned first = start(-1, -1, 37);
    int error = open_handle(&first);
    if (error != 0) {
        release(&first);
        reap(&first);
        const char *category = blocked_by_runtime(error);
        if (category != NULL) {
            printf("UNAVAILABLE pidfd_open: %s\n", category);
            return unavailable;
        }
        syscall_error("pidfd_open", error);
    }

    struct owned second = {0, -1, -1, 53};
    if (two) {
        second = start(first.gate, first.handle, second.expected);
        error = open_handle(&second);
        if (error != 0) {
            release(&first);
            release(&second);
            reap(&first);
            reap(&second);
            drop_handle(&first);
            syscall_error("pidfd_open on second owned child", error);
        }
    }

    observe(&first, false);
    if (two)
        observe(&second, false);
    release(&first);
    observe(&first, true);
    if (two)
        observe(&second, false);

    reap(&first);
    reject_second_wait(first.pid);
    drop_handle(&first);
    if (two) {
        release(&second);
        observe(&second, true);
        reap(&second);
        reject_second_wait(second.pid);
        drop_handle(&second);
    }
    if (strcmp(mode, "--bad-ready") == 0) {
        puts("REJECT readiness-is-reaping: first wait after observable readiness still reaped status 37");
        return 242;
    }
    if (strcmp(mode, "--bad-all") == 0) {
        puts("REJECT one-ready-means-all: held second child stayed not ready while first was ready");
        return 244;
    }
    if (two)
        puts("PASS ordering: first ready and reaped=37; second held, then ready and reaped=53");
    else
        puts("PASS observe: held not ready; released ready; exact reap=37; second wait ECHILD");
    return 0;
#endif
}

static const struct object *find_number(const struct object *current, int number)
{
    return current->number == number ? current : NULL;
}

static bool ticket_matches(struct ticket a, struct ticket b)
{
    return a.fd_number == b.fd_number && a.generation == b.generation;
}

static int model(const char *mode)
{
    const struct object prior = {42, 1, reaped};
    const struct object replacement = {42, 2, pending};
    const struct object *const saved_object = &prior;
    const struct object *latest = find_number(&replacement, prior.number);
    const struct ticket queued = {7, 1};
    const struct ticket registered_now = {7, 2};

    need(latest == &replacement && latest->number == saved_object->number &&
         latest->generation != saved_object->generation &&
         latest->state == pending && saved_object->state == reaped,
         "synthetic PID timeline invalid");
    need(queued.fd_number == registered_now.fd_number &&
         !ticket_matches(queued, registered_now), "synthetic event guard invalid");

    if (strcmp(mode, "--bad-number") == 0) {
        puts("REJECT number-is-identity: fabricated PID 42 now selects generation 2, not retired generation 1");
        return 241;
    }
    if (strcmp(mode, "--bad-fd") == 0) {
        puts("REJECT fd-number-is-ticket: fabricated fd 7 matches numerically but stale generation is rejected");
        return 243;
    }
    puts("PASS reuse-model: fabricated PID shares number across lifetimes; fabricated fd needs registry generation");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "observe") == 0 || strcmp(mode, "ordering") == 0 ||
        strcmp(mode, "--bad-ready") == 0 || strcmp(mode, "--bad-all") == 0)
        return real_case(mode);
    if (strcmp(mode, "reuse-model") == 0 ||
        strcmp(mode, "--bad-number") == 0 || strcmp(mode, "--bad-fd") == 0)
        return model(mode);
    return 64;
}
