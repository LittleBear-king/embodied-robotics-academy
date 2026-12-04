#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

struct item { int fd; uintmax_t dev, ino; int want; };

static int flags(int fd) {
    int f = fcntl(fd, F_GETFD); CHECK(f >= 0); return f;
}

static int file(int cloexec) {
    char name[] = "/tmp/la009-owned-XXXXXX";
    int raw = mkostemp(name, O_CLOEXEC); CHECK(raw >= 0);
    int fd = open(name, O_RDWR | (cloexec ? O_CLOEXEC : 0));
    int removed = unlink(name); CHECK(removed == 0 && fd >= 0);
    CHECK(close(raw) == 0 && write(fd, "synthetic", 9) == 9);
    CHECK(lseek(fd, 2, SEEK_SET) == 2);
    return fd;
}

static struct item item(int fd, int want) {
    struct stat st; CHECK(fd >= 3 && fstat(fd, &st) == 0);
    return (struct item){fd, (uintmax_t)st.st_dev, (uintmax_t)st.st_ino, want};
}

static int same(struct item x) {
    struct stat st;
    if (fstat(x.fd, &st) == -1) { CHECK(errno == EBADF); return 0; }
    return x.dev == (uintmax_t)st.st_dev && x.ino == (uintmax_t)st.st_ino;
}

static int gone(int fd) {
    int s = fcntl(fd, F_GETFD); int e = errno;
    return s == -1 && e == EBADF;
}

static void expect_child(pid_t p) {
    int s; pid_t got;
    do { got = waitpid(p, &s, 0); } while (got == -1 && errno == EINTR);
    CHECK(got == p && WIFEXITED(s) && WEXITSTATUS(s) == 0);
}

static uintmax_t num(const char *s) {
    errno = 0; char *tail;
    CHECK(s[0] >= '0' && s[0] <= '9');
    uintmax_t n = strtoumax(s, &tail, 10);
    CHECK(errno == 0 && *tail == '\0');
    return n;
}

/* Private self-test branch. It only checks metadata of the supplied owned test slots. */
static void after(char **argv) {
    for (int i = 2; i <= 6; i += 4) {
        uintmax_t fd = num(argv[i]); uintmax_t want = num(argv[i + 3]);
        CHECK(fd >= 3 && fd <= INT_MAX && want <= 2);
        struct item x = {(int)fd, num(argv[i + 1]), num(argv[i + 2]), (int)want};
        if (x.want == 0) CHECK(gone(x.fd));
        else {
            CHECK(same(x) && !(flags(x.fd) & FD_CLOEXEC));
            if (x.want == 2) CHECK(lseek(x.fd, 0, SEEK_CUR) == 2);
        }
    }
}

static void child_exec(const char *self, struct item a, struct item b) {
    char cells[8][3 * sizeof(uintmax_t) + 2];
    const uintmax_t vals[] = {(uintmax_t)a.fd, a.dev, a.ino, (uintmax_t)a.want,
                               (uintmax_t)b.fd, b.dev, b.ino, (uintmax_t)b.want};
    for (size_t i = 0; i < sizeof vals / sizeof vals[0]; ++i) {
        int n = snprintf(cells[i], sizeof cells[i], "%" PRIuMAX, vals[i]);
        CHECK(n > 0 && (size_t)n < sizeof cells[i]);
    }
    char *args[] = {(char *)self, (char *)"--internal-observe",
                    cells[0], cells[1], cells[2], cells[3],
                    cells[4], cells[5], cells[6], cells[7], NULL};
    execv(self, args);
    _exit(90);
}

static void spawn(const char *self, struct item a, struct item b) {
    pid_t p = fork(); CHECK(p >= 0);
    if (p == 0) {
        CHECK(same(a) && same(b));
        CHECK(!!(flags(a.fd) & FD_CLOEXEC) == (a.want == 0));
        CHECK(!!(flags(b.fd) & FD_CLOEXEC) == (b.want == 0));
        child_exec(self, a, b);
    }
    expect_child(p);
    CHECK(same(a) && same(b));
}

static void open_scope(const char *self) {
    int keep = file(0); int drop = file(1);
    CHECK(!(flags(keep) & FD_CLOEXEC) && (flags(drop) & FD_CLOEXEC));
    int status = fcntl(drop, F_GETFL); CHECK(status >= 0 && !(status & O_CLOEXEC));
    spawn(self, item(keep, 2), item(drop, 0));
    CHECK(lseek(keep, 0, SEEK_CUR) == 2 && lseek(drop, 0, SEEK_CUR) == 2);
    CHECK(close(drop) == 0 && close(keep) == 0);
    puts("PASS open: within selected range only intended slot survived; parent slots unaffected");
}

static void protected_dup(const char *self) {
    int root = file(1);
    int d = fcntl(root, F_DUPFD_CLOEXEC, 3);
    CHECK(d >= 3 && d != root && (flags(d) & FD_CLOEXEC));
    spawn(self, item(root, 0), item(d, 0));
    CHECK(lseek(root, 0, SEEK_CUR) == 2 && lseek(d, 0, SEEK_CUR) == 2);
    CHECK(close(d) == 0 && close(root) == 0);
    puts("PASS duplicate: secure duplicate and original both closed across exec");
}

static void pipe_scope(const char *self) {
    int p[2]; CHECK(pipe2(p, O_CLOEXEC) == 0);
    CHECK((flags(p[0]) & FD_CLOEXEC) && (flags(p[1]) & FD_CLOEXEC));
    spawn(self, item(p[0], 0), item(p[1], 0));
    char x = '?';
    CHECK(write(p[1], "P", 1) == 1 && read(p[0], &x, 1) == 1 && x == 'P');
    CHECK(close(p[1]) == 0 && close(p[0]) == 0);
    puts("PASS pipe: both child slots closed after exec, both parent slots still functional");
}

static void bad_plain_dup(const char *self) {
    int root = file(1); int copy = dup(root); CHECK(copy >= 3);
    CHECK((flags(root) & FD_CLOEXEC) && !(flags(copy) & FD_CLOEXEC));
    spawn(self, item(root, 0), item(copy, 2));
    CHECK(close(copy) == 0 && close(root) == 0);
    fputs("EXPECTED_BAD plain-dup: new alias survived even though original was protected\n", stderr);
    exit(61);
}

static void bad_late_set(const char *self) {
    int data = file(0); int guard = file(1); int p[2];
    CHECK(pipe2(p, O_CLOEXEC) == 0);
    struct item leak = item(data, 2), drop = item(guard, 0);
    pid_t child = fork(); CHECK(child >= 0);
    if (child == 0) {
        CHECK(close(p[1]) == 0);
        char go = '?';
        CHECK(read(p[0], &go, 1) == 1 && go == 'G');
        CHECK(close(p[0]) == 0);
        CHECK(!(flags(data) & FD_CLOEXEC));
        child_exec(self, leak, drop);
    }
    CHECK(close(p[0]) == 0);
    CHECK(fcntl(data, F_SETFD, flags(data) | FD_CLOEXEC) == 0);
    CHECK(flags(data) & FD_CLOEXEC);
    CHECK(write(p[1], "G", 1) == 1 && close(p[1]) == 0);
    expect_child(child);
    CHECK(close(guard) == 0 && close(data) == 0);
    fputs("EXPECTED_BAD late-set: parent repaired only its own table after fork\n", stderr);
    exit(62);
}

static void bad_fork_assumption(void) {
    int fd = file(1); struct item x = item(fd, 0);
    pid_t p = fork(); CHECK(p >= 0);
    if (p == 0) {
        CHECK(same(x) && (flags(fd) & FD_CLOEXEC));
        _exit(0);
    }
    expect_child(p);
    CHECK(close(fd) == 0);
    fputs("EXPECTED_BAD fork-assumption: the mark did not close the forked child slot\n", stderr);
    exit(63);
}

int main(int argc, char **argv) {
    if (argc == 10 && strcmp(argv[1], "--internal-observe") == 0) {
        after(argv); return 0;
    }
    if (argc == 1) { open_scope(argv[0]); protected_dup(argv[0]); pipe_scope(argv[0]); return 0; }
    if (argc == 2 && strcmp(argv[1], "bad-plain-dup") == 0) bad_plain_dup(argv[0]);
    else if (argc == 2 && strcmp(argv[1], "bad-late-set") == 0) bad_late_set(argv[0]);
    else if (argc == 2 && strcmp(argv[1], "bad-fork-assumption") == 0) bad_fork_assumption();
    else {
        fputs("usage: execfd [bad-plain-dup|bad-late-set|bad-fork-assumption]\n", stderr);
        return 2;
    }
    return 0;
}
