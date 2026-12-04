#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { capacity = 2, workers = 2, max_id = 6 };
enum state { never_offered, queued, assigned, succeeded, failed, full, closed };

struct task {
    unsigned id;
    bool injected_failure;
};

struct row {
    enum state state;
    unsigned worker, start_order;
    int result;
};

struct pool {
    pthread_mutex_t mutex;
    pthread_cond_t work_available, changed;
    struct task queue[capacity];
    struct row row[max_id + 1];
    unsigned head, tail, waiting, active, start_sequence;
    unsigned offered, accepted, ok, errors, rejected_full, rejected_closed;
    unsigned limit, idle_mask, departing;
    bool not_accepting, may_execute, may_return;
};

struct fixture {
    struct pool pool;
    pthread_t threads[workers];
    unsigned created, joined;
};

struct worker_data {
    struct pool *pool;
    unsigned index;
};

struct sheet {
    unsigned offered, accepted, queued, assigned, ok, errors, full, closed_reject;
    unsigned planned, created, departure, joined;
    bool stopped_accepting;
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

static void lock(struct pool *p)
{
    check(pthread_mutex_lock(&p->mutex), "lock");
}

static void unlock(struct pool *p)
{
    check(pthread_mutex_unlock(&p->mutex), "unlock");
}

static void notify(pthread_cond_t *c)
{
    check(pthread_cond_broadcast(c), "broadcast");
}

static void wait_on(struct pool *p, pthread_cond_t *c)
{
    check(pthread_cond_wait(c, &p->mutex), "condition wait");
}

static void invariants(struct pool *p)
{
    unsigned by_state[7] = {0};
    for (unsigned i = 1; i <= max_id; ++i)
        ++by_state[p->row[i].state];
    need(p->waiting <= capacity && p->active <= p->limit &&
         p->head < capacity && p->tail < capacity &&
         p->tail == (p->head + p->waiting) % capacity &&
         p->offered == p->accepted + p->rejected_full + p->rejected_closed &&
         p->accepted == p->waiting + p->active + p->ok + p->errors &&
         by_state[queued] == p->waiting && by_state[assigned] == p->active &&
         by_state[succeeded] == p->ok && by_state[failed] == p->errors &&
         by_state[full] == p->rejected_full && by_state[closed] == p->rejected_closed,
         "ledger invariants");
}

static enum state offer(struct pool *p, struct task task)
{
    need(task.id > 0 && task.id <= max_id, "only known fixture IDs");
    lock(p);
    struct row *r = &p->row[task.id];
    need(r->state == never_offered, "duplicate offer ID");
    ++p->offered;
    if (p->not_accepting) {
        r->state = closed;
        ++p->rejected_closed;
    } else if (p->waiting == capacity) {
        r->state = full;
        ++p->rejected_full;
    } else {
        p->queue[p->tail] = task;
        p->tail = (p->tail + 1) % capacity;
        r->state = queued;
        ++p->waiting;
        ++p->accepted;
        check(pthread_cond_signal(&p->work_available), "wake one worker");
    }
    invariants(p);
    enum state outcome = r->state;
    unlock(p);
    return outcome;
}

static void close_pool(struct pool *p)
{
    lock(p);
    need(!p->not_accepting, "fixture closes just once");
    p->not_accepting = true;
    invariants(p);
    notify(&p->work_available);
    unlock(p);
}

static void *work(void *arg)
{
    struct worker_data *w = arg;
    struct pool *p = w->pool;
    unsigned bit = 1U << w->index;
    lock(p);
    for (;;) {
        while (p->waiting == 0 && !p->not_accepting) {
            p->idle_mask |= bit;
            notify(&p->changed);
            wait_on(p, &p->work_available);
        }
        p->idle_mask &= ~bit;
        if (p->waiting == 0) {
            need(p->not_accepting, "open empty pool is not terminal");
            ++p->departing;
            notify(&p->changed);
            while (!p->may_return)
                wait_on(p, &p->changed);
            unlock(p);
            return NULL;
        }
        struct task task = p->queue[p->head];
        p->head = (p->head + 1) % capacity;
        --p->waiting;
        ++p->active;
        struct row *r = &p->row[task.id];
        need(r->state == queued, "dispatch must start from queued");
        r->state = assigned;
        r->worker = w->index + 1;
        r->start_order = ++p->start_sequence;
        invariants(p);
        notify(&p->changed);
        while (!p->may_execute)
            wait_on(p, &p->changed);
        unlock(p);

        int result = task.injected_failure ? -1 : (int)task.id + 40;

        lock(p);
        need(r->state == assigned && p->active > 0, "duplicate completion");
        --p->active;
        r->result = result;
        if (task.injected_failure) {
            r->state = failed;
            ++p->errors;
        } else {
            r->state = succeeded;
            ++p->ok;
        }
        invariants(p);
    }
}

static void init(struct fixture *f, struct worker_data data[workers], unsigned n)
{
    struct pool *p = &f->pool;
    need(n > 0 && n <= workers, "worker budget");
    p->limit = n;
    check(pthread_mutex_init(&p->mutex, NULL), "mutex init");
    check(pthread_cond_init(&p->work_available, NULL), "work cond init");
    check(pthread_cond_init(&p->changed, NULL), "observer cond init");
    for (unsigned i = 0; i < n; ++i) {
        data[i] = (struct worker_data){ .pool = p, .index = i };
        check(pthread_create(&f->threads[i], NULL, work, &data[i]), "create worker");
        ++f->created;
    }
}

static struct sheet snapshot(struct fixture *f)
{
    struct pool *p = &f->pool;
    lock(p);
    invariants(p);
    struct sheet result = {
        p->offered, p->accepted, p->waiting, p->active, p->ok, p->errors,
        p->rejected_full, p->rejected_closed,
        p->limit, f->created, p->departing, f->joined, p->not_accepting
    };
    unlock(p);
    return result;
}

static bool consistent(struct sheet s)
{
    return s.offered == s.accepted + s.full + s.closed_reject &&
           s.accepted == s.queued + s.assigned + s.ok + s.errors &&
           s.created <= s.planned && s.departure <= s.created &&
           s.joined <= s.departure;
}

static bool destroyable(struct sheet s)
{
    return consistent(s) && s.stopped_accepting && s.queued == 0 &&
           s.assigned == 0 && s.created == s.joined;
}

static void await_active(struct pool *p, unsigned n)
{
    lock(p);
    while (p->active < n)
        wait_on(p, &p->changed);
    need(!p->may_execute && p->active == n && p->waiting == 0,
         "execution gate fixture");
    unlock(p);
}

static void allow_work(struct pool *p)
{
    lock(p);
    p->may_execute = true;
    notify(&p->changed);
    unlock(p);
}

static void await_idle(struct pool *p, unsigned mask)
{
    lock(p);
    while (p->idle_mask != mask)
        wait_on(p, &p->changed);
    need(!p->not_accepting && p->accepted == 0, "idle closure fixture");
    unlock(p);
}

static void close_receipts_and_join(struct fixture *f)
{
    struct pool *p = &f->pool;
    lock(p);
    while (p->departing < f->created)
        wait_on(p, &p->changed);
    need(p->departing == f->created && !p->may_return &&
         p->not_accepting && p->waiting == 0 && p->active == 0,
         "departure checkpoint before join");
    unlock(p);
    struct sheet mid = snapshot(f);
    need(mid.departure == mid.created && mid.joined == 0 && !destroyable(mid),
         "departure acknowledgements cannot authorize destruction");

    lock(p);
    p->may_return = true;
    notify(&p->changed);
    unlock(p);
    for (unsigned i = 0; i < f->created; ++i) {
        check(pthread_join(f->threads[i], NULL), "join worker");
        ++f->joined;
    }
    need(destroyable(snapshot(f)), "quiescence proof absent");
}

static void finish(struct fixture *f)
{
    check(pthread_cond_destroy(&f->pool.changed), "observer cond destroy");
    check(pthread_cond_destroy(&f->pool.work_available), "work cond destroy");
    check(pthread_mutex_destroy(&f->pool.mutex), "mutex destroy");
}

static int saturated(int negative)
{
    struct fixture f = {0};
    struct worker_data data[workers];
    init(&f, data, 2);
    need(offer(&f.pool, (struct task){1, false}) == queued &&
         offer(&f.pool, (struct task){2, false}) == queued, "start two jobs");
    await_active(&f.pool, 2);
    need(offer(&f.pool, (struct task){3, false}) == queued &&
         offer(&f.pool, (struct task){4, false}) == queued &&
         offer(&f.pool, (struct task){5, false}) == full, "fill and reject");
    struct sheet tight = snapshot(&f);
    need(tight.offered == 5 && tight.accepted == 4 && tight.assigned == 2 &&
         tight.queued == 2 && tight.ok == 0 && tight.errors == 0 &&
         tight.full == 1 && tight.closed_reject == 0, "saturation proof");

    close_pool(&f.pool);
    need(offer(&f.pool, (struct task){6, false}) == closed, "close before capacity test");
    struct sheet stopping = snapshot(&f);
    need(stopping.full == 1 && stopping.closed_reject == 1 &&
         stopping.queued == 2 && stopping.assigned == 2, "close preserves accepted work");
    allow_work(&f.pool);
    close_receipts_and_join(&f);

    struct sheet end = snapshot(&f);
    need(end.accepted == 4 && end.ok == 4 && end.errors == 0 &&
         end.full == 1 && end.closed_reject == 1 && end.joined == 2,
         "bounded drain summary");
    for (unsigned id = 1; id <= 4; ++id)
        need(f.pool.row[id].state == succeeded &&
             f.pool.row[id].start_order == id &&
             f.pool.row[id].result == (int)id + 40, "owned FIFO work mismatch");
    finish(&f);
    if (negative == 241) {
        puts("REJECT accepted-is-executing: four accepted meant two assigned and two queued, no payload finished");
        return 241;
    }
    if (negative == 242) {
        puts("REJECT full-equals-closed: same occupancy produced full first and closed after admission ended");
        return 242;
    }
    puts("PASS saturated-drain: 4 accepted, full=1 closed=1; 4 finished and both workers joined");
    return 0;
}

static int failure_case(bool negative)
{
    struct fixture f = {0};
    struct worker_data data[workers];
    init(&f, data, 1);
    need(offer(&f.pool, (struct task){1, true}) == queued, "accept failing job");
    await_active(&f.pool, 1);
    need(offer(&f.pool, (struct task){2, false}) == queued &&
         offer(&f.pool, (struct task){3, false}) == queued, "accept successor jobs");
    close_pool(&f.pool);
    allow_work(&f.pool);
    close_receipts_and_join(&f);

    struct sheet s = snapshot(&f);
    need(s.accepted == 3 && s.ok == 2 && s.errors == 1 && s.full == 0 &&
         s.closed_reject == 0 && s.joined == 1 &&
         f.pool.row[1].state == failed && f.pool.row[1].result == -1 &&
         f.pool.row[2].result == 42 && f.pool.row[3].result == 43,
         "failure must remain an accepted job result");
    for (unsigned id = 1; id <= 3; ++id)
        need(f.pool.row[id].worker == 1 && f.pool.row[id].start_order == id,
             "same worker must process successors after its failed job");
    finish(&f);
    if (negative) {
        puts("REJECT failed-job-kills-worker: one accepted job failed, the same worker processed both FIFO successors");
        return 243;
    }
    puts("PASS job-failure: accepted=3, ok=2 error=1; same worker stayed and joined");
    return 0;
}

static int idle_case(bool negative)
{
    struct fixture f = {0};
    struct worker_data data[workers];
    init(&f, data, 2);
    await_idle(&f.pool, 3U);
    close_pool(&f.pool);
    close_receipts_and_join(&f);
    struct sheet s = snapshot(&f);
    need(s.accepted == 0 && s.joined == 2, "empty closure fabricated work");
    finish(&f);
    if (negative) {
        puts("REJECT departure-is-join: both empty workers acknowledged departure while still gated and unjoined");
        return 244;
    }
    puts("PASS idle-close: both empty waiters acknowledged, then returned and joined; zero jobs");
    return 0;
}

static int model(bool negative)
{
    struct sheet partial = { .planned = 2, .created = 1, .departure = 1,
                             .stopped_accepting = true };
    need(consistent(partial) && !destroyable(partial), "partial create still owns one join");
    partial.joined = 1;
    need(destroyable(partial), "planned but uncreated worker must not invent a wait");
    struct sheet corrupt = partial;
    corrupt.joined = 2;
    need(!consistent(corrupt) && !destroyable(corrupt), "fabricated join count accepted");
    struct sheet wrong_result = partial;
    wrong_result.errors = 1;
    need(!consistent(wrong_result), "unaccepted job misclassified as task failure");
    if (negative) {
        puts("REJECT planned-is-created: synthetic partial startup requires exactly one real join, not two");
        return 245;
    }
    puts("PASS fault-model: partial creation, accepted-job errors and teardown receipts remain separate");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "saturated-drain") == 0)
        return saturated(0);
    if (strcmp(mode, "--bad-accepted") == 0)
        return saturated(241);
    if (strcmp(mode, "--bad-full") == 0)
        return saturated(242);
    if (strcmp(mode, "job-failure") == 0 || strcmp(mode, "--bad-failure") == 0)
        return failure_case(strcmp(mode, "job-failure") != 0);
    if (strcmp(mode, "idle-close") == 0 || strcmp(mode, "--bad-join") == 0)
        return idle_case(strcmp(mode, "idle-close") != 0);
    if (strcmp(mode, "fault-model") == 0 || strcmp(mode, "--bad-created") == 0)
        return model(strcmp(mode, "fault-model") != 0);
    return 64;
}
