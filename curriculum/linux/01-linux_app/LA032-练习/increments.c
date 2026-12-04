#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum method { split_atomic, split_mutex, fetch_add, whole_mutex };

struct shared {
    enum method method;
    int first;
    atomic_int atomic_counter;
    int locked_counter;
    pthread_mutex_t lock;
    pthread_barrier_t snapshots;
    pthread_barrier_t turn;
};

struct trace {
    struct shared *shared;
    int index;
    int observed;
    int proposed;
};

struct result {
    int observed[2];
    int proposed[2];
    int final;
};

struct access_model {
    int thread;
    int location;
    bool writes;
    bool atomic;
};

static const int delta[2] = {3, 5};

static void check(int rc, const char *operation)
{
    if (rc != 0) {
        fprintf(stderr, "PTHREAD: %s: direct rc=%d\n", operation, rc);
        exit(70);
    }
}

static void need(bool ok, const char *reason)
{
    if (!ok) {
        fprintf(stderr, "HARNESS: %s\n", reason);
        exit(71);
    }
}

static void meet(pthread_barrier_t *barrier)
{
    int rc = pthread_barrier_wait(barrier);
    if (rc != 0 && rc != PTHREAD_BARRIER_SERIAL_THREAD)
        check(rc, "barrier wait");
}

static void lock(pthread_mutex_t *mutex)
{
    check(pthread_mutex_lock(mutex), "mutex lock");
}

static void unlock(pthread_mutex_t *mutex)
{
    check(pthread_mutex_unlock(mutex), "mutex unlock");
}

static int get_split(struct shared *s)
{
    if (s->method == split_atomic)
        return atomic_load_explicit(&s->atomic_counter, memory_order_seq_cst);
    lock(&s->lock);
    int value = s->locked_counter;
    unlock(&s->lock);
    return value;
}

static void put_split(struct shared *s, int value)
{
    if (s->method == split_atomic) {
        atomic_store_explicit(&s->atomic_counter, value, memory_order_seq_cst);
        return;
    }
    lock(&s->lock);
    s->locked_counter = value;
    unlock(&s->lock);
}

static void *run_worker(void *arg)
{
    struct trace *t = arg;
    struct shared *s = t->shared;
    int change = delta[t->index];
    if (s->method == split_atomic || s->method == split_mutex) {
        t->observed = get_split(s);
        t->proposed = t->observed + change;
        meet(&s->snapshots);
        if (t->index == s->first)
            put_split(s, t->proposed);
        meet(&s->turn);
        if (t->index != s->first)
            put_split(s, t->proposed);
    } else {
        meet(&s->snapshots);
        if (t->index != s->first)
            meet(&s->turn);
        if (s->method == fetch_add) {
            t->observed = atomic_fetch_add_explicit(&s->atomic_counter, change,
                                                    memory_order_seq_cst);
        } else {
            lock(&s->lock);
            t->observed = s->locked_counter;
            s->locked_counter = t->observed + change;
            unlock(&s->lock);
        }
        t->proposed = t->observed + change;
        if (t->index == s->first)
            meet(&s->turn);
    }
    return NULL;
}

static struct result run(enum method method, int first)
{
    need(first == 0 || first == 1, "only known fixture identities are accepted");
    struct shared s = { .method = method, .first = first,
                        .locked_counter = 10 };
    atomic_init(&s.atomic_counter, 10);
    check(pthread_mutex_init(&s.lock, NULL), "mutex init");
    check(pthread_barrier_init(&s.snapshots, NULL, 2), "snapshot barrier init");
    check(pthread_barrier_init(&s.turn, NULL, 2), "turn barrier init");
    struct trace trace[2] = {
        { .shared = &s, .index = 0, .observed = -1, .proposed = -1 },
        { .shared = &s, .index = 1, .observed = -1, .proposed = -1 }
    };
    pthread_t id[2];
    check(pthread_create(&id[0], NULL, run_worker, &trace[0]), "create A");
    check(pthread_create(&id[1], NULL, run_worker, &trace[1]), "create B");
    check(pthread_join(id[0], NULL), "join A");
    check(pthread_join(id[1], NULL), "join B");

    struct result r = { .observed = {trace[0].observed, trace[1].observed},
                        .proposed = {trace[0].proposed, trace[1].proposed} };
    if (method == split_atomic || method == fetch_add) {
        r.final = atomic_load_explicit(&s.atomic_counter, memory_order_seq_cst);
    } else {
        lock(&s.lock);
        r.final = s.locked_counter;
        unlock(&s.lock);
    }

    check(pthread_barrier_destroy(&s.turn), "turn barrier destroy");
    check(pthread_barrier_destroy(&s.snapshots), "snapshot barrier destroy");
    check(pthread_mutex_destroy(&s.lock), "mutex destroy");
    return r;
}

static void check_split(struct result r, int first)
{
    int last = 1 - first;
    need(r.observed[0] == 10 && r.observed[1] == 10 &&
         r.proposed[0] == 13 && r.proposed[1] == 15 &&
         r.final == r.proposed[last] && r.final != 18, "split trace mismatch");
}

static void check_whole(struct result r, int first)
{
    int last = 1 - first;
    need(r.observed[first] == 10 && r.proposed[first] == 10 + delta[first] &&
         r.observed[last] == r.proposed[first] && r.proposed[last] == 18 &&
         r.final == 18, "whole-update trace mismatch");
}

static bool classifies_data_race(const struct access_model *a,
                                 const struct access_model *b,
                                 bool ordered_by_happens_before)
{
    bool conflict = a->thread != b->thread &&
                    a->location == b->location && (a->writes || b->writes);
    return conflict && !(a->atomic && b->atomic) && !ordered_by_happens_before;
}

static int simulate_schedule(const int order[4])
{
    int value = 10;
    int loaded[2] = {-1, -1};
    for (int i = 0; i < 4; ++i) {
        int op = order[i], thread = op / 2;
        if (op % 2 == 0) {
            loaded[thread] = value;
        } else {
            need(loaded[thread] >= 0, "schedule violates local load-before-store");
            value = loaded[thread] + delta[thread];
        }
    }
    return value;
}

static int run_model(bool negative)
{
    const int orders[6][4] = {
        {0, 1, 2, 3}, {0, 2, 1, 3}, {0, 2, 3, 1},
        {2, 3, 0, 1}, {2, 0, 3, 1}, {2, 0, 1, 3}
    };
    const int expected[6] = {18, 15, 13, 18, 13, 15};
    for (int i = 0; i < 6; ++i)
        need(simulate_schedule(orders[i]) == expected[i], "synthetic order mismatch");

    const struct access_model x = { .thread = 0, .location = 1, .writes = true };
    const struct access_model y = { .thread = 1, .location = 1 };
    const struct access_model z = { .thread = 1, .location = 2 };
    const struct access_model other_reader = { .thread = 0, .location = 1 };
    const struct access_model atomic_x = {0, 1, true, true};
    const struct access_model atomic_y = {1, 1, false, true};
    need(classifies_data_race(&x, &y, false) &&
         !classifies_data_race(&x, &y, true) &&
         !classifies_data_race(&x, &z, false) &&
         !classifies_data_race(&other_reader, &y, false) &&
         !classifies_data_race(&atomic_x, &atomic_y, false),
         "synthetic race classifier mismatch");

    if (negative) {
        puts("REJECT model-is-ub-proof: unordered plain conflict is classified only on paper");
        return 243;
    }
    puts("PASS interleaving-model: six legal step orders yield 13, 15 or 18; plain conflict checked synthetically");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "interleaving-model") == 0 || strcmp(mode, "--bad-ub-proof") == 0)
        return run_model(strcmp(mode, "interleaving-model") != 0);

    if (strcmp(mode, "split-atomic") == 0 || strcmp(mode, "--bad-seq-cst") == 0) {
        check_split(run(split_atomic, 0), 0);
        if (strcmp(mode, "--bad-seq-cst") == 0) {
            puts("REJECT seq-cst-is-transaction: both reads saw 10 and later store left 15");
            return 241;
        }
        puts("PASS split-atomic: A read=10 proposed=13; B read=10 proposed=15; final=15");
    } else if (strcmp(mode, "split-locked") == 0 || strcmp(mode, "--bad-lock-per-call") == 0) {
        check_split(run(split_mutex, 0), 0);
        if (strcmp(mode, "--bad-lock-per-call") == 0) {
            puts("REJECT locks-on-accessors-are-enough: split critical sections lost one update");
            return 242;
        }
        puts("PASS split-locked: every plain access was locked; split transaction still left 15");
    } else if (strcmp(mode, "fetch-add") == 0) {
        check_whole(run(fetch_add, 0), 0);
        check_whole(run(fetch_add, 1), 1);
        puts("PASS fetch-add: single atomic read-modify-write preserved both deltas, final=18 in both orders");
    } else if (strcmp(mode, "full-lock") == 0) {
        check_whole(run(whole_mutex, 0), 0);
        check_whole(run(whole_mutex, 1), 1);
        puts("PASS full-lock: one critical section preserved both deltas, final=18 in both orders");
    } else if (strcmp(mode, "--bad-one-trace") == 0) {
        struct result ab = run(split_atomic, 0);
        struct result ba = run(split_atomic, 1);
        check_split(ab, 0);
        check_split(ba, 1);
        need(ab.final == 15 && ba.final == 13, "ordered counterexamples mismatch");
        puts("REJECT one-trace-is-general: changing the final split writer changed 15 to 13, neither is 18");
        return 244;
    } else {
        return 64;
    }
    return 0;
}
