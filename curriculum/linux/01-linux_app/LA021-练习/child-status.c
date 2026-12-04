#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

enum ending { NORMAL, SIGNALLED, OTHER };
struct answer { enum ending end; int value; };
struct gate { pid_t pid; int release; };

static struct answer decode(int raw) {
    if (WIFEXITED(raw)) return (struct answer){NORMAL,WEXITSTATUS(raw)};
    if (WIFSIGNALED(raw)) return (struct answer){SIGNALLED,WTERMSIG(raw)};
    return (struct answer){OTHER,0};
}
static pid_t collect(pid_t wanted, int *raw, int options) {
    pid_t r;
    do { r = waitpid(wanted, raw, options); } while (r == -1 && errno == EINTR);
    return r;
}
static struct answer await(pid_t wanted) {
    int raw;
    CHECK(wanted > 0 && collect(wanted, &raw, 0) == wanted);
    return decode(raw);
}
static pid_t spawn(int status) {
    pid_t p = fork(); CHECK(p >= 0);
    if (p == 0) _exit(status);
    return p;
}
static struct gate paused(int status) {
    int f[2]; CHECK(pipe(f) == 0);
    pid_t p = fork(); CHECK(p >= 0);
    if (p == 0) {
        if (close(f[1]) != 0) _exit(90);
        char c = '?'; ssize_t n;
        do { n = read(f[0], &c, 1); } while (n == -1 && errno == EINTR);
        if (n != 1 || c != 'G' || close(f[0]) != 0) _exit(91);
        _exit(status);
    }
    CHECK(close(f[0]) == 0);
    return (struct gate){p, f[1]};
}
static void let_go(struct gate g) {
    CHECK(write(g.release, "G", 1) == 1);
    CHECK(close(g.release) == 0);
}
static pid_t signal_self_in_child(void) {
    pid_t p = fork(); CHECK(p >= 0);
    if (p != 0) return p;
    struct sigaction a = {0};
    a.sa_handler = SIG_DFL;
    sigset_t unblocked;
    if (sigemptyset(&a.sa_mask) != 0 || sigaction(SIGTERM, &a, NULL) != 0 ||
        sigemptyset(&unblocked) != 0 || sigaddset(&unblocked, SIGTERM) != 0 ||
        sigprocmask(SIG_UNBLOCK, &unblocked, NULL) != 0) _exit(92);
    (void)raise(SIGTERM); /* The child targets only itself. */
    _exit(93);
}

static void regular(void) {
    pid_t a=spawn(0), b=spawn(7);
    CHECK(a > 0 && b > 0 && a != b);
    struct answer x=await(a), y=await(b);
    CHECK(x.end == NORMAL && x.value == 0 && y.end == NORMAL && y.value == 7);
    puts("PASS normal: same creation API, distinct collected normal outcomes 0 and 7");
}
static void selective(void) {
    struct gate slow = paused(9);
    pid_t fast = spawn(4);
    struct answer f = await(fast);
    CHECK(f.end == NORMAL && f.value == 4);
    int raw = 0; /* Its value is never interpreted after a zero return. */
    CHECK(collect(slow.pid, &raw, WNOHANG) == 0);
    let_go(slow);
    struct answer s = await(slow.pid);
    CHECK(s.end == NORMAL && s.value == 9);
    puts("PASS selective: exact child identity; gated child reported no ready result then exited");
}
static void signal_result(int bad) {
    struct answer s = await(signal_self_in_child());
    CHECK(s.end == SIGNALLED && s.value == SIGTERM);
    if (bad) {
        fputs("EXPECTED_BAD 182: signal termination was not a normal application exit code\n", stderr);
        exit(182);
    }
    puts("PASS self-signal: own child reported signal termination through the guarded decoder");
}
static void bad_create(void) {
    pid_t p = spawn(17);
    CHECK(p > 0);
    struct answer a = await(p);
    CHECK(a.end == NORMAL && a.value == 17);
    fputs("EXPECTED_BAD 181: successful creation did not prove the child's work succeeded\n", stderr);
    exit(181);
}
static void bad_poll(void) {
    struct gate g = paused(13); int raw = 0;
    CHECK(collect(g.pid, &raw, WNOHANG) == 0);
    let_go(g);
    struct answer a=await(g.pid);
    CHECK(a.end == NORMAL && a.value == 13);
    fputs("EXPECTED_BAD 183: zero from WNOHANG was no collected status, not exit code zero\n", stderr);
    exit(183);
}
static void bad_second_wait(void) {
    pid_t p = spawn(3);
    struct answer a = await(p); CHECK(a.end == NORMAL && a.value == 3);
    int raw = 0;
    CHECK(collect(p, &raw, WNOHANG) == -1 && errno == ECHILD);
    fputs("EXPECTED_BAD 184: reaping consumed the one pending child result\n", stderr);
    exit(184);
}
static void bad_width(void) {
    struct answer a = await(spawn(300));
    CHECK(a.end == NORMAL && a.value == (300 & 255) && a.value != 300);
    fputs("EXPECTED_BAD 185: wide application status did not survive the exit-status interface\n", stderr);
    exit(185);
}

int main(int argc, char **argv) {
    struct sigaction own = {0};
    own.sa_handler = SIG_DFL;
    CHECK(sigemptyset(&own.sa_mask) == 0 && sigaction(SIGCHLD, &own, NULL) == 0);
    if (argc == 1) { regular(); selective(); signal_result(0); return 0; }
    if (argc == 2 && !strcmp(argv[1], "bad-create-success")) bad_create();
    else if (argc == 2 && !strcmp(argv[1], "bad-signal-exit")) signal_result(1);
    else if (argc == 2 && !strcmp(argv[1], "bad-nohang")) bad_poll();
    else if (argc == 2 && !strcmp(argv[1], "bad-second-wait")) bad_second_wait();
    else if (argc == 2 && !strcmp(argv[1], "bad-exit-width")) bad_width();
    else {
        fputs("usage: child-status [bad-create-success|bad-signal-exit|bad-nohang|bad-second-wait|bad-exit-width]\n", stderr);
        return 2;
    }
    return 0;
}
