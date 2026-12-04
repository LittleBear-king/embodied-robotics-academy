#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct mailbox {
    pthread_mutex_t mutex;
    pthread_cond_t changed;
    pthread_cond_t evidence;
    bool ready;
    bool closed;
    int item;
    unsigned arrived;
    unsigned consumed;
    unsigned stopped;
    unsigned notice_epoch;
    unsigned empty_checks;
};

struct consumer {
    struct mailbox *box;
    bool took;
    bool stopped;
    int value;
    unsigned wait_calls;
};

static void check(int rc, const char *api)
{
    if (rc != 0) {
        fprintf(stderr, "PTHREAD: %s: direct rc=%d\n", api, rc);
        exit(70);
    }
}

static void need(bool good, const char *why)
{
    if (!good) {
        fprintf(stderr, "HARNESS: %s\n", why);
        exit(71);
    }
}

static void lock(struct mailbox *box)
{
    check(pthread_mutex_lock(&box->mutex), "mutex lock");
}

static void unlock(struct mailbox *box)
{
    check(pthread_mutex_unlock(&box->mutex), "mutex unlock");
}

static void observe_next(struct mailbox *box)
{
    check(pthread_cond_wait(&box->evidence, &box->mutex), "evidence wait");
}

static void report(struct mailbox *box)
{
    check(pthread_cond_broadcast(&box->evidence), "evidence broadcast");
}

static void notify(struct mailbox *box)
{
    ++box->notice_epoch;
    check(pthread_cond_broadcast(&box->changed), "work broadcast");
}

static void publish(struct mailbox *box, int item)
{
    need(!box->ready && !box->closed, "only explicit empty, open slot can accept work");
    box->item = item;
    box->ready = true;
    notify(box);
}

static void *consume(void *data)
{
    struct consumer *c = data;
    struct mailbox *box = c->box;
    lock(box);
    unsigned last_seen_epoch = box->notice_epoch;
    ++box->arrived;
    report(box);
    while (!box->ready && !box->closed) {
        ++c->wait_calls;
        check(pthread_cond_wait(&box->changed, &box->mutex), "work wait");
        if (!box->ready && !box->closed && last_seen_epoch != box->notice_epoch) {
            last_seen_epoch = box->notice_epoch;
            ++box->empty_checks;
            report(box);
        }
    }
    if (box->ready) {
        c->took = true;
        c->value = box->item;
        box->ready = false;
        ++box->consumed;
    } else {
        need(box->closed, "leave the queue only for work or closure");
        c->stopped = true;
        ++box->stopped;
    }
    report(box);
    unlock(box);
    return NULL;
}

static void init(struct mailbox *box)
{
    check(pthread_mutex_init(&box->mutex, NULL), "mutex init");
    check(pthread_cond_init(&box->changed, NULL), "work cond init");
    check(pthread_cond_init(&box->evidence, NULL), "evidence cond init");
}

static void finish(struct mailbox *box)
{
    check(pthread_cond_destroy(&box->evidence), "evidence cond destroy");
    check(pthread_cond_destroy(&box->changed), "work cond destroy");
    check(pthread_mutex_destroy(&box->mutex), "mutex destroy");
}

static int early(bool negative)
{
    struct mailbox box = {0};
    init(&box);
    lock(&box);
    need(box.arrived == 0, "early publication must precede thread creation");
    publish(&box, 17);
    unlock(&box);

    struct consumer c = { .box = &box };
    pthread_t id;
    check(pthread_create(&id, NULL, consume, &c), "create");
    check(pthread_join(id, NULL), "join");
    need(c.took && !c.stopped && c.value == 17 && c.wait_calls == 0 &&
         box.consumed == 1 && !box.ready, "early work was not read as predicate");
    finish(&box);

    if (negative) {
        puts("REJECT wake-return-required: preexisting item was consumed without any wait return");
        return 241;
    }
    puts("PASS early-state: item 17 persisted before any waiter; consumer made zero waits");
    return 0;
}

static int false_notice(bool negative)
{
    struct mailbox box = {0};
    init(&box);
    struct consumer c = { .box = &box };
    pthread_t id;
    check(pthread_create(&id, NULL, consume, &c), "create");

    lock(&box);
    while (box.arrived != 1)
        observe_next(&box);
    need(!box.ready && box.consumed == 0, "gate requires an empty mailbox");
    notify(&box);
    while (box.empty_checks == 0)
        observe_next(&box);
    need(box.empty_checks == 1 && !box.ready && !box.closed &&
         box.consumed == 0, "notification must not supply work");
    publish(&box, 31);
    unlock(&box);

    check(pthread_join(id, NULL), "join");
    need(c.took && !c.stopped && c.value == 31 && c.wait_calls >= 2 &&
         box.consumed == 1, "consumer failed to rewait then consume");
    finish(&box);

    if (negative) {
        puts("REJECT return-is-work: intentional notice left the predicate false and consumed=0");
        return 242;
    }
    puts("PASS false-notice: empty notification was rechecked; later item 31 consumed once");
    return 0;
}

static int pair_case(bool close_empty, bool negative)
{
    struct mailbox box = {0};
    init(&box);
    struct consumer c[2] = {{ .box = &box }, { .box = &box }};
    pthread_t id[2];
    check(pthread_create(&id[0], NULL, consume, &c[0]), "create A");
    check(pthread_create(&id[1], NULL, consume, &c[1]), "create B");

    lock(&box);
    while (box.arrived != 2)
        observe_next(&box);
    if (close_empty) {
        box.closed = true;
        notify(&box);
    } else {
        publish(&box, 52);
        while (box.consumed < 1 || box.empty_checks < 1)
            observe_next(&box);
        need(box.consumed == 1 && box.empty_checks == 1 &&
             !box.ready && !box.closed && box.stopped == 0,
             "losing consumer must still be waiting");
        publish(&box, 93);
    }
    unlock(&box);

    check(pthread_join(id[0], NULL), "join A");
    check(pthread_join(id[1], NULL), "join B");
    if (close_empty) {
        need(box.stopped == 2 && box.consumed == 0 &&
             c[0].stopped && c[1].stopped && !c[0].took && !c[1].took,
             "closed empty mailbox did not retire both consumers");
    } else {
        need(box.consumed == 2 && box.empty_checks == 1 && box.stopped == 0 &&
             c[0].took && c[1].took && !box.ready &&
             ((c[0].value == 52 && c[1].value == 93) ||
              (c[0].value == 93 && c[1].value == 52)),
             "expected two distinct deliveries without choosing a first consumer");
    }
    finish(&box);

    if (negative) {
        puts("REJECT broadcast-reserves-items: two consumers woke but the first publication supplied only one item");
        return 244;
    }
    if (close_empty)
        puts("PASS closed-empty: two waiting consumers retired, zero items consumed");
    else
        puts("PASS two-consumers: one consumed item 52; another rechecked empty, then consumed item 93");
    return 0;
}

static int model(bool negative)
{
    const bool ready_at_entry = false;
    const bool wait_returned = true;
    const bool ready_after = false;
    const bool closed_after = false;
    const bool single_check_enters = ready_at_entry || wait_returned;
    const bool loop_waits_again = !ready_after && !closed_after;
    need(single_check_enters && loop_waits_again, "synthetic single check not rejected");

    bool item_arrived = true;
    bool other_consumer_took_it = true;
    bool ready_at_reacquisition = item_arrived && !other_consumer_took_it;
    need(!ready_at_reacquisition && (item_arrived || wait_returned),
         "synthetic stale wake input invalid");
    if (negative) {
        puts("REJECT single-check-is-safe: model only; return with false predicate must rewait");
        return 243;
    }
    puts("PASS predicate-model: single check would enter on false or stale wake; loop rechecks state");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "early-state") == 0 || strcmp(mode, "--bad-early") == 0)
        return early(strcmp(mode, "early-state") != 0);
    if (strcmp(mode, "false-notice") == 0 || strcmp(mode, "--bad-wake") == 0)
        return false_notice(strcmp(mode, "false-notice") != 0);
    if (strcmp(mode, "closed-empty") == 0)
        return pair_case(true, false);
    if (strcmp(mode, "two-consumers") == 0 || strcmp(mode, "--bad-broadcast") == 0)
        return pair_case(false, strcmp(mode, "two-consumers") != 0);
    if (strcmp(mode, "predicate-model") == 0 || strcmp(mode, "--bad-if") == 0)
        return model(strcmp(mode, "predicate-model") != 0);
    return 64;
}
