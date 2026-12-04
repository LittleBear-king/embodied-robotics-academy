#define _GNU_SOURCE
#include <errno.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

enum phase { EMPTY, BUILDING, READY, FAILED };
enum result { ACCEPT, NOT_STARTED, IN_PROGRESS, ABANDONED, STALE, VERSION, COUNT, DIGEST, BAD_STATE };
enum { CAP = 3, FIRST_EPOCH = 7, NEXT_EPOCH = 8, CURRENT_VERSION = 1 };

struct shared {
    pthread_mutex_t lock;
    enum phase phase;
    unsigned epoch, version, count, digest;
    unsigned values[CAP];
};

static void fail(const char *why)
{
    fprintf(stderr, "ERROR %s\n", why);
    exit(EXIT_FAILURE);
}

static void sys_call(bool ok, const char *what)
{
    if (!ok) {
        perror(what);
        exit(EXIT_FAILURE);
    }
}

static void thread_call(int rc, const char *what)
{
    if (rc != 0) {
        fprintf(stderr, "ERROR %s: %s\n", what, strerror(rc));
        exit(EXIT_FAILURE);
    }
}

static void *mapping(size_t length, int kind)
{
    void *p = mmap(NULL, length, PROT_READ | PROT_WRITE, kind | MAP_ANONYMOUS, -1, 0);
    sys_call(p != MAP_FAILED, "mmap");
    return p;
}

static struct shared *new_shared(void)
{
    struct shared *s = mapping(sizeof *s, MAP_SHARED);
    pthread_mutexattr_t attr;
    s->phase = EMPTY;
    s->epoch = 0;
    s->version = 0;
    s->count = 0;
    s->digest = 0;
    for (unsigned k = 0; k < CAP; ++k)
        s->values[k] = 0;
    thread_call(pthread_mutexattr_init(&attr), "pthread_mutexattr_init");
    thread_call(pthread_mutexattr_setpshared(&attr, PTHREAD_PROCESS_SHARED), "setpshared");
    thread_call(pthread_mutex_init(&s->lock, &attr), "pthread_mutex_init");
    thread_call(pthread_mutexattr_destroy(&attr), "pthread_mutexattr_destroy");
    return s;
}

static void lock(struct shared *s)
{
    thread_call(pthread_mutex_lock(&s->lock), "lock");
}

static void unlock(struct shared *s)
{
    thread_call(pthread_mutex_unlock(&s->lock), "unlock");
}

static void dispose(struct shared *s)
{
    thread_call(pthread_mutex_destroy(&s->lock), "pthread_mutex_destroy");
    sys_call(munmap(s, sizeof *s) == 0, "munmap parent");
}

static void begin(struct shared *s, unsigned epoch)
{
    lock(s);
    if (s->phase != EMPTY) {
        unlock(s);
        fail("begin requires empty");
    }
    s->epoch = epoch;
    s->values[0] = 10;
    s->phase = BUILDING;
    unlock(s);
}

static void publish(struct shared *s)
{
    lock(s);
    if (s->phase != BUILDING) {
        unlock(s);
        fail("publish requires building");
    }
    s->version = CURRENT_VERSION;
    s->count = CAP;
    s->values[0] = 10;
    s->values[1] = 20;
    s->values[2] = 30;
    s->digest = 60;
    s->phase = READY;
    unlock(s);
}

static enum result review(const struct shared *s, unsigned epoch, unsigned *total)
{
    if (s->phase == EMPTY)
        return NOT_STARTED;
    if (s->phase == BUILDING)
        return IN_PROGRESS;
    if (s->phase == FAILED)
        return ABANDONED;
    if (s->phase != READY)
        return BAD_STATE;
    if (s->epoch != epoch)
        return STALE;
    if (s->version != CURRENT_VERSION)
        return VERSION;
    if (s->count != CAP)
        return COUNT;
    unsigned sum = 0;
    for (unsigned k = 0; k < s->count; ++k)
        sum += s->values[k];
    if (sum != s->digest)
        return DIGEST;
    *total = sum;
    return ACCEPT;
}

static enum result snapshot(struct shared *s, unsigned epoch, unsigned *total)
{
    lock(s);
    enum result result = review(s, epoch, total);
    unlock(s);
    if (result == BAD_STATE)
        fail("unexpected phase");
    return result;
}

static pid_t spawn(void)
{
    pid_t p = fork();
    sys_call(p >= 0, "fork");
    return p;
}

static void reap(pid_t p)
{
    int status;
    pid_t observed;
    do {
        observed = waitpid(p, &status, 0);
    } while (observed < 0 && errno == EINTR);
    sys_call(observed == p, "waitpid");
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0)
        fail("child did not exit with zero");
}

static void close_end(int fd)
{
    sys_call(close(fd) == 0, "close owned end");
}

static void send_byte(int fd, unsigned char b)
{
    ssize_t n;
    do {
        n = write(fd, &b, 1);
    } while (n < 0 && errno == EINTR);
    if (n != 1)
        fail("control write");
}

static unsigned char receive_byte(int fd)
{
    unsigned char b;
    ssize_t n;
    do {
        n = read(fd, &b, 1);
    } while (n < 0 && errno == EINTR);
    if (n != 1)
        fail("control read");
    return b;
}

static void probe(int command, int report, enum result expected)
{
    send_byte(command, (unsigned char)'?');
    if (receive_byte(report) != (unsigned char)expected)
        fail("unexpected snapshot receipt");
}

static int gated(void)
{
    struct shared *s = new_shared();
    int command[2], report[2];
    sys_call(pipe(command) == 0, "pipe command");
    sys_call(pipe(report) == 0, "pipe report");
    pid_t p = spawn();
    if (p == 0) {
        close_end(command[1]);
        close_end(report[0]);
        for (unsigned k = 0; k < 3; ++k) {
            if (receive_byte(command[0]) != (unsigned char)'?')
                fail("unknown control byte");
            unsigned total = 999;
            enum result result = snapshot(s, FIRST_EPOCH, &total);
            if (total != (result == ACCEPT ? 60u : 999u))
                fail("private result changed at wrong time");
            send_byte(report[1], (unsigned char)result);
        }
        close_end(command[0]);
        close_end(report[1]);
        sys_call(munmap(s, sizeof *s) == 0, "munmap reader");
        _exit(0);
    }
    close_end(command[0]);
    close_end(report[1]);
    probe(command[1], report[0], NOT_STARTED);
    begin(s, FIRST_EPOCH);
    probe(command[1], report[0], IN_PROGRESS);
    publish(s);
    probe(command[1], report[0], ACCEPT);
    close_end(command[1]);
    close_end(report[0]);
    reap(p);
    dispose(s);
    puts("PASS gated: empty -> building -> ready; total=60");
    return 0;
}

static int map_kinds(void)
{
    volatile unsigned char *s = mapping(1, MAP_SHARED);
    volatile unsigned char *v = mapping(1, MAP_PRIVATE);
    *s = 3;
    *v = 3;
    pid_t p = spawn();
    if (p == 0) {
        *s = 9;
        *v = 9;
        _exit(0);
    }
    reap(p);
    if (*s != 9 || *v != 3)
        fail("shared/private contrast");
    sys_call(munmap((void *)s, 1) == 0, "munmap shared byte");
    sys_call(munmap((void *)v, 1) == 0, "munmap private byte");
    puts("PASS map kinds: shared=9 private=3");
    return 0;
}

static void mark_failed(struct shared *s)
{
    lock(s);
    if (s->phase != BUILDING) {
        unlock(s);
        fail("failure transition requires building");
    }
    s->phase = FAILED;
    unlock(s);
}

static int abandonment(void)
{
    struct shared *s = new_shared();
    pid_t p = spawn();
    if (p == 0) {
        begin(s, FIRST_EPOCH);
        sys_call(munmap(s, sizeof *s) == 0, "munmap builder");
        _exit(0);
    }
    reap(p);
    unsigned total = 999;
    if (snapshot(s, FIRST_EPOCH, &total) != IN_PROGRESS || total != 999)
        fail("child exit is not a publication");
    mark_failed(s);
    if (snapshot(s, FIRST_EPOCH, &total) != ABANDONED || total != 999)
        fail("failed generation supplied a result");
    dispose(s);
    s = new_shared();
    begin(s, NEXT_EPOCH);
    publish(s);
    if (snapshot(s, FIRST_EPOCH, &total) != STALE || total != 999 ||
        snapshot(s, NEXT_EPOCH, &total) != ACCEPT || total != 60)
        fail("fresh generation");
    dispose(s);
    puts("PASS abandonment: exit=0 building -> failed; fresh epoch=8 ready");
    return 0;
}

static int rejected(enum result want, const char *reason)
{
    struct shared *s = new_shared();
    unsigned epoch = FIRST_EPOCH, total = 999;
    if (want != NOT_STARTED)
        begin(s, FIRST_EPOCH);
    if (want == ABANDONED)
        mark_failed(s);  /* The calling process is the only possible builder. */
    if (want == STALE || want == VERSION || want == COUNT || want == DIGEST) {
        publish(s);
        lock(s);  /* Only this process exists in these invalid fixture modes. */
        if (want == STALE)
            epoch = NEXT_EPOCH;
        if (want == VERSION)
            s->version = 2;
        if (want == COUNT)
            s->count = CAP + 1;
        if (want == DIGEST)
            s->digest = 61;
        unlock(s);
    }
    enum result got = snapshot(s, epoch, &total);
    dispose(s);
    if (got != want || total != 999)
        fail("expected refusal did not occur");
    printf("REJECT %s\n", reason);
    return 240 + (int)want;
}

int main(int argc, char **argv)
{
    static const struct {
        const char *key, *label;
        enum result want;
    } samples[] = {
        { "--empty", "EMPTY", NOT_STARTED }, { "--building", "BUILDING", IN_PROGRESS },
        { "--failed", "FAILED", ABANDONED }, { "--epoch", "EPOCH", STALE },
        { "--version", "VERSION", VERSION }, { "--count", "COUNT", COUNT },
        { "--digest", "DIGEST", DIGEST }
    };
    if (argc != 2)
        fail("supply one fixed mode");
    if (strcmp(argv[1], "--gated") == 0)
        return gated();
    if (strcmp(argv[1], "--map-kinds") == 0)
        return map_kinds();
    if (strcmp(argv[1], "--abandon") == 0)
        return abandonment();
    for (size_t k = 0; k < sizeof samples / sizeof samples[0]; ++k)
        if (strcmp(argv[1], samples[k].key) == 0)
            return rejected(samples[k].want, samples[k].label);
    fail("unknown fixed mode");
    return EXIT_FAILURE;
}
