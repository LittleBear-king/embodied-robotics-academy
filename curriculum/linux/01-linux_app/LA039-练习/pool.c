#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { max_jobs = 8, max_slots = 3, max_depth = 4, horizon = 32 };
enum kind { general, specialist, universal };
enum policy { strict_fifo, first_eligible };
enum phase { future, queued, running, completed, rejected };

struct job {
    int arrives, duration;
    enum kind kind;
};

struct row {
    enum phase phase;
    int accepted_at, started_at, finished_at, rejected_at;
};

struct slot {
    enum kind kind;
    int job_id, due;
};

struct cut {
    int offered, accepted, queued, running, completed, rejected;
};

struct result {
    struct row row[max_jobs];
    struct cut cut[horizon + 1];
    int finish, head_block_ticks, peak_busy, peak_queued;
};

struct simulation {
    const struct job *jobs;
    int count, workers, limit, offered, accepted, rejected, completed;
    enum policy policy;
    struct slot slot[max_slots];
    int backlog[max_depth], waiting;
    struct result out;
};

static void need(bool good, const char *reason)
{
    if (!good) {
        fprintf(stderr, "HARNESS: %s\n", reason);
        exit(71);
    }
}

static int fit(const struct simulation *s, int job)
{
    for (int i = 0; i < s->workers; ++i)
        if (s->slot[i].job_id < 0 &&
            (s->slot[i].kind == universal || s->slot[i].kind == s->jobs[job].kind))
            return i;
    return -1;
}

static void start(struct simulation *s, int slot, int id, int tick)
{
    struct row *r = &s->out.row[id];
    need(r->phase == queued && s->slot[slot].job_id < 0, "invalid dispatch state");
    r->phase = running;
    r->started_at = tick;
    s->slot[slot].job_id = id;
    s->slot[slot].due = tick + s->jobs[id].duration;
}

static void dispatch(struct simulation *s, int tick)
{
    while (s->waiting != 0) {
        int at = -1, worker = -1;
        int scan = s->policy == strict_fifo ? 1 : s->waiting;
        for (int i = 0; i < scan; ++i) {
            worker = fit(s, s->backlog[i]);
            if (worker >= 0) {
                at = i;
                break;
            }
        }
        if (at < 0)
            break;
        int id = s->backlog[at];
        for (int i = at + 1; i < s->waiting; ++i)
            s->backlog[i - 1] = s->backlog[i];
        --s->waiting;
        start(s, worker, id, tick);
    }
}

static void complete_due(struct simulation *s, int tick)
{
    for (int i = 0; i < s->workers; ++i) {
        struct slot *w = &s->slot[i];
        if (w->job_id >= 0 && w->due == tick) {
            struct row *r = &s->out.row[w->job_id];
            need(r->phase == running, "invalid completion state");
            r->phase = completed;
            r->finished_at = tick;
            ++s->completed;
            w->job_id = -1;
        }
    }
}

static void offer(struct simulation *s, int id, int tick)
{
    struct row *r = &s->out.row[id];
    need(r->phase == future, "duplicate offering");
    ++s->offered;
    int worker = s->waiting == 0 ? fit(s, id) : -1;
    if (worker < 0 && s->waiting == s->limit) {
        r->phase = rejected;
        r->rejected_at = tick;
        ++s->rejected;
        return;
    }
    r->phase = queued;
    r->accepted_at = tick;
    ++s->accepted;
    if (worker >= 0) {
        start(s, worker, id, tick);
    } else {
        s->backlog[s->waiting++] = id;
        if (s->waiting > s->out.peak_queued)
            s->out.peak_queued = s->waiting;
    }
    dispatch(s, tick);
}

static bool blocked_head(const struct simulation *s)
{
    if (s->waiting < 2 || fit(s, s->backlog[0]) >= 0)
        return false;
    for (int i = 1; i < s->waiting; ++i)
        if (fit(s, s->backlog[i]) >= 0)
            return true;
    return false;
}

static void snapshot(struct simulation *s, int tick)
{
    int by_phase[5] = {0};
    for (int i = 0; i < s->count; ++i)
        ++by_phase[s->out.row[i].phase];
    int busy = 0;
    for (int i = 0; i < s->workers; ++i)
        if (s->slot[i].job_id >= 0)
            ++busy;
    need(s->waiting <= s->limit && busy <= s->workers &&
         by_phase[queued] == s->waiting && by_phase[running] == busy &&
         by_phase[completed] == s->completed && by_phase[rejected] == s->rejected &&
         s->offered == s->accepted + s->rejected &&
         s->accepted == s->waiting + busy + s->completed,
         "stage accounting mismatch");
    if (busy > s->out.peak_busy)
        s->out.peak_busy = busy;
    s->out.cut[tick] = (struct cut){s->offered, s->accepted, s->waiting,
                                    busy, s->completed, s->rejected};
}

static struct result run(const struct job *jobs, int count, const int *order,
                         const enum kind *kinds, int workers, int limit,
                         enum policy policy)
{
    need(count > 0 && count <= max_jobs && workers > 0 && workers <= max_slots &&
         limit >= 0 && limit <= max_depth, "fixture limits violated");
    struct simulation s = { .jobs = jobs, .count = count, .workers = workers,
                            .limit = limit, .policy = policy };
    bool seen[max_jobs] = {0};
    int previous = -1;
    for (int i = 0; i < count; ++i) {
        int id = order[i];
        need(id >= 0 && id < count && !seen[id], "invalid stable arrival order");
        seen[id] = true;
        need(jobs[id].arrives >= 0 && jobs[id].arrives >= previous &&
             jobs[id].arrives < horizon && jobs[id].duration > 0 &&
             jobs[id].duration <= horizon, "invalid synthetic time");
        previous = jobs[id].arrives;
        s.out.row[id] = (struct row){future, -1, -1, -1, -1};
    }
    for (int i = 0; i < workers; ++i)
        s.slot[i] = (struct slot){ .kind = kinds[i], .job_id = -1 };

    int next = 0;
    for (int tick = 0; tick <= horizon; ++tick) {
        complete_due(&s, tick);
        dispatch(&s, tick);
        while (next < count && jobs[order[next]].arrives == tick)
            offer(&s, order[next++], tick);
        snapshot(&s, tick);
        if (s.completed + s.rejected == count) {
            s.out.finish = tick;
            return s.out;
        }
        if (blocked_head(&s))
            ++s.out.head_block_ticks;
    }
    need(false, "finite model did not settle within its own horizon");
    return s.out;
}

static const struct job same_batch[] = {
    {0, 6, general}, {0, 1, general}, {0, 1, general}
};
static const int fixed_order[] = {0, 1, 2};
static const enum kind generic_slots[] = {universal, universal};

static int ordering(bool negative)
{
    const int shorter_first[] = {1, 2, 0};
    struct result long_first = run(same_batch, 3, fixed_order, generic_slots,
                                   1, 2, strict_fifo);
    struct result short_first = run(same_batch, 3, shorter_first, generic_slots,
                                    1, 2, strict_fifo);
    need(long_first.row[1].started_at == 6 && long_first.row[2].started_at == 7 &&
         short_first.row[1].started_at == 0 && short_first.row[2].started_at == 1 &&
         long_first.row[0].started_at == 0 && short_first.row[0].started_at == 2 &&
         long_first.finish == 8 && short_first.finish == 8 &&
         long_first.cut[8].completed == 3 && short_first.cut[8].completed == 3,
         "equal-work ordering comparison mismatch");
    if (negative) {
        puts("REJECT total-work-fixes-short-wait: the same jobs and end tick 8 gave short waits 6/7 versus 0/1");
        return 241;
    }
    puts("PASS ordering: same three jobs and finish tick 8; short waits 6/7 versus 0/1");
    return 0;
}

static int capacities(int negative)
{
    struct result tight = run(same_batch, 3, fixed_order, generic_slots,
                              1, 1, strict_fifo);
    struct result buffered = run(same_batch, 3, fixed_order, generic_slots,
                                 1, 2, strict_fifo);
    struct result parallel = run(same_batch, 3, fixed_order, generic_slots,
                                 2, 1, strict_fifo);
    struct cut t = tight.cut[0], b = buffered.cut[0], p = parallel.cut[0];
    need(t.offered == 3 && t.accepted == 2 && t.queued == 1 && t.running == 1 &&
         t.completed == 0 && t.rejected == 1 && tight.row[2].phase == rejected &&
         tight.row[2].accepted_at == -1 && tight.row[2].started_at == -1 &&
         tight.row[2].rejected_at == 0, "tight ledger mismatch");
    need(b.accepted == 3 && b.queued == 2 && b.running == 1 && b.rejected == 0 &&
         p.accepted == 3 && p.queued == 1 && p.running == 2 && p.rejected == 0 &&
         buffered.row[2].started_at == 7 && parallel.row[2].started_at == 1 &&
         buffered.peak_busy == 1 && parallel.peak_busy == 2 &&
         buffered.peak_queued == 2 && parallel.peak_queued == 1,
         "buffer versus slot proof mismatch");
    if (negative == 242) {
        puts("REJECT queue-is-worker: increasing queue depth accepted the third job but left start at 7, not 1");
        return 242;
    }
    if (negative == 244) {
        puts("REJECT accepted-is-running: at tick 0, two accepted meant one queued and one running; third rejected");
        return 244;
    }
    puts("PASS capacity: tight accepted 2/rejected 1; extra queue or slot accepts all, third starts 7 versus 1");
    return 0;
}

static int head_case(bool negative)
{
    const struct job jobs[] = {
        {0, 5, specialist}, {1, 1, specialist}, {1, 1, general}
    };
    const enum kind slots[] = {specialist, general};
    struct result strict = run(jobs, 3, fixed_order, slots, 2, 2, strict_fifo);
    struct result bypass = run(jobs, 3, fixed_order, slots, 2, 2, first_eligible);
    need(strict.cut[1].queued == 2 && strict.cut[1].running == 1 &&
         strict.row[1].started_at == 5 && strict.row[2].started_at == 5 &&
         bypass.row[1].started_at == 5 && bypass.row[2].started_at == 1 &&
         strict.head_block_ticks == 4 && bypass.head_block_ticks == 0 &&
         strict.cut[strict.finish].completed == 3 && bypass.cut[bypass.finish].completed == 3,
         "head eligibility comparison mismatch");
    if (negative) {
        puts("REJECT idle-means-no-backlog: strict head left an eligible trailing job waiting beside an idle slot");
        return 243;
    }
    puts("PASS head-eligibility: strict head blocked four ticks; allowed bypass started general job at 1 instead of 5");
    return 0;
}

static int tick_case(void)
{
    const struct job jobs[] = {{0, 1, general}, {1, 1, general}};
    struct result r = run(jobs, 2, fixed_order, generic_slots, 1, 0, strict_fifo);
    need(r.row[0].finished_at == 1 && r.row[1].accepted_at == 1 &&
         r.row[1].started_at == 1 && r.row[1].finished_at == 2 &&
         r.cut[2].completed == 2 && r.cut[2].rejected == 0 && r.peak_queued == 0,
         "zero-buffer tick ordering mismatch");
    puts("PASS tick-boundary: completion freed the slot before the same-tick arrival, even with zero queue");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "ordering") == 0 || strcmp(mode, "--bad-order") == 0)
        return ordering(strcmp(mode, "ordering") != 0);
    if (strcmp(mode, "capacity") == 0)
        return capacities(0);
    if (strcmp(mode, "--bad-queue") == 0)
        return capacities(242);
    if (strcmp(mode, "--bad-admission") == 0)
        return capacities(244);
    if (strcmp(mode, "head-eligibility") == 0 || strcmp(mode, "--bad-idle") == 0)
        return head_case(strcmp(mode, "head-eligibility") != 0);
    if (strcmp(mode, "tick-boundary") == 0)
        return tick_case();
    return 64;
}
