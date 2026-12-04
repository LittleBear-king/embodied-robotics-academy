from collections import deque
from itertools import product
import json
import sys
import unittest


MODES = {"reset", "poll", "delayed"}


def validate(q, p, arrivals, mode):
    if not 0 < q <= p or mode not in MODES or any(n < 0 for n in arrivals):
        raise ValueError("outside model")


def book(q, p, arrivals, mode):
    validate(q, p, arrivals, mode)
    todo = deque()
    restore = {}
    balance = q if mode == "delayed" else 0
    trace = []
    rows = []
    for tick, incoming in enumerate(arrivals):
        todo.extend([tick] * incoming)
        minted = 0
        expired = 0
        if mode == "delayed":
            minted = restore.pop(tick, 0)
            balance += minted
        elif tick % p == 0:
            expired, balance = balance, 0
            minted = q if mode == "reset" or todo else 0
            balance += minted
        served = None
        if todo and balance:
            served = todo.popleft()
            balance -= 1
            if mode == "delayed":
                restore[tick + p] = restore.get(tick + p, 0) + 1
        trace.append(served)
        rows.append((incoming, minted, expired, balance, len(todo), sum(restore.values())))
    return trace, rows


def reference(q, p, arrivals, mode):
    validate(q, p, arrivals, mode)
    releases = [t for t, n in enumerate(arrivals) for _ in range(n)]
    owners = []
    grant = 0
    for t in range(len(arrivals)):
        first = t - t % p
        pending = len(owners) < len(releases) and releases[len(owners)] <= t
        if mode == "delayed":
            free = sum(past > t - p for past in owners) < q
        else:
            if first == t:
                grant = q if mode == "reset" or pending else 0
            free = len([past for past in owners if past >= first]) < grant
        if free and pending:
            owners.append(t)
    return {t: releases[i] for i, t in enumerate(owners)}


def report():
    arrivals = [0] * 13
    arrivals[3] = 4
    result = {}
    for mode in sorted(MODES):
        trace, rows = book(2, 5, arrivals, mode)
        slots = [i for i, owner in enumerate(trace) if owner is not None]
        result[mode] = dict(slots=slots, response=[i + 1 - trace[i] for i in slots],
                            peak=max(sum(t <= j < t + 5 for j in slots)
                                     for t in range(len(trace))), rows=rows)
    return result


class Tests(unittest.TestCase):
    def test_examples(self):
        r = report()
        self.assertEqual(r["reset"]["slots"], [3, 4, 5, 6])
        self.assertEqual(r["poll"]["slots"], [5, 6, 10, 11])
        self.assertEqual(r["delayed"]["slots"], [3, 4, 8, 9])
        self.assertEqual([r[m]["peak"] for m in ("reset", "poll", "delayed")], [4, 2, 2])
        self.assertEqual(book(1, 3, [2, 0, 0, 0], "poll")[0], [0, None, None, 0])

    def test_grid(self):
        count = 0
        for p in range(1, 5):
            for q in range(1, p + 1):
                for arrivals in product(range(3), repeat=5):
                    for mode in MODES:
                        trace, rows = book(q, p, arrivals, mode)
                        self.assertEqual({t: a for t, a in enumerate(trace) if a is not None},
                                         reference(q, p, arrivals, mode))
                        consumed = 0
                        b = q if mode == "delayed" else 0
                        for t, (inc, new, expire, after, queued, future) in enumerate(rows):
                            used = int(trace[t] is not None)
                            consumed += used
                            self.assertEqual(after, b - expire + new - used)
                            self.assertEqual(queued, sum(arrivals[:t+1]) - consumed)
                            self.assertTrue(0 <= after <= q)
                            if mode == "delayed":
                                self.assertEqual(after + future, q)
                            b = after
                        count += 1
        self.assertEqual(count, 7290)

    def test_reject(self):
        for inp in [(0, 3, [], "poll"), (3, 2, [], "poll"),
                    (1, 3, [-1], "delayed"), (1, 2, [], "typo")]:
            with self.assertRaises(ValueError):
                book(*inp)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
