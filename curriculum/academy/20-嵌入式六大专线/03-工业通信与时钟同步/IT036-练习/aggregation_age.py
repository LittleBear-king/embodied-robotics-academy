"""Synthetic lengths and timestamps only; no bytestrings, devices, or external I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import product
from typing import Optional


CAPACITIES = tuple(range(9)) + (12, 16, 20, 24, 32, 48, 64)


@dataclass(frozen=True)
class Update:
    source: str
    epoch: str
    sequence: int
    sampled: Optional[tuple]
    ready: tuple
    deadline: int
    useful: int = 5

    @property
    def key(self):
        return self.source, self.epoch, self.sequence


@dataclass(frozen=True)
class Batch:
    members: tuple
    close: int


def interval(x):
    if (len(x) != 2 or any(type(v) is not int or v < 0 for v in x) or x[0] > x[1]):
        raise ValueError("invalid synthetic interval")
    return x


def capacity(request):
    if type(request) is not int or request < 0:
        raise ValueError("invalid synthetic capacity request")
    return next((n for n in CAPACITIES if n >= request), None)


def deadline_state(sampled, observed, limit):
    if sampled is None:
        return "unknown_source_time", None
    s0, s1 = interval(sampled)
    t0, t1 = interval(observed)
    if t0 < s1:
        return "unproved_causal_order", None
    age = t0 - s1, t1 - s0
    if age[1] <= limit:
        return "guaranteed_in_bound", age
    if age[0] > limit:
        return "definitely_old", age
    return "crosses_limit", age


def plan(updates, batches, admission=(0, 4), delivery=(5, 8)):
    admission, delivery = interval(admission), interval(delivery)
    by_key = {u.key: u for u in updates}
    if len(by_key) != len(updates):
        raise ValueError("duplicate update identity")
    for u in updates:
        interval(u.ready)
        if u.sampled is not None:
            interval(u.sampled)
        if any(type(n) is not int or n < 0 for n in (u.deadline, u.useful)):
            raise ValueError("incorrect count or age threshold")
    flattened = tuple(key for b in batches for key in b.members)
    if (not batches or len(flattened) != len(updates) or set(flattened) != set(by_key)
            or any(not b.members or type(b.close) is not int or b.close < 0 for b in batches)):
        return "batch_membership_invalid", ()
    if any(b.close > c.close for b, c in zip(batches, batches[1:])):
        return "close_order_invalid", ()
    for b in batches:
        for key in b.members:
            ready = by_key[key].ready
            if ready[0] > b.close:
                return "member_definitely_after_close", ()
            if ready[1] > b.close:
                return "member_readiness_at_close_unproved", ()
            sample = by_key[key].sampled
            if sample is not None and sample[1] > ready[0]:
                return "source_to_ready_order_unproved", ()
    last = (0, 0)
    results = []
    for b in batches:
        members = tuple(by_key[key] for key in b.members)
        useful = sum(x.useful for x in members)
        request = 2 + useful
        allocation = capacity(request)
        if allocation is None:
            return "no_single_capacity", ()
        service = 18 + 2 * allocation
        start = tuple(max(b.close + d, previous) for d, previous in zip(admission, last))
        last = tuple(t + service for t in start)
        observed = tuple(t + d for t, d in zip(last, delivery))
        ages = tuple((u.key, *deadline_state(u.sampled, observed, u.deadline))
                     for u in members)
        hold = tuple((b.close - u.ready[1], b.close - u.ready[0]) for u in members)
        results.append((useful, request, allocation, service, start, last, observed,
                        ages, hold))
    return "evaluated", tuple(results)


def summarize(result):
    state, rows = result
    if state != "evaluated":
        return None
    useful, request, offered, service = (sum(r[i] for r in rows) for i in range(4))
    ages = tuple(age[1] for r in rows for age in r[7])
    return (useful, request, offered, offered-request, service, Fraction(useful, offered),
            all(name == "guaranteed_in_bound" for name in ages))


def fixture():
    a = Update("a", "boot-x", 7, (0, 2), (9, 10), 100)
    b = Update("b", "boot-k", 7, (24, 26), (29, 31), 100)
    c = Update("c", "boot-r", 7, (50, 52), (57, 60), 80)
    solos = (Batch((a.key,), 10), Batch((b.key,), 31), Batch((c.key,), 60))
    split = (Batch((a.key, b.key), 31), Batch((c.key,), 60))
    together = (Batch((a.key, b.key, c.key), 60),)
    return (a, b, c), solos, split, together


def check():
    seq, solos, split, together = fixture()
    a, b, c = seq
    separate, pair, bundle = (plan(seq, x) for x in (solos, split, together))
    pass_ = "guaranteed_in_bound"
    checks = [
        (capacity(7), 7), (capacity(12), 12), (capacity(17), 20),
        (capacity(64), 64), (capacity(65), None),
        (summarize(plan((replace(a, deadline=70), b, c), solos))[-1], True),
        (summarize(plan((replace(a, deadline=70), b, c), split))[-1], False),
        (summarize(separate), (15, 21, 21, 0, 96, Fraction(5, 7), True)),
        (summarize(pair), (15, 19, 19, 0, 74, Fraction(15, 19), True)),
        (summarize(bundle), (15, 17, 20, 3, 58, Fraction(3, 4), False)),
        (tuple(r[6] for r in separate[1]), ((47, 54), (79, 86), (111, 118))),
        (tuple(r[6] for r in pair[1]), ((78, 85), (110, 117))),
        (bundle[1][0][6], (123, 130)),
        (tuple(r[7][0][2] for r in separate[1]), ((45, 54), (53, 62), (59, 68))),
        (pair[1][0][7], ((a.key, pass_, (76, 85)), (b.key, pass_, (52, 61)))),
        (pair[1][1][7], ((c.key, pass_, (58, 67)),)),
        (bundle[1][0][7], ((a.key, "definitely_old", (121, 130)),
                           (b.key, "crosses_limit", (97, 106)),
                           (c.key, pass_, (71, 80)))),
        (bundle[1][0][8], ((50, 51), (29, 31), (0, 3))),
        (plan(seq, (replace(together[0], close=59),))[0],
         "member_readiness_at_close_unproved"),
        (plan(seq, (replace(together[0], close=56),))[0],
         "member_definitely_after_close"),
        (plan(seq, (Batch((a.key, b.key), 60),))[0], "batch_membership_invalid"),
        (plan(seq, (Batch((a.key, a.key, c.key), 60),))[0], "batch_membership_invalid"),
        (plan(seq, (replace(solos[0], close=50),) + solos[1:])[0], "close_order_invalid"),
        (plan((replace(a, sampled=None), b, c), together)[1][0][7][0][1],
         "unknown_source_time"),
        (plan((replace(a, sampled=(0, 10)), b, c), together)[0],
         "source_to_ready_order_unproved"),
        (plan((replace(a, useful=60), b, c), together)[0], "no_single_capacity"),
        (deadline_state((10, 20), (15, 30), 20), ("unproved_causal_order", None)),
        (deadline_state((0, 0), (79, 80), 80), (pass_, (79, 80))),
        (deadline_state((0, 0), (80, 81), 80), ("crosses_limit", (80, 81))),
        (deadline_state((0, 0), (81, 82), 80), ("definitely_old", (81, 82))),
    ]
    for idx, (got, want) in enumerate(checks, 1):
        assert got == want, (idx, got, want)
    corners = 0
    for (d_a, d_b, d_c), (z_a, z_b, z_c) in product(product((0, 4), repeat=3),
                                                   product((5, 8), repeat=3)):
        end = 0
        for bch, d, z, row in zip(solos, (d_a, d_b, d_c), (z_a, z_b, z_c), separate[1]):
            end = max(end, bch.close + d) + row[3]
            assert row[6][0] <= end + z <= row[6][1]
        corners += 1
    print(f"PASS: {len(checks)} fixed checks and {corners} synthetic schedule corners")
    for name, result in (("separate", separate), ("pair", pair), ("bundle", bundle)):
        print(name, summarize(result))
        print(tuple((row[6], row[7]) for row in result[1]))


if __name__ == "__main__":
    check()
