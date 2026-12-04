#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct fixture {
    pthread_mutex_t data;
    pthread_mutex_t gate;
    pthread_cond_t changed;
    int value;
    bool held;
    bool allow_release;
    bool released;
    bool allow_return;
};

enum lifetime { uninitialized, usable, retired };
enum owner { no_owner, main_owner, worker_owner };

struct model {
    enum lifetime phase;
    enum owner current_owner;
    unsigned possible_users;
    unsigned generation;
};

static void check(int rc, const char *operation)
{
    if (rc != 0) {
        fprintf(stderr, "PTHREAD: %s: direct rc=%d\n", operation, rc);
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

static void lock(pthread_mutex_t *mutex)
{
    check(pthread_mutex_lock(mutex), "mutex lock");
}

static void unlock(pthread_mutex_t *mutex)
{
    check(pthread_mutex_unlock(mutex), "mutex unlock");
}

static void init_checked_mutex(pthread_mutex_t *mutex)
{
    pthread_mutexattr_t attr;
    check(pthread_mutexattr_init(&attr), "mutex attr init");
    check(pthread_mutexattr_settype(&attr, PTHREAD_MUTEX_ERRORCHECK),
          "set error-check type");
    int kind = 0;
    check(pthread_mutexattr_gettype(&attr, &kind), "get mutex attr type");
    need(kind == PTHREAD_MUTEX_ERRORCHECK, "diagnostic type unavailable");
    check(pthread_mutex_init(mutex, &attr), "error-check mutex init");
    check(pthread_mutexattr_destroy(&attr), "mutex attr destroy");
}

static void announce(struct fixture *f)
{
    check(pthread_cond_broadcast(&f->changed), "condition broadcast");
}

static void wait_for_flag(struct fixture *f, const bool *flag)
{
    while (!*flag)
        check(pthread_cond_wait(&f->changed, &f->gate), "condition wait");
}

static void *worker(void *data)
{
    struct fixture *f = data;
    lock(&f->data);
    need(f->value == 20, "unexpected initial guarded value");
    f->value = 21;

    lock(&f->gate);
    f->held = true;
    announce(f);
    wait_for_flag(f, &f->allow_release);
    unlock(&f->gate);
    unlock(&f->data);

    lock(&f->gate);
    f->released = true;
    announce(f);
    wait_for_flag(f, &f->allow_return);
    unlock(&f->gate);

    lock(&f->data);
    need(f->value == 22, "worker did not see main's guarded update");
    f->value = 23;
    unlock(&f->data);
    return NULL;
}

static int handoff(const char *mode)
{
    struct fixture f = { .value = 20 };
    init_checked_mutex(&f.data);
    check(pthread_mutex_init(&f.gate, NULL), "gate mutex init");
    check(pthread_cond_init(&f.changed, NULL), "condition init");
    pthread_t id;
    check(pthread_create(&id, NULL, worker, &f), "create worker");

    lock(&f.gate);
    wait_for_flag(&f, &f.held);
    unlock(&f.gate);
    int before = pthread_mutex_trylock(&f.data);
    need(before == EBUSY, "held error-check mutex must report busy");
    int wrong_owner = pthread_mutex_unlock(&f.data);
    need(wrong_owner == EPERM, "error-check unlock must reject a nonowner");
    int after = pthread_mutex_trylock(&f.data);
    need(after == EBUSY, "rejected unlock must leave active owner in place");

    lock(&f.gate);
    f.allow_release = true;
    announce(&f);
    wait_for_flag(&f, &f.released);
    need(!f.allow_return, "worker must still be held after first unlock");
    unlock(&f.gate);

    check(pthread_mutex_trylock(&f.data), "main acquires released mutex");
    need(f.value == 21, "initial owner update not visible");
    f.value = 22;
    unlock(&f.data);

    lock(&f.gate);
    f.allow_return = true;
    announce(&f);
    unlock(&f.gate);
    check(pthread_join(id, NULL), "join worker");
    lock(&f.data);
    need(f.value == 23, "final worker update missing");
    unlock(&f.data);

    check(pthread_cond_destroy(&f.changed), "condition destroy");
    check(pthread_mutex_destroy(&f.gate), "gate mutex destroy");
    check(pthread_mutex_destroy(&f.data), "data mutex destroy");

    if (strcmp(mode, "--bad-owner") == 0) {
        puts("REJECT nonowner-can-unlock: error-check returned EPERM and the owner still held the mutex");
        return 241;
    }
    if (strcmp(mode, "--bad-idle") == 0) {
        puts("REJECT unlocked-means-retired: worker was still live and later reacquired, then was joined");
        return 243;
    }
    puts("PASS handoff: held EBUSY, nonowner EPERM, guarded 20/21/22/23, join before destroy");
    return 0;
}

static int self_lock(bool negative)
{
    pthread_mutex_t mutex;
    init_checked_mutex(&mutex);
    lock(&mutex);
    int rejected = pthread_mutex_lock(&mutex);
    need(rejected == EDEADLK, "error-check owner relock must fail");
    unlock(&mutex);
    check(pthread_mutex_trylock(&mutex), "reacquire after normal unlock");
    unlock(&mutex);
    check(pthread_mutex_destroy(&mutex), "destroy after unlock");
    if (negative) {
        puts("REJECT successful-nesting: error-check owner relock returned EDEADLK, no second ownership granted");
        return 242;
    }
    puts("PASS self-check: defined EDEADLK returned, original ownership released exactly once");
    return 0;
}

static int reinitialize(void)
{
    pthread_mutex_t storage;
    init_checked_mutex(&storage);
    lock(&storage);
    unlock(&storage);
    check(pthread_mutex_destroy(&storage), "destroy generation one");

    init_checked_mutex(&storage);
    lock(&storage);
    unlock(&storage);
    check(pthread_mutex_destroy(&storage), "destroy generation two");
    puts("PASS reinitialize: same storage, two nonoverlapping explicit init/unlock/destroy lifecycles");
    return 0;
}

static bool may_destroy(struct model m)
{
    return m.phase == usable && m.current_owner == no_owner &&
           m.possible_users == 0;
}

static bool lease_valid(struct model m, unsigned generation)
{
    return m.phase == usable && generation == m.generation;
}

static int run_model(bool negative)
{
    struct model m = { .phase = uninitialized, .current_owner = no_owner,
                       .generation = 1 };
    need(!may_destroy(m) && !lease_valid(m, 1), "uninitialized model invalid");
    m.phase = usable;
    m.current_owner = worker_owner;
    m.possible_users = 1;
    need(!may_destroy(m) && lease_valid(m, 1), "owned model invalid");
    m.current_owner = no_owner;
    need(!may_destroy(m), "empty owners do not retire possible users");
    m.possible_users = 0;
    need(may_destroy(m), "quiescent model should allow destroy");
    m.phase = retired;
    need(!may_destroy(m) && !lease_valid(m, 1), "retired generation still accepted");
    m.phase = usable;
    m.generation = 2;
    need(lease_valid(m, 2) && !lease_valid(m, 1), "old reference crossed reinitialization");
    if (negative) {
        puts("REJECT same-storage-is-same-mutex: old modeled lease refused after new initialization");
        return 244;
    }
    puts("PASS lifecycle-model: live owner and possible users block retirement; new generation rejects old lease");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "handoff") == 0 || strcmp(mode, "--bad-owner") == 0 ||
        strcmp(mode, "--bad-idle") == 0)
        return handoff(mode);
    if (strcmp(mode, "self-check") == 0 || strcmp(mode, "--bad-depth") == 0)
        return self_lock(strcmp(mode, "self-check") != 0);
    if (strcmp(mode, "reinitialize") == 0)
        return reinitialize();
    if (strcmp(mode, "lifecycle-model") == 0 || strcmp(mode, "--bad-storage") == 0)
        return run_model(strcmp(mode, "lifecycle-model") != 0);
    return 64;
}
