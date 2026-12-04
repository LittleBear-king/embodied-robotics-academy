#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

struct owned {
    pid_t pid;
    int gate;
};

struct fixture {
    struct owned leader;
    struct owned member;
    struct owned other;
};

struct identities {
    pid_t leader;
    pid_t worker;
};

static void die(const char *message)
{
    perror(message);
    exit(70);
}

static void need(bool ok, const char *message)
{
    if (!ok) {
        fprintf(stderr, "HARNESS: %s\n", message);
        exit(71);
    }
}

static void close_checked(int fd)
{
    if (close(fd) < 0)
        die("close");
}

static void new_pipe(int fd[2])
{
    if (pipe(fd) < 0)
        die("pipe");
}

static bool put_all(int fd, const void *data, size_t size)
{
    const unsigned char *p = data;
    size_t done = 0;
    while (done < size) {
        ssize_t n = write(fd, p + done, size - done);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return false;
        done += (size_t)n;
    }
    return true;
}

static bool take_all(int fd, void *data, size_t size)
{
    unsigned char *p = data;
    size_t done = 0;
    while (done < size) {
        ssize_t n = read(fd, p + done, size - done);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return false;
        done += (size_t)n;
    }
    return true;
}

static bool gate_eof(int fd)
{
    unsigned char byte = 0;
    ssize_t n;
    do {
        n = read(fd, &byte, 1);
    } while (n < 0 && errno == EINTR);
    return n == 0;
}

static pid_t take_status(pid_t id, int *status, int options)
{
    pid_t p;
    do {
        p = waitpid(id, status, options);
    } while (p < 0 && errno == EINTR);
    return p;
}

static bool has_code(int status, int code)
{
    return WIFEXITED(status) && WEXITSTATUS(status) == code;
}

static struct owned start(bool change_group, pid_t group, int earlier_a,
                          int earlier_b, int code)
{
    int ready[2], gate[2];
    new_pipe(ready);
    new_pipe(gate);
    pid_t pid = fork();
    if (pid < 0)
        die("fork");
    if (pid == 0) {
        if (close(ready[0]) < 0 || close(gate[1]) < 0)
            _exit(90);
        if ((earlier_a >= 0 && close(earlier_a) < 0) ||
            (earlier_b >= 0 && close(earlier_b) < 0))
            _exit(91);
        if (change_group && setpgid(0, group) < 0)
            _exit(92);
        const unsigned char ok = 0xa5;
        if (!put_all(ready[1], &ok, 1) || close(ready[1]) < 0)
            _exit(93);
        if (!gate_eof(gate[0]) || close(gate[0]) < 0)
            _exit(94);
        _exit(code);
    }
    close_checked(ready[1]);
    close_checked(gate[0]);
    unsigned char ok = 0;
    bool received = take_all(ready[0], &ok, 1);
    close_checked(ready[0]);
    need(received && ok == 0xa5, "trusted child did not announce readiness");
    return (struct owned){ .pid = pid, .gate = gate[1] };
}

static struct fixture collect_fixture(pid_t parent_group)
{
    struct fixture f;
    f.leader = start(true, 0, -1, -1, 17);
    f.member = start(true, f.leader.pid, f.leader.gate, -1, 23);
    f.other = start(false, 0, f.leader.gate, f.member.gate, 31);
    need(f.leader.pid > 1, "group selector requires a group above one");
    need(getpgid(f.leader.pid) == f.leader.pid, "leader did not form group");
    need(getpgid(f.member.pid) == f.leader.pid, "member did not join group");
    need(getpgid(f.other.pid) == parent_group, "other did not inherit group");
    need(f.leader.pid != parent_group && getpgrp() == parent_group,
         "experiment must not move supervisor");
    return f;
}

static void release(struct owned *child)
{
    need(child->gate >= 0, "double release");
    close_checked(child->gate);
    child->gate = -1;
}

static void check_reap(pid_t selector, pid_t expected, int code)
{
    int status = 0;
    need(take_status(selector, &status, 0) == expected,
         "did not reap the expected owned child");
    need(has_code(status, code), "trusted child exit code mismatch");
}

static bool no_child(pid_t selector)
{
    int status = 0;
    pid_t p = take_status(selector, &status, WNOHANG);
    int saved = errno;
    return p == -1 && saved == ECHILD;
}

static int nested(bool negative)
{
    int ready[2], gate[2];
    new_pipe(ready);
    new_pipe(gate);
    pid_t leader = fork();
    if (leader < 0)
        die("fork");
    if (leader == 0) {
        if (close(ready[0]) < 0 || close(gate[1]) < 0 ||
            setpgid(0, 0) < 0)
            _exit(95);
        int hold[2];
        if (pipe(hold) < 0)
            _exit(96);
        pid_t worker = fork();
        if (worker < 0)
            _exit(97);
        if (worker == 0) {
            if (close(hold[1]) < 0 || close(ready[1]) < 0 ||
                close(gate[0]) < 0 || !gate_eof(hold[0]) ||
                close(hold[0]) < 0)
                _exit(98);
            _exit(27);
        }
        const struct identities ids = { .leader = getpid(), .worker = worker };
        if (close(hold[0]) < 0 || !put_all(ready[1], &ids, sizeof ids) ||
            close(ready[1]) < 0 || !gate_eof(gate[0]) ||
            close(gate[0]) < 0 || close(hold[1]) < 0)
            _exit(99);
        int status = 0;
        if (take_status(worker, &status, 0) != worker || !has_code(status, 27))
            _exit(100);
        _exit(44);
    }
    close_checked(ready[1]);
    close_checked(gate[0]);
    struct identities ids = {0, 0};
    bool received = take_all(ready[0], &ids, sizeof ids);
    close_checked(ready[0]);
    need(received && leader > 1 && ids.leader == leader && ids.worker > 1 &&
         ids.worker != leader, "owned fork-tree identities missing");
    need(getpgid(leader) == leader && getpgid(ids.worker) == leader,
         "both levels must be in the private experimental group");
    bool only_direct = no_child(ids.worker);
    int status = 0;
    bool group_pending = take_status(-leader, &status, WNOHANG) == 0;
    close_checked(gate[1]);
    check_reap(leader, leader, 44);
    need(only_direct && group_pending && no_child(-leader),
         "waitability did not match direct child ownership");
    if (negative) {
        puts("REJECT waitable-every-member: descendant observed in group, exact wait=ECHILD");
        return 244;
    }
    puts("PASS wait-scope: same private group, root wait for grandchild=ECHILD; its parent reaped it");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "wait-scope") == 0 ||
        strcmp(mode, "--bad-wait-scope") == 0)
        return nested(strcmp(mode, "wait-scope") != 0);
    bool membership = strcmp(mode, "membership") == 0;
    bool survivor = strcmp(mode, "survivor") == 0;
    bool selector = strcmp(mode, "selector") == 0;
    bool bad_leader = strcmp(mode, "--bad-leader") == 0;
    bool bad_group = strcmp(mode, "--bad-group") == 0;
    bool bad_empty = strcmp(mode, "--bad-empty") == 0;
    if (!membership && !survivor && !selector && !bad_leader &&
        !bad_group && !bad_empty)
        return 64;

    pid_t parent_group = getpgrp();
    struct fixture f = collect_fixture(parent_group);
    int status = 0;
    need(take_status(-f.leader.pid, &status, WNOHANG) == 0,
         "held group children should yield no event");
    need(take_status(f.other.pid, &status, WNOHANG) == 0,
         "out-of-group child should still be held");

    release(&f.leader);
    check_reap(-f.leader.pid, f.leader.pid, 17);
    need(take_status(f.member.pid, &status, WNOHANG) == 0 &&
         getpgid(f.member.pid) == f.leader.pid,
         "live gated member must retain its group after leader is reaped");

    release(&f.member);
    check_reap(-f.leader.pid, f.member.pid, 23);
    need(no_child(-f.leader.pid), "group selector should have no children");
    need(take_status(f.other.pid, &status, WNOHANG) == 0,
         "empty group selector must not account for live outside child");
    release(&f.other);
    check_reap(f.other.pid, f.other.pid, 31);
    need(no_child(f.other.pid) && getpgrp() == parent_group,
         "ownership cleanup or caller group check failed");

    if (membership)
        puts("PASS membership: leader PID is PGID, member joins, outsider and parent stay");
    if (survivor)
        puts("PASS survivor: leader reaped=17, held member remains in old PGID, member reaped=23");
    if (selector)
        puts("PASS selector: held group=0, drained group=ECHILD, outside child still exists");
    if (bad_leader) {
        puts("REJECT leader-is-group: after leader reap, gated member still in its old group");
        return 241;
    }
    if (bad_group) {
        puts("REJECT child-means-shared-pgid: direct children can differ in grouping");
        return 242;
    }
    if (bad_empty) {
        puts("REJECT empty-group-means-no-children: ECHILD for selected group, other child still held");
        return 243;
    }
    return 0;
}
