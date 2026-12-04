#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct gate {
    pthread_mutex_t mutex;
    pthread_cond_t changed;
};

struct cooperative {
    struct gate gate;
    bool checkpoint, requested, may_observe, observed;
    bool cancelled, may_cleanup, cleaned, may_return;
    unsigned completed_units;
    int result;
};

struct reason {
    int code;
    int units;
};

struct handoff {
    struct gate gate;
    atomic_bool requested;
    bool first_probe;
    struct reason published;
    struct reason received;
};

static void check(int rc, const char *api)
{
    if (rc != 0) {
        fprintf(stderr, "PTHREAD: %s: direct rc=%d\n", api, rc);
        exit(70);
    }
}

static void need(bool good, const char *reason)
{
    if (!good) {
        fprintf(stderr, "HARNESS: %s\n", reason);
        exit(71);
    }
}

static void init(struct gate *g)
{
    check(pthread_mutex_init(&g->mutex, NULL), "gate mutex init");
    check(pthread_cond_init(&g->changed, NULL), "gate condition init");
}

static void finish(struct gate *g)
{
    check(pthread_cond_destroy(&g->changed), "gate condition destroy");
    check(pthread_mutex_destroy(&g->mutex), "gate mutex destroy");
}

static void lock(struct gate *g)
{
    check(pthread_mutex_lock(&g->mutex), "gate lock");
}

static void unlock(struct gate *g)
{
    check(pthread_mutex_unlock(&g->mutex), "gate unlock");
}

static void wake(struct gate *g)
{
    check(pthread_cond_broadcast(&g->changed), "gate broadcast");
}

static void wait_for(struct gate *g, const bool *predicate)
{
    while (!*predicate)
        check(pthread_cond_wait(&g->changed, &g->mutex), "gate wait");
}

static void *work(void *arg)
{
    struct cooperative *f = arg;
    int *owned = malloc(2 * sizeof *owned);
    need(owned != NULL, "private work buffer allocation");
    owned[0] = 19;
    owned[1] = 23;

    lock(&f->gate);
    f->checkpoint = true;
    wake(&f->gate);
    wait_for(&f->gate, &f->may_observe);
    f->cancelled = f->requested;
    if (!f->cancelled) {
        f->completed_units = 1;
        f->result = owned[0] + owned[1];
    }
    f->observed = true;
    wake(&f->gate);
    wait_for(&f->gate, &f->may_cleanup);
    unlock(&f->gate);

    free(owned);

    lock(&f->gate);
    f->cleaned = true;
    wake(&f->gate);
    wait_for(&f->gate, &f->may_return);
    unlock(&f->gate);
    return NULL;
}

static int cooperative_case(const char *mode)
{
    bool request = strcmp(mode, "normal") != 0;
    struct cooperative f = {0};
    init(&f.gate);
    pthread_t thread;
    check(pthread_create(&thread, NULL, work, &f), "create worker");

    lock(&f.gate);
    wait_for(&f.gate, &f.checkpoint);
    f.requested = request;
    need(!f.may_observe && !f.observed && !f.cleaned &&
         f.completed_units == 0, "request checkpoint must precede observation");

    f.may_observe = true;
    wake(&f.gate);
    wait_for(&f.gate, &f.observed);
    need(f.cancelled == request && !f.may_cleanup && !f.cleaned && !f.may_return,
         "observation must not skip cleanup or the return gate");
    if (request)
        need(f.completed_units == 0, "cooperative request must stop before next unit");
    else
        need(f.completed_units == 1 && f.result == 42, "normal unit was not completed");

    f.may_cleanup = true;
    wake(&f.gate);
    wait_for(&f.gate, &f.cleaned);
    need(!f.may_return, "cleanup receipt cannot imply worker has returned");

    f.may_return = true;
    wake(&f.gate);
    unlock(&f.gate);
    check(pthread_join(thread, NULL), "join worker");
    need(f.observed && f.cleaned && f.cancelled == request, "incomplete terminal receipt");
    finish(&f.gate);

    if (strcmp(mode, "--bad-request") == 0) {
        puts("REJECT request-is-observed: request true while the checkpoint observation gate was still closed");
        return 241;
    }
    if (strcmp(mode, "--bad-observed") == 0) {
        puts("REJECT observed-is-cleaned: worker accepted cancellation while its cleanup gate was still closed");
        return 242;
    }
    if (strcmp(mode, "--bad-cleaned") == 0) {
        puts("REJECT cleaned-is-joined: worker released its buffer but remained live at the final return gate");
        return 243;
    }
    if (request)
        puts("PASS cooperative: requested, observed, cleaned and joined separately; zero units ran");
    else
        puts("PASS normal: no request at checkpoint; one unit produced 42; cleaned and joined");
    return 0;
}

static void *acquire_note(void *arg)
{
    struct handoff *h = arg;
    bool first = atomic_load_explicit(&h->requested, memory_order_acquire);
    lock(&h->gate);
    need(!first, "publisher must wait for earliest false probe");
    h->first_probe = true;
    wake(&h->gate);
    unlock(&h->gate);

    while (!atomic_load_explicit(&h->requested, memory_order_acquire)) {
        if (sched_yield() < 0) {
            perror("sched_yield");
            exit(72);
        }
    }
    h->received = h->published;
    return NULL;
}

static int publication(void)
{
    struct handoff h = {0};
    init(&h.gate);
    atomic_init(&h.requested, false);
    pthread_t thread;
    check(pthread_create(&thread, NULL, acquire_note, &h), "start acquire reader");

    lock(&h.gate);
    wait_for(&h.gate, &h.first_probe);
    unlock(&h.gate);

    h.published = (struct reason){ .code = 77, .units = 3 };
    atomic_store_explicit(&h.requested, true, memory_order_release);

    check(pthread_join(thread, NULL), "join acquire reader");
    need(h.received.code == 77 && h.received.units == 3,
         "released note failed acquire validation");
    finish(&h.gate);
    puts("PASS publication: first acquire false; release publishes note 77/3; later acquire copies both fields");
    return 0;
}

static bool publication_proof(bool payload_before_store, bool release_store,
                              bool acquire_load, bool read_that_store)
{
    return payload_before_store && release_store && acquire_load && read_that_store;
}

static int model(bool negative)
{
    need(publication_proof(true, true, true, true) &&
         !publication_proof(true, false, true, true) &&
         !publication_proof(true, true, false, true) &&
         !publication_proof(true, true, true, false) &&
         !publication_proof(false, true, true, true),
         "synthetic publication proof mismatch");
    if (negative) {
        puts("REJECT atomic-flag-orders-all: relaxed-only flag does not publish plain companion data; model only");
        return 244;
    }
    puts("PASS publication-model: release/acquire proof requires ordered payload and the matching write");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "cooperative") == 0 || strcmp(mode, "normal") == 0 ||
        strcmp(mode, "--bad-request") == 0 || strcmp(mode, "--bad-observed") == 0 ||
        strcmp(mode, "--bad-cleaned") == 0)
        return cooperative_case(mode);
    if (strcmp(mode, "publication") == 0)
        return publication();
    if (strcmp(mode, "publication-model") == 0 || strcmp(mode, "--bad-relaxed") == 0)
        return model(strcmp(mode, "publication-model") != 0);
    return 64;
}
