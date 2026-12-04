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
#define CHILD(x) do { if (!(x)) _exit(90); } while (0)

struct task { pid_t pid; int gate, expected, harvested, code; };
enum { MAX_OWNED = 4 };
struct registry { struct task slots[MAX_OWNED]; size_t used, left; };
enum stop { NO_EVENT, EXHAUSTED, MISMATCH, WAIT_ERROR };
struct batch { enum stop end; size_t taken; int error; };

static pid_t wait_for(pid_t who, int *raw, int opts) {
    pid_t n;
    do { n = waitpid(who, raw, opts); } while (n == -1 && errno == EINTR);
    return n;
}
static struct task *add(struct registry *r, int code) {
    CHECK(r->used < MAX_OWNED);
    int f[2]; CHECK(pipe(f) == 0);
    pid_t p = fork(); CHECK(p >= 0);
    if (p == 0) {
        CHILD(close(f[1]) == 0);
        for (size_t i = 0; i < r->used; ++i)
            if (r->slots[i].gate >= 0) CHILD(close(r->slots[i].gate) == 0);
        char c = '?'; ssize_t n;
        do { n = read(f[0], &c, 1); } while (n == -1 && errno == EINTR);
        CHILD(n == 1 && c == 'G' && close(f[0]) == 0);
        _exit(code);
    }
    CHECK(close(f[0]) == 0);
    struct task *t = &r->slots[r->used++];
    *t = (struct task){.pid=p,.gate=f[1],.expected=code};
    ++r->left;
    return t;
}
static void release(struct task *t) {
    CHECK(t->gate >= 0 && write(t->gate, "G", 1) == 1 && close(t->gate) == 0);
    t->gate = -1;
}
static void peek(const struct task *t) {
    siginfo_t si = {0}; int n;
    CHECK(t->pid > 0 && t->gate == -1);
    do { n = waitid(P_PID, (id_t)t->pid, &si, WEXITED | WNOWAIT); }
    while (n == -1 && errno == EINTR);
    CHECK(n == 0 && si.si_pid == t->pid && si.si_code == CLD_EXITED &&
          si.si_status == t->expected);
}
static int record(struct registry *r, pid_t p, int raw) {
    for (size_t i = 0; i < r->used; ++i) {
        struct task *t = &r->slots[i];
        if (t->pid != p) continue;
        if (t->harvested || !r->left || !WIFEXITED(raw)) return 0;
        int code = WEXITSTATUS(raw);
        if (code != t->expected) return 0;
        t->harvested = 1;
        t->code = code;
        --r->left;
        return 1;
    }
    return 0;
}

/* This executable has exactly one collector for all children in its own test. */
static struct batch drain(struct registry *r) {
    struct batch b = {0};
    for (;;) {
        int raw;
        pid_t p = wait_for(-1, &raw, WNOHANG);
        int e = errno;
        if (p > 0) {
            if (!record(r, p, raw)) { b.end=MISMATCH; return b; }
            ++b.taken;
        } else if (p == 0) {
            b.end = r->left ? NO_EVENT : MISMATCH; return b;
        } else {
            b.error = e;
            b.end = e == ECHILD ? (r->left ? MISMATCH : EXHAUSTED) : WAIT_ERROR;
            return b;
        }
    }
}

static int pending(void) {
    sigset_t s; CHECK(sigpending(&s) == 0);
    int v = sigismember(&s, SIGCHLD); CHECK(v >= 0); return v;
}
static void hold_notification(sigset_t *s, sigset_t *old) {
    CHECK(sigemptyset(s) == 0 && sigaddset(s, SIGCHLD) == 0 &&
          sigprocmask(SIG_BLOCK, s, old) == 0 && !pending());
}
static void consume_single(const sigset_t *s) {
    int received = 0;
    CHECK(pending() && sigwait(s, &received) == 0 && received == SIGCHLD);
    CHECK(!pending());
}

static void merged(int bad) {
    struct registry r = {0};
    sigset_t set, previous;
    hold_notification(&set, &previous);
    for (int i=0; i<3; ++i) (void)add(&r, 31+i);
    for (size_t i=0; i<r.used; ++i) release(&r.slots[i]);
    for (size_t i=0; i<r.used; ++i) peek(&r.slots[i]);
    consume_single(&set);
    if (bad) {
        int raw; pid_t p = wait_for(-1, &raw, WNOHANG);
        CHECK(p > 0 && record(&r, p, raw) && r.left == 2 && !pending());
    }
    struct batch b = drain(&r);
    CHECK(b.end == EXHAUSTED && b.error == ECHILD && b.taken == (bad ? 2u : 3u) && r.left == 0);
    for (size_t i=0; i<r.used; ++i)
        CHECK(r.slots[i].harvested && r.slots[i].code == r.slots[i].expected);
    CHECK(sigprocmask(SIG_SETMASK, &previous, NULL) == 0);
    if (bad) {
        fputs("EXPECTED_BAD 202: one wait for one notification left two ready results with no other pending signal\n", stderr);
        exit(202);
    }
    puts("PASS coalesced: one observed notification, three ready statuses drained by actual identity");
}

static void mixed(int bad) {
    struct registry r = {0};
    struct task *fast = add(&r, 7), *slow = add(&r, 9);
    release(fast); peek(fast);
    struct batch a = drain(&r);
    CHECK(a.end == NO_EVENT && a.error == 0 && a.taken == 1 && r.left == 1);
    CHECK(fast->harvested && !slow->harvested);
    release(slow); peek(slow);
    a = drain(&r);
    CHECK(a.end == EXHAUSTED && a.error == ECHILD && a.taken == 1 && r.left == 0);
    if (bad) {
        fputs("EXPECTED_BAD 201: zero ended this batch temporarily; ECHILD ended the owned set\n", stderr);
        exit(201);
    }
    puts("PASS open batch: a gated live child made the first drain temporary, not exhaustive");
}

static void observation(int bad) {
    struct registry r = {0};
    struct task *t = add(&r, 5);
    release(t); peek(t); peek(t);
    CHECK(r.left == 1 && !t->harvested);
    struct batch b = drain(&r);
    CHECK(b.end == EXHAUSTED && b.taken == 1 && t->harvested && t->code == 5);
    if (bad) {
        fputs("EXPECTED_BAD 204: two WNOWAIT observations were not two collected results\n", stderr);
        exit(204);
    }
    puts("PASS observation: WNOWAIT repeated a status; waitpid consumed it exactly once");
}

static void identity(void) {
    struct registry r = {0};
    struct task *slow = add(&r, 11), *fast = add(&r, 12);
    release(fast); peek(fast);
    int raw = 0;
    CHECK(wait_for(slow->pid, &raw, WNOHANG) == 0);
    pid_t actual = wait_for(-1, &raw, WNOHANG);
    CHECK(actual == fast->pid && actual != slow->pid && record(&r, actual, raw));
    release(slow); peek(slow);
    struct batch b = drain(&r); CHECK(b.end == EXHAUSTED && b.taken == 1 && slow->code == 11);
    fputs("EXPECTED_BAD 203: any-child wait returned the ready child, not the caller's intended slot\n", stderr);
    exit(203);
}

static void double_owner(void) {
    struct registry r = {0};
    struct task *t = add(&r, 6);
    release(t);
    int raw;
    CHECK(wait_for(t->pid, &raw, 0) == t->pid && WIFEXITED(raw) && WEXITSTATUS(raw) == 6);
    /* Simulates a second code path consuming status without updating the sole collector's registry. */
    struct batch b = drain(&r);
    CHECK(b.end == MISMATCH && b.error == ECHILD && b.taken == 0 && r.left == 1);
    fputs("EXPECTED_BAD 205: a second collection owner left the registry inconsistent; no fake status issued\n", stderr);
    exit(205);
}

int main(int argc, char **argv) {
    struct sigaction own = {0};
    own.sa_handler = SIG_DFL;
    CHECK(sigemptyset(&own.sa_mask) == 0 && sigaction(SIGCHLD, &own, NULL) == 0);
    if (argc == 1) { merged(0); mixed(0); observation(0); return 0; }
    if (argc == 2 && !strcmp(argv[1], "bad-zero")) mixed(1);
    else if (argc == 2 && !strcmp(argv[1], "bad-one-per-signal")) merged(1);
    else if (argc == 2 && !strcmp(argv[1], "bad-identity")) identity();
    else if (argc == 2 && !strcmp(argv[1], "bad-peeking")) observation(1);
    else if (argc == 2 && !strcmp(argv[1], "bad-double-owner")) double_owner();
    else {
        fputs("usage: reap [bad-zero|bad-one-per-signal|bad-identity|bad-peeking|bad-double-owner]\n", stderr);
        return 2;
    }
    return 0;
}
