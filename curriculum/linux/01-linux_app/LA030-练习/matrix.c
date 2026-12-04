#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef LA030_TRUSTED_WORKER
#error LA030_TRUSTED_WORKER must be the absolute path of the just-built private worker
#endif

enum launch { unknown, no_failure_receipt, exec_failed };
enum output { unread, empty, complete, malformed, limited };
enum conclusion { awaiting_proof, resident, start_failure, worker_nonzero,
                  timed_out, output_rejected, succeeded };

struct ledger {
    pid_t pid;
    int command_fd, output_fd, launch_fd;
    enum launch startup;
    int launch_errno;
    bool saw_resident, expired, collected, verified_drained, eof;
    int exit_code;
    enum output content;
    size_t seen, kept, dropped;
    unsigned char prefix[6];
};

enum shape { good, fail_exec, nonzero, late, short_output, small_capture };
enum { reporting_exec = 2, reporting_setup = 1, shared_exit = 19 };

static void failure(const char *operation)
{
    perror(operation);
    exit(70);
}

static void need(bool good_condition, const char *why)
{
    if (!good_condition) {
        fprintf(stderr, "HARNESS: %s\n", why);
        exit(71);
    }
}

static void close_owned(int fd)
{
    if (close(fd) < 0)
        failure("close");
}

static void drop(int *fd)
{
    need(*fd >= 0, "descriptor already retired");
    close_owned(*fd);
    *fd = -1;
}

static void new_pipe(int both[2])
{
    if (pipe2(both, O_CLOEXEC) < 0)
        failure("pipe2");
}

static pid_t wait_owned(pid_t id, int *status, int flags)
{
    pid_t p;
    do {
        p = waitpid(id, status, flags);
    } while (p < 0 && errno == EINTR);
    return p;
}

static void send_failure(int fd, int stage, int error)
{
    const int words[2] = { stage, error };
    const unsigned char *p = (const unsigned char *)words;
    size_t offset = 0;
    while (offset < sizeof words) {
        ssize_t n = write(fd, p + offset, sizeof words - offset);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            _exit(95);
        offset += (size_t)n;
    }
    _exit(shared_exit);
}

static struct ledger start(enum shape shape)
{
    struct sigaction setting;
    if (sigaction(SIGCHLD, NULL, &setting) < 0)
        failure("sigaction query");
    need(setting.sa_handler != SIG_IGN && !(setting.sa_flags & SA_NOCLDWAIT),
         "auto-reap is not the lesson fixture");
    for (int i = 0; i < 3; ++i)
        need(fcntl(i, F_GETFD) >= 0, "caller must provide fd 0, 1 and 2");

    const char *worker = LA030_TRUSTED_WORKER;
    const char *absent = LA030_TRUSTED_WORKER ".absent";
    need(worker[0] == '/', "trusted worker path must be absolute");
    int control[2], out[2], launch_status[2];
    new_pipe(control);
    new_pipe(out);
    new_pipe(launch_status);
    pid_t pid = fork();
    if (pid < 0)
        failure("fork");
    if (pid == 0) {
        if (dup2(control[0], STDIN_FILENO) < 0 ||
            dup2(out[1], STDOUT_FILENO) < 0)
            send_failure(launch_status[1], reporting_setup, errno);
        if (close(control[0]) < 0 || close(control[1]) < 0 ||
            close(out[0]) < 0 || close(out[1]) < 0 ||
            close(launch_status[0]) < 0)
            send_failure(launch_status[1], reporting_setup, errno);
        char *mode = shape == nonzero ? "nonzero" :
                     shape == short_output ? "short" : "good";
        char *const args[] = { "matrix-worker", mode, NULL };
        char *const env[] = { NULL };
        execve(shape == fail_exec ? absent : worker, args, env);
        send_failure(launch_status[1], reporting_exec, errno);
    }

    close_owned(control[0]);
    close_owned(out[1]);
    close_owned(launch_status[1]);
    return (struct ledger){ .pid = pid, .command_fd = control[1],
                            .output_fd = out[0], .launch_fd = launch_status[0],
                            .startup = unknown, .exit_code = -1, .content = unread };
}

static void read_launch(struct ledger *row)
{
    int words[2] = {0, 0};
    unsigned char bytes[sizeof words + 1];
    size_t length = 0;
    for (;;) {
        ssize_t n = read(row->launch_fd, bytes + length, sizeof bytes - length);
        if (n < 0) {
            if (errno == EINTR)
                continue;
            failure("read launch");
        }
        if (n == 0)
            break;
        length += (size_t)n;
        need(length <= sizeof words, "oversize launch receipt");
    }
    drop(&row->launch_fd);
    if (length == 0) {
        row->startup = no_failure_receipt;
        return;
    }
    need(length == sizeof words, "partial launch receipt");
    memcpy(words, bytes, sizeof words);
    need(words[0] == reporting_exec && words[1] > 0, "setup failure or invalid receipt");
    row->startup = exec_failed;
    row->launch_errno = words[1];
}

static void prove_resident(struct ledger *row)
{
    int status = 0;
    need(row->startup == no_failure_receipt &&
         wait_owned(row->pid, &status, WNOHANG) == 0,
         "gated process stopped before the checkpoint");
    row->saw_resident = true;
}

static void collect(struct ledger *row)
{
    int status = 0;
    pid_t actual = wait_owned(row->pid, &status, 0);
    if (actual < 0)
        failure("waitpid");
    need(actual == row->pid && WIFEXITED(status), "wrong owned exit result");
    row->exit_code = WEXITSTATUS(status);
    row->collected = true;
    actual = wait_owned(row->pid, &status, WNOHANG);
    int saved = errno;
    need(actual == -1 && saved == ECHILD, "second wait did not yield ECHILD");
    row->verified_drained = true;
}

static void drain(struct ledger *row, size_t keep_limit)
{
    unsigned char chunk[4];
    need(keep_limit <= sizeof row->prefix, "invalid prefix limit");
    for (;;) {
        ssize_t n = read(row->output_fd, chunk, sizeof chunk);
        if (n < 0) {
            if (errno == EINTR)
                continue;
            failure("read output");
        }
        if (n == 0)
            break;
        size_t count = (size_t)n;
        need(row->seen <= 6 && count <= 6 - row->seen, "unexpected large output");
        size_t room = keep_limit - row->kept;
        size_t preserve = count < room ? count : room;
        memcpy(row->prefix + row->kept, chunk, preserve);
        row->seen += count;
        row->kept += preserve;
        row->dropped += count - preserve;
    }
    row->eof = true;
    drop(&row->output_fd);
    if (row->seen == 0)
        row->content = empty;
    else if (row->dropped != 0)
        row->content = limited;
    else if (row->seen == 6 && memcmp(row->prefix, "CAL=7\n", 6) == 0)
        row->content = complete;
    else
        row->content = malformed;
}

static bool cleanup_complete(const struct ledger *row)
{
    return row->collected && row->verified_drained && row->eof &&
           row->seen == row->kept + row->dropped &&
           row->command_fd < 0 && row->launch_fd < 0 && row->output_fd < 0;
}

static enum conclusion summarize(const struct ledger *row)
{
    if (row->startup == exec_failed)
        return start_failure;
    if (row->expired)
        return timed_out;
    if (!row->collected)
        return row->saw_resident ? resident : awaiting_proof;
    if (row->exit_code != 0)
        return worker_nonzero;
    if (row->content == unread)
        return awaiting_proof;
    if (row->content != complete)
        return output_rejected;
    return cleanup_complete(row) ? succeeded : awaiting_proof;
}

static bool conclude_expired(unsigned long sample, unsigned long cutoff,
                             bool verified_result)
{
    return sample >= cutoff && !verified_result;
}

static struct ledger run(enum shape shape)
{
    struct ledger row = start(shape);
    read_launch(&row);
    if (shape == fail_exec) {
        need(row.startup == exec_failed && row.launch_errno == ENOENT &&
             summarize(&row) == start_failure, "missing fixture must produce exec ENOENT");
    } else {
        prove_resident(&row);
        need(summarize(&row) == resident && !cleanup_complete(&row),
             "held worker does not prove completion");
        if (shape == late) {
            need(!conclude_expired(99, 100, false), "early synthetic time expired");
            row.expired = conclude_expired(100, 100, false);
            prove_resident(&row);
            need(row.expired && summarize(&row) == timed_out &&
                 !cleanup_complete(&row), "synthetic deadline did not retain ownership");
        }
    }

    drop(&row.command_fd);
    collect(&row);
    need(!cleanup_complete(&row) && row.content == unread && row.output_fd >= 0,
         "after reap the output obligation is still outstanding");
    drain(&row, shape == small_capture ? 3U : 6U);
    need(cleanup_complete(&row), "cleanup receipt incomplete");
    switch (shape) {
    case good:
        need(row.exit_code == 0 && summarize(&row) == succeeded,
             "normal worker row mismatch");
        break;
    case fail_exec:
        need(row.exit_code == shared_exit && row.content == empty &&
             summarize(&row) == start_failure, "failed exec row mismatch");
        break;
    case nonzero:
        need(row.exit_code == shared_exit && row.content == complete &&
             summarize(&row) == worker_nonzero, "worker nonzero row mismatch");
        break;
    case late:
        need(row.exit_code == 0 && row.content == complete &&
             summarize(&row) == timed_out, "late exit changed deadline verdict");
        break;
    case short_output:
        need(row.exit_code == 0 && row.seen == 5 && row.content == malformed &&
             summarize(&row) == output_rejected, "short output accepted");
        break;
    case small_capture:
        need(row.exit_code == 0 && row.seen == 6 && row.kept == 3 &&
             row.dropped == 3 && memcmp(row.prefix, "CAL", 3) == 0 &&
             row.content == limited && summarize(&row) == output_rejected,
             "limited output ledger mismatch");
        break;
    }
    return row;
}

static int model(void)
{
    struct ledger row = { .startup = no_failure_receipt, .exit_code = -1,
                          .content = unread, .command_fd = 8,
                          .launch_fd = -1, .output_fd = 9 };
    need(summarize(&row) == awaiting_proof, "clean launch channel alone not resident");
    row.saw_resident = true;
    need(summarize(&row) == resident && !cleanup_complete(&row), "held row invalid");
    row.expired = conclude_expired(100, 100, false);
    need(summarize(&row) == timed_out && !cleanup_complete(&row), "timed out row invalid");
    row.command_fd = -1;
    row.collected = true;
    row.verified_drained = true;
    row.exit_code = 0;
    need(summarize(&row) == timed_out && !cleanup_complete(&row), "collected row invalid");
    row.output_fd = -1;
    row.eof = true;
    row.seen = row.kept = 6;
    row.content = complete;
    need(summarize(&row) == timed_out && cleanup_complete(&row), "cleanup changed verdict");
    puts("PASS matrix-model: startup hint, residence, deadline, reap and cleanup remain distinct");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "matrix-model") == 0)
        return model();
    if (strcmp(mode, "--bad-code") == 0) {
        struct ledger a = run(fail_exec), b = run(nonzero);
        need(a.exit_code == b.exit_code && summarize(&a) != summarize(&b),
             "same-code counterexample invalid");
        puts("REJECT exit-code-is-startup: same code 19, different launch receipts");
        return 241;
    }
    if (strcmp(mode, "--bad-timeout") == 0) {
        (void)run(late);
        puts("REJECT later-success-erases-timeout: synthetic deadline remained expired after clean exit");
        return 242;
    }
    if (strcmp(mode, "--bad-eof") == 0) {
        (void)run(short_output);
        puts("REJECT eof-is-complete: five bytes and EOF were not a full record");
        return 243;
    }
    if (strcmp(mode, "--bad-cleanup") == 0) {
        (void)run(good);
        puts("REJECT reaped-is-cleaned: output was still owned after exact reap");
        return 244;
    }
    if (strcmp(mode, "resident") == 0) {
        (void)run(good);
        puts("PASS resident: held and not complete; released to exit=0, output complete, cleanup confirmed");
    } else if (strcmp(mode, "launch-failure") == 0) {
        (void)run(fail_exec);
        puts("PASS launch-failure: trusted missing path, exec ENOENT, exit=19, output empty, cleanup confirmed");
    } else if (strcmp(mode, "nonzero") == 0) {
        (void)run(nonzero);
        puts("PASS nonzero: no launch failure receipt, exit=19, output complete, cleanup confirmed");
    } else if (strcmp(mode, "timeout") == 0) {
        (void)run(late);
        puts("PASS timeout: synthetic expiry with real held child; exit=0, output complete, cleanup confirmed");
    } else if (strcmp(mode, "output-short") == 0) {
        (void)run(short_output);
        puts("PASS output-short: exit=0, five bytes with EOF rejected, cleanup confirmed");
    } else if (strcmp(mode, "capture-limit") == 0) {
        (void)run(small_capture);
        puts("PASS capture-limit: exit=0, seen=6 kept=3 dropped=3 EOF, cleanup confirmed");
    } else {
        return 64;
    }
    return 0;
}
