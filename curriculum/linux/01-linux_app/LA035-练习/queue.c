#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { capacity = 2, batch = 7 };

struct queue {
    pthread_mutex_t lock;
    pthread_cond_t items, space, evidence;
    int value[capacity];
    size_t head, tail, used, pushed, popped;
    unsigned full_visits, empty_visits;
    bool closed;
};

struct one {
    struct queue *q;
    int value;
    bool accepted;
};

struct series {
    struct queue *q;
    int data[batch];
    size_t count;
};

static void check(int rc, const char *operation)
{
    if (rc != 0) {
        fprintf(stderr, "PTHREAD: %s: direct rc=%d\n", operation, rc);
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

static void lock_queue(struct queue *q)
{
    check(pthread_mutex_lock(&q->lock), "queue lock");
}

static void unlock_queue(struct queue *q)
{
    check(pthread_mutex_unlock(&q->lock), "queue unlock");
}

static void invariants(const struct queue *q)
{
    need(q->head < capacity && q->tail < capacity && q->used <= capacity &&
         q->tail == (q->head + q->used) % capacity &&
         q->pushed >= q->popped && q->used == q->pushed - q->popped,
         "queue accounting drift");
}

static void init(struct queue *q)
{
    check(pthread_mutex_init(&q->lock, NULL), "mutex init");
    check(pthread_cond_init(&q->items, NULL), "items init");
    check(pthread_cond_init(&q->space, NULL), "space init");
    check(pthread_cond_init(&q->evidence, NULL), "evidence init");
}

static void finish(struct queue *q, size_t expected)
{
    lock_queue(q);
    invariants(q);
    need(q->closed && q->used == 0 && q->pushed == expected &&
         q->popped == expected, "queue must be closed and drained before fixture teardown");
    unlock_queue(q);
    check(pthread_cond_destroy(&q->evidence), "evidence destroy");
    check(pthread_cond_destroy(&q->space), "space destroy");
    check(pthread_cond_destroy(&q->items), "items destroy");
    check(pthread_mutex_destroy(&q->lock), "mutex destroy");
}

static bool push(struct queue *q, int value)
{
    lock_queue(q);
    invariants(q);
    while (q->used == capacity && !q->closed) {
        ++q->full_visits;
        check(pthread_cond_signal(&q->evidence), "full evidence");
        check(pthread_cond_wait(&q->space, &q->lock), "wait space");
    }
    if (q->closed) {
        unlock_queue(q);
        return false;
    }
    q->value[q->tail] = value;
    q->tail = (q->tail + 1) % capacity;
    ++q->used;
    ++q->pushed;
    invariants(q);
    check(pthread_cond_signal(&q->items), "item available");
    unlock_queue(q);
    return true;
}

static bool pop(struct queue *q, int *value)
{
    lock_queue(q);
    invariants(q);
    while (q->used == 0 && !q->closed) {
        ++q->empty_visits;
        check(pthread_cond_signal(&q->evidence), "empty evidence");
        check(pthread_cond_wait(&q->items, &q->lock), "wait item");
    }
    if (q->used == 0) {
        need(q->closed, "empty open queue is not terminal");
        unlock_queue(q);
        return false;
    }
    *value = q->value[q->head];
    q->head = (q->head + 1) % capacity;
    --q->used;
    ++q->popped;
    invariants(q);
    check(pthread_cond_signal(&q->space), "slot freed");
    unlock_queue(q);
    return true;
}

static bool close_queue(struct queue *q)
{
    lock_queue(q);
    bool changed = !q->closed;
    if (changed) {
        q->closed = true;
        check(pthread_cond_broadcast(&q->items), "close wakes consumers");
        check(pthread_cond_broadcast(&q->space), "close wakes producers");
    }
    invariants(q);
    unlock_queue(q);
    return changed;
}

static void expect_pop(struct queue *q, int expected)
{
    int value = 0;
    need(pop(q, &value) && value == expected, "FIFO item mismatch");
}

static void expect_end(struct queue *q)
{
    int value = -9;
    need(!pop(q, &value) && value == -9, "terminal read must not produce an item");
}

static void *send_one(void *arg)
{
    struct one *job = arg;
    job->accepted = push(job->q, job->value);
    return NULL;
}

static void *take_one(void *arg)
{
    struct one *job = arg;
    job->accepted = pop(job->q, &job->value);
    return NULL;
}

static void wait_blocked(struct queue *q, bool for_space)
{
    lock_queue(q);
    const unsigned *visits = for_space ? &q->full_visits : &q->empty_visits;
    while (*visits == 0)
        check(pthread_cond_wait(&q->evidence, &q->lock), "fixture evidence wait");
    need(!q->closed && q->used == (for_space ? capacity : 0U),
         "blocked checkpoint predicate mismatch");
    unlock_queue(q);
}

static int round_trip(bool negative)
{
    struct queue q = {0};
    init(&q);
    lock_queue(&q);
    bool equal_empty = q.head == q.tail && q.used == 0;
    unlock_queue(&q);
    need(push(&q, 1) && push(&q, 2), "prefill");
    lock_queue(&q);
    bool equal_full = q.head == q.tail && q.used == capacity;
    unlock_queue(&q);
    need(equal_full && equal_empty, "equal cursors cannot disambiguate ring states");
    expect_pop(&q, 1);
    need(push(&q, 3), "wraparound push");
    expect_pop(&q, 2);
    expect_pop(&q, 3);
    need(close_queue(&q) && !close_queue(&q), "close is a single transition");
    expect_end(&q);
    finish(&q, 3);

    if (negative) {
        puts("REJECT equal-cursors-mean-empty: head equals tail for both zero and two items");
        return 242;
    }
    puts("PASS round-trip: FIFO 1/2/3 through wraparound, equal cursors checked at empty and full");
    return 0;
}

static int full_case(bool close_first, bool negative)
{
    struct queue q = {0};
    init(&q);
    need(push(&q, 10) && push(&q, 20), "prefill should succeed");
    struct one job = { .q = &q, .value = 30 };
    pthread_t producer;
    check(pthread_create(&producer, NULL, send_one, &job), "create producer");
    wait_blocked(&q, true);
    if (close_first) {
        need(close_queue(&q), "owner closes full queue");
        check(pthread_join(producer, NULL), "join rejected producer");
        need(!job.accepted && !push(&q, 40), "closure must reject unreleased and future sends");
        expect_pop(&q, 10);
        expect_pop(&q, 20);
        expect_end(&q);
        finish(&q, 2);
        if (negative) {
            puts("REJECT close-discards-buffer: 30 was rejected; previously accepted 10 and 20 survived");
            return 243;
        }
        puts("PASS close-full: blocked producer refused, accepted 10/20 drained before terminal");
    } else {
        expect_pop(&q, 10);
        check(pthread_join(producer, NULL), "join accepted producer");
        need(job.accepted && close_queue(&q), "producer should proceed after a slot freed");
        expect_pop(&q, 20);
        expect_pop(&q, 30);
        expect_end(&q);
        finish(&q, 3);
        if (negative) {
            puts("REJECT full-means-overwrite: producer waited for a slot; FIFO 10/20/30 remained intact");
            return 241;
        }
        puts("PASS backpressure: full blocked item 30; after pop, FIFO 10/20/30 and terminal");
    }
    return 0;
}

static int empty_case(bool close_first, bool negative)
{
    struct queue q = {0};
    init(&q);
    struct one job = { .q = &q, .value = -9 };
    pthread_t consumer;
    check(pthread_create(&consumer, NULL, take_one, &job), "create consumer");
    wait_blocked(&q, false);
    if (close_first) {
        need(close_queue(&q), "owner closes empty queue");
        check(pthread_join(consumer, NULL), "join retired consumer");
        need(!job.accepted && job.value == -9, "terminal pop modified output");
        finish(&q, 0);
        puts("PASS close-empty: waiting consumer retired without an item");
    } else {
        need(push(&q, 41), "publish one item");
        check(pthread_join(consumer, NULL), "join consumer");
        need(job.accepted && job.value == 41 && close_queue(&q),
             "open-empty consumer should progress when item arrives");
        expect_end(&q);
        finish(&q, 1);
        if (negative) {
            puts("REJECT empty-means-terminal: open-empty consumer waited and later consumed 41");
            return 244;
        }
        puts("PASS wait-item: open-empty consumer waited and then accepted item 41");
    }
    return 0;
}

static void *produce_batch(void *arg)
{
    struct queue *q = arg;
    for (int i = 0; i < batch; ++i)
        need(push(q, 100 + i), "single producer unexpectedly rejected");
    need(close_queue(q), "producer must close its batch");
    return NULL;
}

static void *consume_batch(void *arg)
{
    struct series *series = arg;
    int value;
    while (pop(series->q, &value)) {
        need(series->count < batch, "extra item consumed");
        series->data[series->count++] = value;
    }
    return NULL;
}

static int pipeline(void)
{
    struct queue q = {0};
    init(&q);
    struct series received = { .q = &q };
    pthread_t producer, consumer;
    check(pthread_create(&consumer, NULL, consume_batch, &received), "create consumer");
    check(pthread_create(&producer, NULL, produce_batch, &q), "create producer");
    check(pthread_join(producer, NULL), "join producer");
    check(pthread_join(consumer, NULL), "join consumer");
    need(received.count == batch, "batch length mismatch");
    for (int i = 0; i < batch; ++i)
        need(received.data[i] == 100 + i, "batch ordering mismatch");
    finish(&q, batch);
    puts("PASS pipeline: all seven items dequeued exactly once in FIFO order through closure");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "round-trip") == 0 || strcmp(mode, "--bad-cursors") == 0)
        return round_trip(strcmp(mode, "round-trip") != 0);
    if (strcmp(mode, "backpressure") == 0 || strcmp(mode, "--bad-overwrite") == 0)
        return full_case(false, strcmp(mode, "backpressure") != 0);
    if (strcmp(mode, "close-full") == 0 || strcmp(mode, "--bad-discard") == 0)
        return full_case(true, strcmp(mode, "close-full") != 0);
    if (strcmp(mode, "wait-item") == 0 || strcmp(mode, "--bad-empty") == 0)
        return empty_case(false, strcmp(mode, "wait-item") != 0);
    if (strcmp(mode, "close-empty") == 0)
        return empty_case(true, false);
    if (strcmp(mode, "pipeline") == 0)
        return pipeline();
    return 64;
}
