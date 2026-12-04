#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/uio.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

struct suite { int a,b,observer; };
enum { EACH = 24, WIDTH = 4, ALL = 2 * EACH * WIDTH };

static struct suite fixture(int append, const char *seed) {
    char name[] = "/tmp/la014-owned-XXXXXX";
    int fd = mkstemp(name); CHECK(fd >= 0);
    size_t n = strlen(seed);
    if (n) CHECK(write(fd, seed, n) == (ssize_t)n);
    int flags = O_WRONLY | O_CLOEXEC | (append ? O_APPEND : 0);
    int a = open(name, flags), b = open(name, flags);
    int r = open(name, O_RDONLY | O_CLOEXEC);
    int removed = unlink(name);
    CHECK(removed == 0 && close(fd) == 0 && a >= 0 && b >= 0 && r >= 0);
    int af = fcntl(a, F_GETFL), bf = fcntl(b, F_GETFL);
    CHECK(af >= 0 && bf >= 0 && !!(af & O_APPEND) == append &&
          !!(bf & O_APPEND) == append);
    return (struct suite){a,b,r};
}

static void shut(struct suite g) {
    CHECK(close(g.a) == 0 && close(g.b) == 0 && close(g.observer) == 0);
}

static size_t snapshot(int fd, char *p, size_t cap) {
    size_t i = 0;
    while (i < cap) {
        ssize_t n = pread(fd, p + i, cap - i, (off_t)i);
        int e = errno;
        if (n == -1 && e == EINTR) continue;
        CHECK(n >= 0);
        if (n == 0) break;
        i += (size_t)n;
    }
    return i;
}

static void expect(int fd, const char *want) {
    char data[ALL + 1]; size_t n = strlen(want);
    CHECK(n < sizeof data && snapshot(fd, data, sizeof data) == n);
    CHECK(!memcmp(data, want, n));
}

static void position(void) {
    struct suite g = fixture(1, "BASE\n");
    CHECK(lseek(g.a, 0, SEEK_SET) == 0 && lseek(g.b, 1, SEEK_SET) == 1);
    CHECK(write(g.a, "A\n", 2) == 2 && lseek(g.a, 0, SEEK_CUR) == 7);
    CHECK(lseek(g.b, 0, SEEK_CUR) == 1);
    CHECK(write(g.b, "B\n", 2) == 2 && lseek(g.b, 0, SEEK_CUR) == 9);
    CHECK(lseek(g.a, 0, SEEK_CUR) == 7);
    expect(g.observer, "BASE\nA\nB\n");
    shut(g);
    puts("PASS placement: independent cursors did not replace per-write append selection");
}

static void scatter(void) {
    struct suite g = fixture(1, "");
    char p[] = "A:", body[] = "xy", end[] = "\n";
    struct iovec v[] = {{p, 2}, {body, 2}, {end, 1}};
    CHECK(writev(g.a, v, 3) == 5);
    CHECK(write(g.b, "B:z\n", 4) == 4);
    expect(g.observer, "A:xy\nB:z\n");
    shut(g);
    puts("PASS gather: three fragments formed one checked writev request");
}

struct worker { int fd; char name; pthread_barrier_t *start; int complete; };
static void gate(pthread_barrier_t *p) {
    int rc = pthread_barrier_wait(p);
    CHECK(rc == 0 || rc == PTHREAD_BARRIER_SERIAL_THREAD);
}
static void *work(void *ctx) {
    struct worker *w = ctx;
    gate(w->start);
    for (int i = 0; i < EACH; ++i) {
        char row[WIDTH] = {w->name, (char)('0' + i / 10), (char)('0' + i % 10), '\n'};
        /* The test expects this one request to complete. It does not hide partial success with a retry. */
        if (write(w->fd, row, sizeof row) != (ssize_t)sizeof row) return NULL;
        ++w->complete;
    }
    return NULL;
}
static void concurrent(void) {
    struct suite g = fixture(1, "");
    pthread_barrier_t start;
    CHECK(pthread_barrier_init(&start, NULL, 3) == 0);
    struct worker a = {g.a,'A',&start,0}, b = {g.b,'B',&start,0};
    pthread_t x,y;
    CHECK(pthread_create(&x, NULL, work, &a) == 0);
    CHECK(pthread_create(&y, NULL, work, &b) == 0);
    gate(&start);
    CHECK(pthread_join(x, NULL) == 0 && pthread_join(y, NULL) == 0);
    CHECK(pthread_barrier_destroy(&start) == 0);
    CHECK(a.complete == EACH && b.complete == EACH);
    char data[ALL + 1];
    CHECK(snapshot(g.observer, data, sizeof data) == ALL);
    int next[2] = {0, 0};
    for (size_t i = 0; i < ALL; i += WIDTH) {
        CHECK((data[i] == 'A' || data[i] == 'B') &&
              data[i+1] >= '0' && data[i+1] <= '9' &&
              data[i+2] >= '0' && data[i+2] <= '9' && data[i+3] == '\n');
        int author = data[i] == 'A' ? 0 : 1;
        int number = (data[i+1] - '0') * 10 + data[i+2] - '0';
        CHECK(number == next[author] && next[author] < EACH);
        ++next[author];
    }
    CHECK(next[0] == EACH && next[1] == EACH);
    shut(g);
    puts("PASS concurrent: 2 x 24 intact records; neither global author order nor interleaving required");
}

static void bad_split(void) {
    struct suite g = fixture(1, "");
    CHECK(write(g.a, "A:", 2) == 2);
    CHECK(write(g.b, "B:b\n", 4) == 4);
    CHECK(write(g.a, "a\n", 2) == 2);
    expect(g.observer, "A:B:b\na\n");
    shut(g);
    fputs("EXPECTED_BAD split: each append succeeded but A's record was fragmented by B\n", stderr);
    exit(111);
}

static void bad_seek_end(void) {
    struct suite g = fixture(0, "P\n");
    CHECK(lseek(g.a, 0, SEEK_END) == 2 && lseek(g.b, 0, SEEK_END) == 2);
    CHECK(write(g.a, "A\n", 2) == 2);
    expect(g.observer, "P\nA\n");
    CHECK(write(g.b, "B\n", 2) == 2);
    expect(g.observer, "P\nB\n");
    shut(g);
    fputs("EXPECTED_BAD seek-end: two remembered ends were not one append per write\n", stderr);
    exit(112);
}

static ssize_t capped(int fd, const char *p, size_t n) {
    return write(fd, p, n < 2 ? n : 2);
}
static void bad_retry(void) {
    static const char row[] = "A:a\n";
    struct suite g = fixture(1, "");
    CHECK(capped(g.a, row, sizeof row - 1) == 2);
    expect(g.observer, "A:");
    CHECK(write(g.a, row, sizeof row - 1) == (ssize_t)(sizeof row - 1));
    expect(g.observer, "A:A:a\n");
    shut(g);
    fputs("EXPECTED_BAD retry: capped accepted prefix was duplicated by full replay\n", stderr);
    exit(113);
}

int main(int argc, char **argv) {
    if (argc == 1) { position(); scatter(); concurrent(); return 0; }
    if (argc == 2 && strcmp(argv[1], "bad-split") == 0) bad_split();
    else if (argc == 2 && strcmp(argv[1], "bad-seek-end") == 0) bad_seek_end();
    else if (argc == 2 && strcmp(argv[1], "bad-retry") == 0) bad_retry();
    else {
        fputs("usage: append [bad-split|bad-seek-end|bad-retry]\n", stderr);
        return 2;
    }
    return 0;
}
