#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

static size_t page(void) {
    long n = sysconf(_SC_PAGESIZE); CHECK(n > 1 && n <= 65536);
    return (size_t)n;
}
static int tiny_file(size_t n) {
    char p[] = "/tmp/la017-owned-XXXXXX";
    int fd = mkstemp(p); CHECK(fd >= 0 && unlink(p) == 0);
    CHECK(ftruncate(fd, (off_t)n) == 0);
    return fd;
}
static unsigned char *map_file(int fd, size_t n, int prot, int how, off_t at) {
    void *p = mmap(NULL, n, prot, how, fd, at); CHECK(p != MAP_FAILED); return p;
}
static unsigned char *map_anon(size_t n) {
    void *p = mmap(NULL, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    CHECK(p != MAP_FAILED);
    return p;
}
static void marker(int fd, off_t at, unsigned char v) {
    CHECK(pwrite(fd, &v, 1, at) == 1);
}
static void see(int fd, off_t at, unsigned char expect) {
    unsigned char x = 0;
    CHECK(pread(fd, &x, 1, at) == 1 && x == expect);
}
static int inside(size_t extent, size_t at, size_t need) {
    return at <= extent && need <= extent - at;
}

static void shared(void) {
    size_t n = page();
    int fd = tiny_file(n);
    marker(fd, 0, 'A');
    CHECK(lseek(fd, 0, SEEK_CUR) == 0);
    unsigned char *w = map_file(fd, n, PROT_READ | PROT_WRITE, MAP_SHARED, 0);
    const unsigned char *r = map_file(fd, n, PROT_READ, MAP_SHARED, 0);
    CHECK(w[0] == 'A' && r[0] == 'A');
    w[0] = 'S'; w[n - 1] = 'T';
    CHECK(msync(w, n, MS_SYNC) == 0);
    CHECK(r[0] == 'S' && r[n - 1] == 'T');
    see(fd, 0, 'S'); see(fd, (off_t)n - 1, 'T');
    CHECK(lseek(fd, 0, SEEK_CUR) == 0);
    CHECK(munmap(w, n) == 0 && munmap((void *)r, n) == 0 && close(fd) == 0);
    puts("PASS shared: synchronized owned mapping and positioned read agree; stream cursor unchanged");
}

static void private_copy(int bad) {
    size_t n = page();
    int fd = tiny_file(n);
    marker(fd, 0, 'A');
    unsigned char *v = map_file(fd, n, PROT_READ | PROT_WRITE, MAP_PRIVATE, 0);
    CHECK(v[0] == 'A');
    v[0] = 'P'; v[n - 1] = 'Q';
    CHECK(v[0] == 'P' && v[n - 1] == 'Q');
    see(fd, 0, 'A'); see(fd, (off_t)n - 1, 0);
    CHECK(munmap(v, n) == 0 && close(fd) == 0);
    if (bad) {
        fputs("EXPECTED_BAD 141: MAP_PRIVATE edit was visible to its view, not the file\n", stderr);
        exit(141);
    }
    puts("PASS private: local readback differs from unchanged file bytes");
}

static void sample_residency(const char *stage, unsigned char *p, size_t n) {
    unsigned char v = 0;
    int rc = mincore(p, n, &v);
    if (rc == 0) printf("OBSERVE mincore %s low-bit=%u (own mapping only)\n", stage, (unsigned)(v & 1));
    else printf("OBSERVE mincore %s unavailable errno=%d\n", stage, errno);
}

static void anonymous(void) {
    size_t n = page();
    unsigned char *a = map_anon(n), *b = map_anon(n);
    sample_residency("before access", a, n);
    for (size_t i = 0; i < n; ++i) CHECK(a[i] == 0 && b[i] == 0);
    a[0] = 'X'; a[n - 1] = 'Y';
    CHECK(a[0] == 'X' && a[n - 1] == 'Y' && b[0] == 0 && b[n - 1] == 0);
    sample_residency("after access", a, n);
    CHECK(munmap(b, n) == 0 && munmap(a, n) == 0);
    puts("PASS anonymous: initial zeros and separate views; no physical-page assertion");
}

static void second_page(int bad) {
    size_t n = page();
    int fd = tiny_file(2 * n);
    marker(fd, 0, 'A'); marker(fd, (off_t)n, 'B');
    const unsigned char *p = map_file(fd, n, PROT_READ, MAP_SHARED, (off_t)n);
    CHECK(inside(n, 0, 1) && p[0] == 'B');
    CHECK(close(fd) == 0);
    CHECK(p[0] == 'B' && p[n - 1] == 0);
    CHECK(munmap((void *)p, n) == 0);
    if (bad) {
        fputs("EXPECTED_BAD 143: releasing the descriptor did not unmap the owned view\n", stderr);
        exit(143);
    }
    puts("PASS lifetime: second-page window stayed valid after closing its initial descriptor");
}

static void bad_offset(void) {
    size_t n = page();
    int fd = tiny_file(2 * n);
    void *v = mmap(NULL, n, PROT_READ, MAP_PRIVATE, fd, 1);
    int e = errno;
    if (v != MAP_FAILED) { CHECK(munmap(v, n) == 0); }
    CHECK(v == MAP_FAILED && e == EINVAL);
    CHECK(close(fd) == 0);
    fputs("EXPECTED_BAD 142: byte offset 1 did not satisfy the file mapping page alignment\n", stderr);
    exit(142);
}

static void bad_range(void) {
    size_t n = page(); unsigned char *p = map_anon(n);
    p[n - 1] = 'R';
    CHECK(inside(n, n - 1, 1) && p[n - 1] == 'R');
    CHECK(!inside(n, n - 1, 2) && !inside(n, SIZE_MAX - 1, 8));
    CHECK(munmap(p, n) == 0);
    fputs("EXPECTED_BAD 144: complete slice rejected before pointer arithmetic or access\n", stderr);
    exit(144);
}

int main(int argc, char **argv) {
    if (argc == 1) { shared(); private_copy(0); anonymous(); second_page(0); return 0; }
    if (argc == 2) {
        const char *s = argv[1];
        if (!strcmp(s, "bad-private-file")) private_copy(1);
        else if (!strcmp(s, "bad-offset")) bad_offset();
        else if (!strcmp(s, "bad-close-unmaps")) second_page(1);
        else if (!strcmp(s, "bad-range")) bad_range();
    }
    fputs("usage: mapping [bad-private-file|bad-offset|bad-close-unmaps|bad-range]\n", stderr);
    return 2;
}
