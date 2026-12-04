#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SLOTS = 2, OWNERS = 2, MAX_ID = 7, MAX_UNITS = 8 };
enum record_state { EMPTY, PENDING, COMMITTED };
enum status {
    RESERVED, APPLIED, DUPLICATE, IN_PROGRESS, CONFLICT,
    WRONG_EPOCH, EXPIRED, FULL, UNCONFIRMED, INVALID
};
enum visibility { NORMAL, LOST_BEFORE_ADMISSION, LOST_AFTER_COMMIT };

struct request { unsigned owner, id, units, epoch; };
struct entry {
    enum record_state state;
    unsigned owner, id, units, receipt;
};
struct ledger {
    struct entry rows[SLOTS];
    unsigned epoch, epoch_end, now, effects, units[OWNERS];
};
struct answer { enum status status; size_t slot; unsigned receipt; };

static void require(bool ok, const char *what)
{
    if (!ok) {
        fprintf(stderr, "ERROR %s\n", what);
        exit(EXIT_FAILURE);
    }
}

static struct answer answer(enum status status, size_t slot, unsigned receipt)
{
    return (struct answer){ status, slot, receipt };
}

static void invariant(const struct ledger *s)
{
    unsigned count = 0, totals[OWNERS] = { 0 };
    for (size_t i = 0; i < SLOTS; ++i) {
        const struct entry *a = &s->rows[i];
        if (a->state == EMPTY)
            continue;
        require(a->owner < OWNERS && a->id != 0 && a->id <= MAX_ID &&
                a->units != 0 && a->units <= MAX_UNITS, "small fixture entry range");
        for (size_t k = 0; k < i; ++k) {
            const struct entry *b = &s->rows[k];
            require(b->state == EMPTY || a->owner != b->owner || a->id != b->id,
                    "at most one record per business identity");
            if (a->receipt != 0 && b->receipt != 0)
                require(a->receipt != b->receipt, "different effects have distinct receipts");
        }
        if (a->state == COMMITTED) {
            ++count;
            totals[a->owner] += a->units;
            require(a->receipt != 0 && a->receipt <= s->effects, "stored committed receipt");
        } else {
            require(a->state == PENDING && a->receipt == 0, "pending has no receipt");
        }
    }
    require(count == s->effects && totals[0] == s->units[0] && totals[1] == s->units[1],
            "record count and side-effect ledger agree");
}

static struct ledger start(void)
{
    struct ledger s = { .epoch = 1, .epoch_end = 20, .now = 10 };
    invariant(&s);
    return s;
}

static void time_at(struct ledger *s, unsigned when)
{
    require(when >= s->now, "fixture time never moves backwards");
    s->now = when;
}

static void rollover(struct ledger *s, unsigned epoch, unsigned new_end)
{
    require(s->now >= s->epoch_end && epoch > s->epoch && new_end > s->now,
            "explicit synthetic epoch handoff");
    for (size_t k = 0; k < SLOTS; ++k)
        require(s->rows[k].state != PENDING, "model does not abandon a pending owner");
    s->epoch = epoch;
    s->epoch_end = new_end;
    invariant(s);
}

static struct answer reserve(struct ledger *s, struct request q)
{
    if (q.owner >= OWNERS || q.id == 0 || q.id > MAX_ID || q.units == 0 || q.units > MAX_UNITS)
        return answer(INVALID, SLOTS, 0);
    if (q.epoch != s->epoch)
        return answer(WRONG_EPOCH, SLOTS, 0);
    if (s->now >= s->epoch_end)
        return answer(EXPIRED, SLOTS, 0);
    size_t vacant = SLOTS;
    for (size_t k = 0; k < SLOTS; ++k) {
        const struct entry *row = &s->rows[k];
        if (row->state == EMPTY) {
            if (vacant == SLOTS)
                vacant = k;
            continue;
        }
        if (row->owner == q.owner && row->id == q.id) {
            if (row->units != q.units)
                return answer(CONFLICT, SLOTS, 0);
            if (row->state == PENDING)
                return answer(IN_PROGRESS, SLOTS, 0);
            return answer(DUPLICATE, SLOTS, row->receipt);
        }
    }
    if (vacant == SLOTS)
        return answer(FULL, SLOTS, 0);
    s->rows[vacant] = (struct entry){ PENDING, q.owner, q.id, q.units, 0 };
    invariant(s);
    return answer(RESERVED, vacant, 0);
}

static unsigned commit(struct ledger *s, size_t slot, struct request q)
{
    require(slot < SLOTS, "valid reservation slot");
    const struct entry *reserved = &s->rows[slot];
    require(reserved->state == PENDING && reserved->owner == q.owner &&
            reserved->id == q.id && reserved->units == q.units, "commit only a matching reservation");
    /* One teaching transition. This assignment is not crash-safe or concurrent storage. */
    struct ledger next = *s;
    next.rows[slot].receipt = next.effects + 1;
    next.rows[slot].state = COMMITTED;
    ++next.effects;
    next.units[q.owner] += q.units;
    invariant(&next);
    *s = next;
    return s->rows[slot].receipt;
}

static struct answer submit(struct ledger *s, struct request q, enum visibility fault)
{
    if (fault == LOST_BEFORE_ADMISSION)
        return answer(UNCONFIRMED, SLOTS, 0);
    struct answer a = reserve(s, q);
    if (a.status != RESERVED)
        return a;
    unsigned receipt = commit(s, a.slot, q);
    if (fault == LOST_AFTER_COMMIT)
        return answer(UNCONFIRMED, SLOTS, 0);
    return answer(APPLIED, SLOTS, receipt);
}

static int lost_receipt(void)
{
    struct ledger s = start();
    const struct request q = { 0, 1, 3, 1 };
    struct answer first = submit(&s, q, LOST_AFTER_COMMIT);
    require(first.status == UNCONFIRMED && first.receipt == 0 &&
            s.effects == 1 && s.units[0] == 3, "one internally committed effect, no external receipt");
    time_at(&s, 12);
    struct answer again = submit(&s, q, NORMAL);
    require(again.status == DUPLICATE && again.receipt == 1 &&
            s.effects == 1 && s.units[0] == 3, "old stable receipt and no second effect");
    puts("PASS missing receipt: retry returns receipt 1; effect applied once");
    return 0;
}

static int before_admit(void)
{
    struct ledger s = start();
    const struct request q = { 0, 1, 3, 1 };
    struct answer first = submit(&s, q, LOST_BEFORE_ADMISSION);
    require(first.status == UNCONFIRMED && first.receipt == 0 &&
            s.effects == 0 && s.rows[0].state == EMPTY, "no prior right to execute");
    time_at(&s, 12);
    struct answer later = submit(&s, q, NORMAL);
    require(later.status == APPLIED && later.receipt == 1 &&
            s.effects == 1 && s.units[0] == 3, "one fresh effect behind same caller observation");
    puts("PASS before admission: no earlier effect; retry commits once");
    return 0;
}

static int session_rollover(void)
{
    struct ledger s = start();
    const struct request old = { 0, 1, 3, 1 };
    struct answer first = submit(&s, old, NORMAL);
    require(first.status == APPLIED && first.receipt == 1, "original business commit");
    time_at(&s, 21);
    rollover(&s, 2, 40);
    struct answer refused = submit(&s, old, NORMAL);
    require(refused.status == WRONG_EPOCH && refused.receipt == 0, "old envelope not admitted");
    const struct request current = { 0, 1, 3, 2 };  /* Prevalidated in this fictional model. */
    struct answer found = submit(&s, current, NORMAL);
    require(found.status == DUPLICATE && found.receipt == first.receipt &&
            s.effects == 1 && s.units[0] == 3, "new session does not erase old business identity");
    puts("PASS epoch rollover: old envelope refused; original business result retained");
    return 0;
}

static int scope(void)
{
    struct ledger s = start();
    const struct request a = { 0, 1, 3, 1 }, b = { 1, 1, 3, 1 };
    struct answer ra = submit(&s, a, NORMAL);
    struct answer rb = submit(&s, b, NORMAL);
    require(ra.status == APPLIED && rb.status == APPLIED && ra.receipt == 1 && rb.receipt == 2 &&
            s.units[0] == 3 && s.units[1] == 3, "the same short identifier belongs to separate owners");
    struct answer known = submit(&s, a, NORMAL);
    require(known.status == DUPLICATE && known.receipt == ra.receipt && s.effects == 2,
            "only the matching scoped business result was returned");
    puts("PASS scope: same identifier, two independent owner ledgers");
    return 0;
}

static int conflict(void)
{
    struct ledger s = start();
    const struct request original = { 0, 1, 3, 1 }, changed = { 0, 1, 4, 1 };
    require(submit(&s, original, NORMAL).status == APPLIED, "begin with established original");
    struct answer result = submit(&s, changed, NORMAL);
    require(result.status == CONFLICT && result.receipt == 0 && s.effects == 1 &&
            s.units[0] == 3 && s.rows[0].receipt == 1, "changed payload never borrows the old receipt");
    puts("REJECT key collision: changed content, effect unchanged");
    return 241;
}

static int inflight(void)
{
    struct ledger s = start();
    const struct request q = { 0, 1, 3, 1 };
    struct answer first = reserve(&s, q);
    require(first.status == RESERVED && first.slot < SLOTS && s.effects == 0, "one owner of pending work");
    struct answer other = submit(&s, q, NORMAL);
    require(other.status == IN_PROGRESS && other.receipt == 0 &&
            s.effects == 0 && s.rows[1].state == EMPTY, "no second reservation or premature receipt");
    require(commit(&s, first.slot, q) == 1, "finish original work");
    struct answer after = submit(&s, q, NORMAL);
    require(after.status == DUPLICATE && after.receipt == 1 && s.effects == 1 && s.units[0] == 3,
            "later attempt sees exactly one committed effect");
    puts("REJECT duplicate while pending: one reservation, one commit");
    return 242;
}

static int expired(void)
{
    struct ledger s = start();
    const struct request q = { 0, 1, 3, 1 }, unseen = { 0, 2, 4, 1 };
    require(submit(&s, q, NORMAL).status == APPLIED, "cached result before expiration");
    time_at(&s, 20);
    struct answer former = submit(&s, q, NORMAL);
    struct answer novel = submit(&s, unseen, NORMAL);
    require(former.status == EXPIRED && novel.status == EXPIRED &&
            former.receipt == 0 && novel.receipt == 0 && s.effects == 1 &&
            s.units[0] == 3 && s.rows[1].state == EMPTY, "deadline gate before new or duplicate claims");
    puts("REJECT expired envelope: exact deadline blocks even a cached key");
    return 243;
}

static int full(void)
{
    struct ledger s = start();
    const struct request a = { 0, 1, 3, 1 }, b = { 0, 2, 2, 1 }, c = { 0, 3, 1, 1 };
    require(submit(&s, a, NORMAL).receipt == 1 && submit(&s, b, NORMAL).receipt == 2, "fill two owned slots");
    struct answer new_key = submit(&s, c, NORMAL);
    struct answer old_key = submit(&s, a, NORMAL);
    require(new_key.status == FULL && new_key.receipt == 0 &&
            old_key.status == DUPLICATE && old_key.receipt == 1 &&
            s.effects == 2 && s.units[0] == 5, "keep both records, never evict to admit new work");
    puts("REJECT full ledger: no eviction; current receipt still retrievable");
    return 244;
}

static int fresh_id(void)
{
    struct ledger s = start();
    const struct request first = { 0, 1, 3, 1 }, different = { 0, 2, 3, 1 };
    require(submit(&s, first, LOST_AFTER_COMMIT).status == UNCONFIRMED, "first result unobserved");
    struct answer another = submit(&s, different, NORMAL);
    require(another.status == APPLIED && another.receipt == 2 &&
            s.effects == 2 && s.units[0] == 6, "new identity creates independent modeled intent");
    puts("REJECT retry with new identity: model counted two distinct intents");
    return 245;
}

enum retry_gate { TRY, OUT_OF_ATTEMPTS, OUT_OF_TIME };
struct budget { unsigned end, attempts, cap; };

static enum retry_gate permit(struct budget *b, unsigned when)
{
    if (when >= b->end)
        return OUT_OF_TIME;
    if (b->attempts >= b->cap)
        return OUT_OF_ATTEMPTS;
    ++b->attempts;
    return TRY;
}

static int retry_budget(void)
{
    struct budget b = { 110, 0, 3 };
    require(permit(&b, 100) == TRY && permit(&b, 104) == TRY &&
            permit(&b, 109) == TRY, "three fixed planned attempts");
    require(permit(&b, 109) == OUT_OF_ATTEMPTS && b.attempts == 3,
            "remaining time does not remove quota");
    struct budget other = { 110, 1, 3 };
    require(permit(&other, 110) == OUT_OF_TIME && other.attempts == 1,
            "remaining attempts do not extend exclusive deadline");
    puts("REJECT unbounded retry: attempt quota and original deadline both enforced");
    return 246;
}

int main(int argc, char **argv)
{
    static const struct { const char *mode; int (*run)(void); } cases[] = {
        { "--lost-receipt", lost_receipt }, { "--before-admit", before_admit },
        { "--rollover", session_rollover }, { "--scope", scope }, { "--conflict", conflict },
        { "--inflight", inflight }, { "--expired", expired }, { "--full", full },
        { "--fresh-id", fresh_id }, { "--retry-budget", retry_budget }
    };
    require(argc == 2, "one fixed case; there are no target, credential, or payload arguments");
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i)
        if (strcmp(argv[1], cases[i].mode) == 0)
            return cases[i].run();
    require(false, "unknown fixed case");
    return EXIT_FAILURE;
}
