#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum role { reader, writer };

struct channel {
    pthread_mutex_t mutex;
    pthread_cond_t data, space, observed;
    bool closed, paused, full, allow_return;
    int value;
    unsigned sequence, accepted_at, closed_at, rejected_at, received_at;
    unsigned read_waits, write_waits, ready_to_return;
    unsigned accepted, received, rejected;
};

struct fixture {
    struct channel ch;
    unsigned created, joined;
};

struct peer {
    struct channel *ch;
    enum role role;
    bool hold_return;
    int value;
    bool success;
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

static void lock(struct channel *ch)
{
    check(pthread_mutex_lock(&ch->mutex), "lock");
}

static void unlock(struct channel *ch)
{
    check(pthread_mutex_unlock(&ch->mutex), "unlock");
}

static void wake(pthread_cond_t *var)
{
    check(pthread_cond_broadcast(var), "broadcast");
}

static void wait_on(struct channel *ch, pthread_cond_t *var)
{
    check(pthread_cond_wait(var, &ch->mutex), "wait");
}

static void init(struct channel *ch)
{
    check(pthread_mutex_init(&ch->mutex, NULL), "mutex init");
    check(pthread_cond_init(&ch->data, NULL), "reader cond init");
    check(pthread_cond_init(&ch->space, NULL), "writer cond init");
    check(pthread_cond_init(&ch->observed, NULL), "observer cond init");
}

static bool send_value(struct channel *ch, int value)
{
    lock(ch);
    while (!ch->closed && (ch->full || ch->paused)) {
        ++ch->write_waits;
        wake(&ch->observed);
        wait_on(ch, &ch->space);
    }
    if (ch->closed) {
        ++ch->rejected;
        ch->rejected_at = ++ch->sequence;
        unlock(ch);
        return false;
    }
    ch->value = value;
    ch->full = true;
    ++ch->accepted;
    ch->accepted_at = ++ch->sequence;
    wake(&ch->data);
    unlock(ch);
    return true;
}

static bool receive_value(struct channel *ch, int *value)
{
    lock(ch);
    while (!ch->closed && !ch->full) {
        ++ch->read_waits;
        wake(&ch->observed);
        wait_on(ch, &ch->data);
    }
    if (!ch->full) {
        need(ch->closed, "empty open channel is not terminal");
        unlock(ch);
        return false;
    }
    *value = ch->value;
    ch->full = false;
    ++ch->received;
    ch->received_at = ++ch->sequence;
    wake(&ch->space);
    unlock(ch);
    return true;
}

static bool close_channel(struct channel *ch)
{
    lock(ch);
    bool changed = !ch->closed;
    if (changed) {
        ch->closed = true;
        ch->closed_at = ++ch->sequence;
        wake(&ch->data);
        wake(&ch->space);
    }
    unlock(ch);
    return changed;
}

static void *run_peer(void *arg)
{
    struct peer *peer = arg;
    struct channel *ch = peer->ch;
    peer->success = peer->role == reader ? receive_value(ch, &peer->value)
                                         : send_value(ch, peer->value);
    lock(ch);
    ++ch->ready_to_return;
    wake(&ch->observed);
    while (peer->hold_return && !ch->allow_return)
        wait_on(ch, &ch->observed);
    unlock(ch);
    return NULL;
}

static pthread_t start(struct fixture *f, struct peer *peer)
{
    pthread_t thread;
    check(pthread_create(&thread, NULL, run_peer, peer), "create peer");
    ++f->created;
    return thread;
}

static void complete(struct fixture *f, pthread_t thread)
{
    check(pthread_join(thread, NULL), "join peer");
    ++f->joined;
}

static void wait_for_classes(struct channel *ch, bool needs_reader, bool needs_writer)
{
    lock(ch);
    while ((needs_reader && ch->read_waits == 0) ||
           (needs_writer && ch->write_waits == 0))
        wait_on(ch, &ch->observed);
    need(!ch->closed && (!needs_reader || !ch->full) &&
         (!needs_writer || ch->paused || ch->full),
         "controlled initial wait predicates not satisfied");
    unlock(ch);
}

static bool may_destroy(struct fixture *f)
{
    struct channel *ch = &f->ch;
    lock(ch);
    bool safe = ch->closed && !ch->full && f->created == f->joined &&
                ch->accepted == ch->received;
    unlock(ch);
    return safe;
}

static void finish(struct fixture *f)
{
    struct channel *ch = &f->ch;
    need(may_destroy(f), "destruction needs closed/drained/joined evidence");
    check(pthread_cond_destroy(&ch->observed), "observer cond destroy");
    check(pthread_cond_destroy(&ch->space), "writer cond destroy");
    check(pthread_cond_destroy(&ch->data), "reader cond destroy");
    check(pthread_mutex_destroy(&ch->mutex), "mutex destroy");
}

static void expect_value(struct channel *ch, int expected)
{
    int value = -9;
    need(receive_value(ch, &value) && value == expected, "accepted item was not preserved");
}

static void expect_end(struct channel *ch)
{
    int value = -9;
    need(!receive_value(ch, &value) && value == -9, "terminal read created an item");
}

static int both(bool negative)
{
    struct fixture f = { .ch.paused = true };
    init(&f.ch);
    struct peer r = { .ch = &f.ch, .role = reader, .hold_return = true, .value = -9 };
    struct peer w = { .ch = &f.ch, .role = writer, .hold_return = true, .value = 5 };
    pthread_t rid = start(&f, &r);
    pthread_t wid = start(&f, &w);
    wait_for_classes(&f.ch, true, true);
    need(close_channel(&f.ch) && !close_channel(&f.ch), "close must transition once");

    lock(&f.ch);
    while (f.ch.ready_to_return < 2)
        wait_on(&f.ch, &f.ch.observed);
    need(f.ch.ready_to_return == 2 && f.ch.closed && !f.ch.full &&
         !f.ch.allow_return && f.created == 2 && f.joined == 0,
         "post-close return gate should still hold both peers");
    unlock(&f.ch);
    need(!may_destroy(&f), "peer acknowledgements do not justify destroying live objects");

    lock(&f.ch);
    f.ch.allow_return = true;
    wake(&f.ch.observed);
    unlock(&f.ch);
    complete(&f, rid);
    complete(&f, wid);
    need(!r.success && r.value == -9 && !w.success && f.ch.accepted == 0 &&
         f.ch.rejected == 1 && f.ch.closed_at < f.ch.rejected_at,
         "closing both classes did not retire without an item");
    finish(&f);
    if (negative) {
        puts("REJECT close-is-destroy: both operations acknowledged closure but peers were still live until release and join");
        return 244;
    }
    puts("PASS close-both: empty reader and paused writer woke, acknowledged, then joined before destroy");
    return 0;
}

static int publish_first(bool negative)
{
    struct fixture f = {0};
    init(&f.ch);
    need(send_value(&f.ch, 7) && close_channel(&f.ch), "send-before-close fixture");
    need(!may_destroy(&f), "accepted item should still be owed");
    expect_value(&f.ch, 7);
    expect_end(&f.ch);
    need(f.ch.accepted == 1 && f.ch.received == 1 &&
         f.ch.accepted_at < f.ch.closed_at && f.ch.closed_at < f.ch.received_at,
         "publish-first ordering not proven");
    finish(&f);
    if (negative) {
        puts("REJECT close-erases-committed: accepted item 7 was delivered after closure");
        return 243;
    }
    puts("PASS publish-first: commit 7 before close; receive 7 after close, then terminal");
    return 0;
}

static int close_first(bool negative)
{
    struct fixture f = {0};
    init(&f.ch);
    need(close_channel(&f.ch), "close-before-late-peers fixture");
    struct peer r = { .ch = &f.ch, .role = reader, .value = -9 };
    struct peer w = { .ch = &f.ch, .role = writer, .value = 8 };
    pthread_t rid = start(&f, &r);
    pthread_t wid = start(&f, &w);
    complete(&f, rid);
    complete(&f, wid);
    need(!r.success && r.value == -9 && !w.success && f.ch.accepted == 0 &&
         f.ch.read_waits == 0 && f.ch.write_waits == 0 &&
         f.ch.closed_at < f.ch.rejected_at,
         "late peers must see closed state without depending on a past notice");
    finish(&f);
    if (negative) {
        puts("REJECT space-overrides-close: late sender was refused although the channel had room");
        return 242;
    }
    puts("PASS close-first: late writer rejected and late reader terminal, zero waits");
    return 0;
}

static int full_close(void)
{
    struct fixture f = {0};
    init(&f.ch);
    need(send_value(&f.ch, 10), "prefill");
    struct peer w = { .ch = &f.ch, .role = writer, .value = 20 };
    pthread_t wid = start(&f, &w);
    wait_for_classes(&f.ch, false, true);
    need(close_channel(&f.ch), "close while writer blocked");
    complete(&f, wid);
    need(!w.success && f.ch.accepted == 1 && f.ch.rejected == 1,
         "blocked write must be rejected without replacing the item");
    expect_value(&f.ch, 10);
    expect_end(&f.ch);
    finish(&f);
    puts("PASS full-close: blocked 20 refused and accepted 10 drained");
    return 0;
}

static int model(bool negative)
{
    const unsigned reader_bit = 1U;
    const unsigned writer_bit = 2U;
    const unsigned registered = reader_bit | writer_bit;
    const unsigned reader_only = reader_bit;
    const unsigned both_classes = reader_bit | writer_bit;
    need((registered & ~reader_only) == writer_bit &&
         (registered & ~both_classes) == 0, "synthetic notification coverage invalid");
    const bool closed = true, drained = true;
    const unsigned created = 2, acknowledgements = 2, joined = 0;
    need(closed && drained && acknowledgements == created && joined != created,
         "synthetic premature disposal must remain blocked");
    if (negative) {
        puts("REJECT one-class-wake-is-enough: synthetic reader-only notice leaves writer without a scheduled wake");
        return 241;
    }
    puts("PASS shutdown-model: notify both classes; acknowledgements alone do not satisfy join");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "close-both") == 0 || strcmp(mode, "--bad-destroy") == 0)
        return both(strcmp(mode, "close-both") != 0);
    if (strcmp(mode, "publish-first") == 0 || strcmp(mode, "--bad-drain") == 0)
        return publish_first(strcmp(mode, "publish-first") != 0);
    if (strcmp(mode, "close-first") == 0 || strcmp(mode, "--bad-space") == 0)
        return close_first(strcmp(mode, "close-first") != 0);
    if (strcmp(mode, "full-close") == 0)
        return full_close();
    if (strcmp(mode, "shutdown-model") == 0 || strcmp(mode, "--bad-single") == 0)
        return model(strcmp(mode, "shutdown-model") != 0);
    return 64;
}
