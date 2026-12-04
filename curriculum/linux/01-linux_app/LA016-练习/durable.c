#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

static void write_all(int fd, const char *p, size_t n) {
    size_t i = 0;
    while (i < n) {
        ssize_t k = write(fd, p + i, n - i); int e = errno;
        if (k == -1 && e == EINTR) continue;
        CHECK(k > 0 && (size_t)k <= n - i);
        i += (size_t)k;
    }
}

static void saw(int fd, const char *text) {
    char b[24]; size_t n = strlen(text), i = 0;
    CHECK(n < sizeof b);
    while (i < sizeof b) {
        ssize_t got = pread(fd, b + i, sizeof b - i, (off_t)i);
        int e = errno;
        if (got == -1 && e == EINTR) continue;
        CHECK(got >= 0);
        if (got == 0) break;
        i += (size_t)got;
    }
    CHECK(i == n && memcmp(b, text, n) == 0);
}

static int at_open(int dir, const char *name) {
    int fd = openat(dir, name, O_RDONLY | O_CLOEXEC); CHECK(fd >= 0); return fd;
}
static void named(int dir, const char *name, const char *text) {
    int fd = at_open(dir, name); saw(fd, text); CHECK(close(fd) == 0);
}

static void real_sequence(void) {
    char d[] = "/tmp/la016-owned-XXXXXX";
    CHECK(mkdtemp(d) != NULL);
    int dir = open(d, O_RDONLY | O_DIRECTORY | O_CLOEXEC); CHECK(dir >= 0);
    int old = openat(dir, "live", O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    CHECK(old >= 0);
    write_all(old, "old-snapshot\n", 13);
    CHECK(fsync(old) == 0 && close(old) == 0 && fsync(dir) == 0);
    int retained = at_open(dir, "live");

    int next = openat(dir, "next", O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    CHECK(next >= 0);
    write_all(next, "new-", 4);
    write_all(next, "snapshot\n", 9);
    named(dir, "next", "new-snapshot\n");
    named(dir, "live", "old-snapshot\n");
    puts("KERNEL write-complete: candidate readable; current public name still old");

    CHECK(fsync(next) == 0);
    CHECK(close(next) == 0);
    named(dir, "live", "old-snapshot\n");
    puts("KERNEL file-fsync: file sync returned success; public name still old");

    CHECK(renameat(dir, "next", dir, "live") == 0);
    named(dir, "live", "new-snapshot\n");
    saw(retained, "old-snapshot\n");
    puts("KERNEL rename: new open sees new; retained descriptor old; no directory sync yet");

    CHECK(fsync(dir) == 0);
    named(dir, "live", "new-snapshot\n");
    puts("KERNEL directory-fsync: returned success; no power-loss observation");

    CHECK(close(retained) == 0 && unlinkat(dir, "live", 0) == 0);
    CHECK(close(dir) == 0 && rmdir(d) == 0);
    puts("PASS real order: checked data and directory synchronization on owned files");
}

struct model { int complete, file_sync, renamed, dir_sync, error; };
enum signal { WRITE_FINISHED, FILE_OK, FILE_ERROR, NAME_OK, DIR_OK, DIR_ERROR };
enum status { NOT_SWITCHED, VISIBLE_WITHOUT_ACK, SYNC_STEPS_COMPLETE };
enum possible { OLD_VALID = 1, NEW_VALID = 2, NEW_UNVERIFIED = 4 };

static void apply(struct model *m, enum signal s) {
    switch (s) {
    case WRITE_FINISHED: CHECK(!m->complete); m->complete = 1; break;
    case FILE_OK: CHECK(m->complete && !m->error); m->file_sync = 1; break;
    case FILE_ERROR: CHECK(m->complete && !m->file_sync); m->error = 1; break;
    case NAME_OK: CHECK(m->complete && !m->renamed && !m->error); m->renamed = 1; break;
    case DIR_OK: CHECK(m->renamed && !m->error); m->dir_sync = 1; break;
    case DIR_ERROR: CHECK(m->renamed && !m->dir_sync); m->error = 1; break;
    }
}
static enum status acknowledge(const struct model *m) {
    if (!m->renamed) return NOT_SWITCHED;
    if (m->complete && m->file_sync && m->dir_sync && !m->error) return SYNC_STEPS_COMPLETE;
    return VISIBLE_WITHOUT_ACK;
}

/* Invented recovery witnesses only. Not an exhaustive or predictive filesystem model. */
static unsigned witnesses(const struct model *m) {
    if (!m->renamed) return OLD_VALID;
    unsigned states = NEW_VALID;
    if (!m->dir_sync) states |= OLD_VALID;
    if (!m->file_sync) states |= NEW_UNVERIFIED;
    return states;
}

static void paper_cuts(void) {
    struct model m = {0};
    CHECK(acknowledge(&m) == NOT_SWITCHED && witnesses(&m) == OLD_VALID);
    apply(&m, WRITE_FINISHED);
    CHECK(acknowledge(&m) == NOT_SWITCHED && witnesses(&m) == OLD_VALID);
    apply(&m, FILE_OK);
    CHECK(acknowledge(&m) == NOT_SWITCHED && witnesses(&m) == OLD_VALID);
    apply(&m, NAME_OK);
    CHECK(acknowledge(&m) == VISIBLE_WITHOUT_ACK && witnesses(&m) == (OLD_VALID | NEW_VALID));
    apply(&m, DIR_OK);
    CHECK(acknowledge(&m) == SYNC_STEPS_COMPLETE && witnesses(&m) == NEW_VALID);
    puts("PASS model cuts: write, file sync, visible name, directory sync checked separately");
}

static void paper_errors(void) {
    struct model a = {0}, b = {0};
    apply(&a, WRITE_FINISHED); apply(&a, FILE_ERROR);
    CHECK(a.error && acknowledge(&a) == NOT_SWITCHED);
    CHECK(witnesses(&a) == OLD_VALID);
    apply(&b, WRITE_FINISHED); apply(&b, FILE_OK);
    apply(&b, NAME_OK); apply(&b, DIR_ERROR);
    CHECK(b.error && b.renamed && acknowledge(&b) == VISIBLE_WITHOUT_ACK);
    CHECK(witnesses(&b) == (OLD_VALID | NEW_VALID));
    puts("PASS model errors: refuse requested completion on both sides of rename");
}

static void file_only(void) {
    struct model m = {0};
    apply(&m, WRITE_FINISHED); apply(&m, FILE_OK); apply(&m, NAME_OK);
    CHECK(acknowledge(&m) == VISIBLE_WITHOUT_ACK && (witnesses(&m) & OLD_VALID));
    fputs("EXPECTED_BAD 131 model: file sync and visible rename alone do not certify name recovery\n", stderr);
    exit(131);
}

static void dir_only(void) {
    struct model m = {0};
    apply(&m, WRITE_FINISHED); apply(&m, NAME_OK); apply(&m, DIR_OK);
    CHECK(acknowledge(&m) == VISIBLE_WITHOUT_ACK && (witnesses(&m) & NEW_UNVERIFIED));
    fputs("EXPECTED_BAD 132 model: directory sync was not a proof of candidate-data sync\n", stderr);
    exit(132);
}

static void ack_after_error(void) {
    struct model m = {0};
    apply(&m, WRITE_FINISHED); apply(&m, FILE_OK); apply(&m, NAME_OK);
    apply(&m, DIR_ERROR);
    CHECK(m.renamed && m.error && acknowledge(&m) == VISIBLE_WITHOUT_ACK);
    fputs("EXPECTED_BAD 133 model: visible version did not authorize acknowledgement after simulated sync error\n", stderr);
    exit(133);
}

int main(int argc, char **argv) {
    if (argc == 1) { real_sequence(); paper_cuts(); paper_errors(); return 0; }
    if (argc == 2 && !strcmp(argv[1], "bad-file-only")) file_only();
    else if (argc == 2 && !strcmp(argv[1], "bad-directory-only")) dir_only();
    else if (argc == 2 && !strcmp(argv[1], "bad-ack-after-error")) ack_after_error();
    else {
        fputs("usage: durable [bad-file-only|bad-directory-only|bad-ack-after-error]\n", stderr);
        return 2;
    }
    return 0;
}
