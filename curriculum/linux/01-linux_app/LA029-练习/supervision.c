#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum decision { no_deadline, pending, met, expired };
enum { work_status = 47, max_window_ms = 21 };

struct owned {
    pid_t pid;
    int gate;
    int result;
};

struct ledger {
    enum decision decision;
    bool still_owned_at_timeout;
    bool collected;
    int exit_code;
    size_t bytes;
    bool eof;
};

static void sys_error(const char *where)
{
    perror(where);
    exit(70);
}

static void need(bool ok, const char *message)
{
    if (!ok) {
        fprintf(stderr, "HARNESS: %s\n", message);
        exit(71);
    }
}

static void close_owned(int fd)
{
    if (close(fd) < 0)
        sys_error("close");
}

static uint64_t now_ms(void)
{
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now) < 0)
        sys_error("clock_gettime");
    need(now.tv_sec >= 0 &&
         (uintmax_t)now.tv_sec <= (UINT64_MAX - 999U) / 1000U &&
         now.tv_nsec >= 0 && now.tv_nsec < 1000000000L,
         "monotonic time outside this exercise's numeric range");
    return (uint64_t)now.tv_sec * 1000U + (uint64_t)now.tv_nsec / 1000000U;
}

static pid_t child_status(pid_t pid, int *status, int options)
{
    pid_t p;
    do {
        p = waitpid(pid, status, options);
    } while (p < 0 && errno == EINTR);
    return p;
}

static bool put_all(int fd, const char *src, size_t size)
{
    size_t done = 0;
    while (done < size) {
        ssize_t n = write(fd, src + done, size - done);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return false;
        done += (size_t)n;
    }
    return true;
}

static struct owned start(void)
{
    struct sigaction setting;
    if (sigaction(SIGCHLD, NULL, &setting) < 0)
        sys_error("sigaction query");
    need(setting.sa_handler != SIG_IGN && !(setting.sa_flags & SA_NOCLDWAIT),
         "auto-reap is outside this fixture");
    int gate[2], result[2];
    if (pipe(gate) < 0 || pipe(result) < 0)
        sys_error("pipe");
    pid_t p = fork();
    if (p < 0)
        sys_error("fork");
    if (p == 0) {
        if (close(gate[1]) < 0 || close(result[0]) < 0)
            _exit(90);
        unsigned char byte = 0;
        ssize_t n;
        do {
            n = read(gate[0], &byte, 1);
        } while (n < 0 && errno == EINTR);
        if (n != 0 || close(gate[0]) < 0)
            _exit(91);
        if (!put_all(result[1], "ok\n", 3) || close(result[1]) < 0)
            _exit(92);
        _exit(work_status);
    }

    close_owned(gate[0]);
    close_owned(result[1]);
    return (struct owned){ .pid = p, .gate = gate[1], .result = result[0] };
}

static bool still_held(pid_t child)
{
    int status = 0;
    return child_status(child, &status, WNOHANG) == 0;
}

static uint64_t add_window(uint64_t start_ms, unsigned int window_ms)
{
    need(start_ms <= UINT64_MAX - window_ms, "deadline would overflow");
    return start_ms + window_ms;
}

static uint64_t remaining(uint64_t deadline_ms, uint64_t sampled_ms)
{
    return sampled_ms >= deadline_ms ? 0 : deadline_ms - sampled_ms;
}

static bool reaches_deadline_with_no_event(int fd)
{
    uint64_t end = add_window(now_ms(), max_window_ms);
    for (;;) {
        uint64_t left = remaining(end, now_ms());
        if (left == 0)
            return true;
        need(left <= max_window_ms, "monotonic clock moved backwards");
        struct pollfd watch = { .fd = fd, .events = POLLIN, .revents = 0 };
        int ready = poll(&watch, 1, (int)left);
        if (ready < 0) {
            if (errno == EINTR)
                continue;
            sys_error("poll");
        }
        if (ready > 0) {
            need(!(watch.revents & (POLLERR | POLLNVAL)),
                 "observation descriptor failed");
            return false;
        }
    }
}

static void open_gate(struct owned *child)
{
    need(child->gate >= 0, "double gate release");
    close_owned(child->gate);
    child->gate = -1;
}

static void collect(struct owned *child, struct ledger *ledger)
{
    int status = 0;
    pid_t p = child_status(child->pid, &status, 0);
    if (p < 0)
        sys_error("waitpid");
    need(p == child->pid && WIFEXITED(status) &&
         WEXITSTATUS(status) == work_status, "wrong owned exit result");
    ledger->exit_code = WEXITSTATUS(status);
    ledger->collected = true;
    p = child_status(child->pid, &status, WNOHANG);
    int saved = errno;
    need(p == -1 && saved == ECHILD, "second wait should yield ECHILD");
}

static void finish_output(struct owned *child, struct ledger *ledger)
{
    const char expected[] = "ok\n";
    char chunk[2];
    for (;;) {
        ssize_t n = read(child->result, chunk, sizeof chunk);
        if (n < 0) {
            if (errno == EINTR)
                continue;
            sys_error("read result");
        }
        if (n == 0) {
            ledger->eof = true;
            close_owned(child->result);
            child->result = -1;
            return;
        }
        size_t count = (size_t)n;
        need(ledger->bytes <= sizeof expected - 1 &&
             count <= sizeof expected - 1 - ledger->bytes &&
             memcmp(chunk, expected + ledger->bytes, count) == 0,
             "unexpected captured contents");
        ledger->bytes += count;
    }
}

static int run_real(const char *mode)
{
    bool timeout = strcmp(mode, "deadline") == 0 ||
                   strcmp(mode, "--bad-timeout") == 0 ||
                   strcmp(mode, "--bad-sticky") == 0;
    struct owned child = start();
    struct ledger entry = { .decision = no_deadline, .still_owned_at_timeout = false,
                            .collected = false, .exit_code = -1, .bytes = 0,
                            .eof = false };
    need(still_held(child.pid), "new child must be held");
    if (timeout) {
        entry.decision = pending;
        bool expired_now = reaches_deadline_with_no_event(child.result);
        need(expired_now, "gated child advanced unexpectedly");
        entry.decision = expired;
        entry.still_owned_at_timeout = still_held(child.pid);
        need(entry.still_owned_at_timeout && !entry.collected,
             "deadline did not leave an owned live child");
    }

    open_gate(&child);
    collect(&child, &entry);
    need(!entry.eof && entry.bytes == 0, "no output has been consumed yet");
    finish_output(&child, &entry);
    need(entry.collected && entry.exit_code == work_status &&
         entry.bytes == 3 && entry.eof, "cleanup ledger incomplete");
    need(entry.decision == (timeout ? expired : no_deadline),
         "late collection overwrote the original verdict");

    if (strcmp(mode, "--bad-timeout") == 0) {
        puts("REJECT timeout-is-reaped: deadline expired while exact WNOHANG still returned zero");
        return 241;
    }
    if (strcmp(mode, "--bad-sticky") == 0) {
        puts("REJECT clean-exit-erases-timeout: expired stayed expired after exit=47 and EOF");
        return 242;
    }
    if (strcmp(mode, "--bad-output") == 0) {
        puts("REJECT reap-means-empty-pipe: three verified bytes were consumed after exact reap");
        return 244;
    }
    if (timeout)
        puts("PASS deadline: monotonic expiry; child still owned; released then reaped=47; bytes=3 EOF");
    else
        puts("PASS normal: gated release; exact reap=47; second wait ECHILD; bytes=3 EOF");
    return 0;
}

static enum decision decide(enum decision state, uint64_t clock_ms,
                            uint64_t deadline_ms, bool proof_available)
{
    if (state != pending)
        return state;
    if (clock_ms >= deadline_ms)
        return expired;
    return proof_available ? met : pending;
}

static int run_model(bool reject)
{
    uint64_t end = add_window(100, 20);
    need(end == 120 && remaining(end, 100) == 20 &&
         remaining(end, 108) == 12 && remaining(end, 112) == 8 &&
         remaining(end, 119) == 1 && remaining(end, 120) == 0,
         "synthetic restart sequence invalid");
    need(add_window(119, 20) == 139, "synthetic erroneous deadline invalid");
    need(decide(pending, 119, end, false) == pending &&
         decide(pending, 119, end, true) == met &&
         decide(pending, 120, end, true) == expired &&
         decide(pending, 121, end, false) == expired &&
         decide(expired, 123, end, true) == expired &&
         decide(met, 123, end, false) == met,
         "synthetic tie or sticky policy invalid");
    if (reject) {
        puts("REJECT retry-restores-full-budget: original deadline=120, rebased deadline at 119 would be 139");
        return 243;
    }
    puts("PASS budget-model: 20/12/8/1/0 remaining, tie expires, verdict stays sticky");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "budget-model") == 0 || strcmp(mode, "--bad-retry") == 0)
        return run_model(strcmp(mode, "--bad-retry") == 0);
    if (strcmp(mode, "deadline") == 0 || strcmp(mode, "normal") == 0 ||
        strcmp(mode, "--bad-timeout") == 0 || strcmp(mode, "--bad-sticky") == 0 ||
        strcmp(mode, "--bad-output") == 0)
        return run_real(mode);
    return 64;
}
