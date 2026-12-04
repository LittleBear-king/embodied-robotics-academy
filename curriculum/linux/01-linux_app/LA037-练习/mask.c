#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { sample_a = SIGURG, sample_b = SIGWINCH, untouched = SIGUSR1 };

struct bits {
    bool a, b, other;
};

struct fixture {
    pthread_mutex_t mutex;
    pthread_cond_t changed;
    unsigned arrived;
    bool may_change, changed_locally, may_finish;
};

struct row {
    struct fixture *f;
    bool editor;
    struct bits initial, local, final;
};

struct chain {
    struct bits creator_initial, creator_local, descendant;
};

static void check(int rc, const char *api)
{
    if (rc != 0) {
        fprintf(stderr, "PTHREAD: %s: direct rc=%d\n", api, rc);
        exit(70);
    }
}

static void need(bool ok, const char *why)
{
    if (!ok) {
        fprintf(stderr, "HARNESS: %s\n", why);
        exit(71);
    }
}

static void posix_set_call(int rc, const char *api)
{
    if (rc == -1) {
        perror(api);
        exit(72);
    }
}

static bool member(const sigset_t *set, int signal_number)
{
    int rc = sigismember(set, signal_number);
    posix_set_call(rc, "sigismember");
    need(rc == 0 || rc == 1, "unexpected signal-set membership");
    return rc == 1;
}

static struct bits inspect_set(const sigset_t *set)
{
    return (struct bits){ member(set, sample_a), member(set, sample_b),
                          member(set, untouched) };
}

static sigset_t current_mask(void)
{
    sigset_t result;
    check(pthread_sigmask(SIG_SETMASK, NULL, &result), "read calling mask");
    return result;
}

static struct bits inspect(void)
{
    sigset_t current = current_mask();
    return inspect_set(&current);
}

static void change_bit(sigset_t *set, int number, bool enabled)
{
    if (enabled)
        posix_set_call(sigaddset(set, number), "sigaddset");
    else
        posix_set_call(sigdelset(set, number), "sigdelset");
}

static void set_pair(bool a, bool b)
{
    sigset_t next = current_mask();
    change_bit(&next, sample_a, a);
    change_bit(&next, sample_b, b);
    check(pthread_sigmask(SIG_SETMASK, &next, NULL), "set calling mask");
}

static void expect(struct bits value, bool a, bool b, bool other)
{
    need(value.a == a && value.b == b && value.other == other,
         "mask observation did not match expected bits");
}

static void restore(const sigset_t *saved, struct bits before)
{
    check(pthread_sigmask(SIG_SETMASK, saved, NULL), "restore calling mask");
    expect(inspect(), before.a, before.b, before.other);
}

static void lock(struct fixture *f)
{
    check(pthread_mutex_lock(&f->mutex), "gate lock");
}

static void unlock(struct fixture *f)
{
    check(pthread_mutex_unlock(&f->mutex), "gate unlock");
}

static void wake(struct fixture *f)
{
    check(pthread_cond_broadcast(&f->changed), "gate broadcast");
}

static void wait_next(struct fixture *f)
{
    check(pthread_cond_wait(&f->changed, &f->mutex), "gate wait");
}

static void *observe_thread(void *arg)
{
    struct row *r = arg;
    struct fixture *f = r->f;
    lock(f);
    r->initial = inspect();
    ++f->arrived;
    wake(f);

    if (r->editor) {
        while (!f->may_change)
            wait_next(f);
        set_pair(true, true);
        r->local = inspect();
        f->changed_locally = true;
        wake(f);
    }
    while (!f->may_finish)
        wait_next(f);
    r->final = inspect();
    unlock(f);
    return NULL;
}

static int inheritance(const char *mode)
{
    sigset_t saved = current_mask();
    struct bits before = inspect_set(&saved);
    struct fixture f = {0};
    check(pthread_mutex_init(&f.mutex, NULL), "gate mutex init");
    check(pthread_cond_init(&f.changed, NULL), "gate cond init");
    struct row a = { .f = &f, .editor = true };
    struct row b = { .f = &f };
    pthread_t tid_a, tid_b;

    lock(&f);
    set_pair(true, false);
    expect(inspect(), true, false, before.other);
    check(pthread_create(&tid_a, NULL, observe_thread, &a), "create A at 10");
    set_pair(false, true);
    expect(inspect(), false, true, before.other);
    check(pthread_create(&tid_b, NULL, observe_thread, &b), "create B at 01");
    while (f.arrived < 2)
        wait_next(&f);
    expect(a.initial, true, false, before.other);
    expect(b.initial, false, true, before.other);

    f.may_change = true;
    wake(&f);
    while (!f.changed_locally)
        wait_next(&f);
    expect(a.local, true, true, before.other);
    expect(inspect(), false, true, before.other);

    set_pair(false, false);
    f.may_finish = true;
    wake(&f);
    unlock(&f);
    check(pthread_join(tid_a, NULL), "join A");
    check(pthread_join(tid_b, NULL), "join B");
    expect(a.final, true, true, before.other);
    expect(b.final, false, true, before.other);
    expect(inspect(), false, false, before.other);

    restore(&saved, before);
    check(pthread_cond_destroy(&f.changed), "gate cond destroy");
    check(pthread_mutex_destroy(&f.mutex), "gate mutex destroy");

    if (strcmp(mode, "--bad-live-copy") == 0) {
        puts("REJECT late-read-follows-creator: A read 10 even after its creator changed to 01 before the read");
        return 241;
    }
    if (strcmp(mode, "--bad-global-mask") == 0) {
        puts("REJECT worker-edit-is-global: A became 11 while sibling B stayed 01 and main later became 00");
        return 242;
    }
    puts("PASS inherit-isolate: A starts 10 then 11; B stays 01; main reaches 00 then restores");
    return 0;
}

static void *read_only(void *arg)
{
    struct bits *out = arg;
    *out = inspect();
    return NULL;
}

static void *nested_creator(void *arg)
{
    struct chain *record = arg;
    record->creator_initial = inspect();
    set_pair(true, true);
    record->creator_local = inspect();
    pthread_t nested;
    check(pthread_create(&nested, NULL, read_only, &record->descendant),
          "worker creates descendant");
    check(pthread_join(nested, NULL), "worker joins descendant");
    return NULL;
}

static int chain_case(void)
{
    sigset_t saved = current_mask();
    struct bits before = inspect_set(&saved);
    set_pair(true, false);
    struct chain record;
    pthread_t creator;
    check(pthread_create(&creator, NULL, nested_creator, &record), "create worker creator");
    set_pair(false, true);
    check(pthread_join(creator, NULL), "join worker creator");
    expect(record.creator_initial, true, false, before.other);
    expect(record.creator_local, true, true, before.other);
    expect(record.descendant, true, true, before.other);
    expect(inspect(), false, true, before.other);
    restore(&saved, before);
    puts("PASS creator-chain: nested thread copied its actual creator's 11, not main's 01");
    return 0;
}

static sigset_t singleton(int number)
{
    sigset_t only;
    posix_set_call(sigemptyset(&only), "sigemptyset");
    posix_set_call(sigaddset(&only, number), "sigaddset");
    return only;
}

static int operations(bool negative)
{
    sigset_t saved = current_mask();
    struct bits before = inspect_set(&saved);
    sigset_t a = singleton(sample_a);
    sigset_t b = singleton(sample_b);
    sigset_t previous;
    set_pair(false, false);

    check(pthread_sigmask(SIG_BLOCK, &a, &previous), "block selected A");
    expect(inspect_set(&previous), false, false, before.other);
    expect(inspect(), true, false, before.other);
    check(pthread_sigmask(SIG_BLOCK, &b, &previous), "block selected B");
    expect(inspect_set(&previous), true, false, before.other);
    expect(inspect(), true, true, before.other);
    check(pthread_sigmask(SIG_UNBLOCK, &a, &previous), "unblock selected A");
    expect(inspect_set(&previous), true, true, before.other);
    expect(inspect(), false, true, before.other);
    check(pthread_sigmask(SIG_UNBLOCK, NULL, &previous), "query with null set");
    expect(inspect_set(&previous), false, true, before.other);
    expect(inspect(), false, true, before.other);

    restore(&saved, before);
    if (negative) {
        puts("REJECT unblock-clears-all: removing A preserved B and the unrelated sampled bit");
        return 243;
    }
    puts("PASS set-ops: block union, unblock removal, oldset and null query observed; original mask restored");
    return 0;
}

static int model(bool negative)
{
    const struct bits blocked = { true, false, false };
    struct observation {
        struct bits mask;
        bool event_in_story;
    };
    const struct observation no_event = { blocked, false };
    const struct observation imagined_event = { blocked, true };
    need(no_event.mask.a == imagined_event.mask.a &&
         no_event.mask.b == imagined_event.mask.b &&
         no_event.event_in_story != imagined_event.event_in_story,
         "synthetic evidence boundary mismatch");
    if (negative) {
        puts("REJECT mask-is-delivery-evidence: identical modeled masks admit distinct event histories, none was executed");
        return 244;
    }
    puts("PASS mask-model: mask membership alone does not show pending, delivery or handling");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "inherit-isolate") == 0 || strcmp(mode, "--bad-live-copy") == 0 ||
        strcmp(mode, "--bad-global-mask") == 0)
        return inheritance(mode);
    if (strcmp(mode, "creator-chain") == 0)
        return chain_case();
    if (strcmp(mode, "set-ops") == 0 || strcmp(mode, "--bad-unblock") == 0)
        return operations(strcmp(mode, "set-ops") != 0);
    if (strcmp(mode, "mask-model") == 0 || strcmp(mode, "--bad-delivery") == 0)
        return model(strcmp(mode, "mask-model") != 0);
    return 64;
}
