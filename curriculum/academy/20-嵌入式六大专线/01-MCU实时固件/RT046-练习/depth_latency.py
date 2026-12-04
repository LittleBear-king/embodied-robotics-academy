from collections import deque
from itertools import product
import json
import sys
import unittest


def validate(capacity, jobs, gates):
    if capacity < 0 or len({name for name, _, _ in jobs}) != len(jobs):
        raise ValueError("invalid capacity or identity")
    if any(not 0 <= start < len(gates) or deadline < start for _, start, deadline in jobs):
        raise ValueError("out of scope")


def classify(jobs, finish, rejected, horizon):
    rejects = set(rejected)
    out = {}
    for name, start, deadline in jobs:
        if name in rejects:
            out[name] = "rejected"
        elif name in finish:
            out[name] = "on_time" if finish[name] <= deadline else "late_complete"
        else:
            out[name] = "incomplete_at_deadline" if deadline <= horizon else "pending"
    return out


def flow(capacity, jobs, gates):
    validate(capacity, jobs, gates)
    q = deque()
    depth = []
    finish, rejected = {}, []
    for t, open_ in enumerate(gates):
        for ident, release, _ in jobs:
            if release == t:
                if len(q) < capacity:
                    q.append(ident)
                else:
                    rejected.append(ident)
        depth.append(len(q))
        if q and open_:
            finish[q.popleft()] = t+1
    return dict(pre=depth, finish=finish, rejected=rejected,
                verdict=classify(jobs, finish, rejected, len(gates)))


def assign(capacity, jobs, gates):
    validate(capacity, jobs, gates)
    occupied = {}
    accepted = {}
    rejected = []
    finish = {}
    for name, start, deadline in sorted(jobs, key=lambda job: job[1]):
        before = sum(ready <= start < end for ready, end in accepted.values())
        if before == capacity:
            rejected.append(name)
            continue
        end = next((t+1 for t in range(start, len(gates))
                    if t not in occupied and gates[t]), None)
        if end is not None:
            occupied[end-1] = name
            finish[name] = end
        accepted[name] = (start, end if end is not None else len(gates)+1)
    depth = [sum(ready <= t < end for ready, end in accepted.values())
             for t in range(len(gates))]
    return dict(pre=depth, finish=finish, rejected=rejected,
                verdict=classify(jobs, finish, rejected, len(gates)))


def report():
    return {
        "full_on_time": flow(3, [("a", 0, 1), ("b", 0, 2), ("c", 0, 3)], [1, 1, 1]),
        "not_full_late": flow(3, [("a", 0, 2)], [0, 0, 0, 1]),
        "split_outcomes": flow(2, [("a", 0, 1), ("b", 0, 5), ("c", 0, 1)], [0, 0]),
        "same_peak_slow": flow(3, [("a", 0, 1), ("b", 0, 2), ("c", 0, 3)],
                               [1, 0, 0, 1, 1]),
    }


class Tests(unittest.TestCase):
    def test_examples(self):
        r = report()
        self.assertEqual(r["full_on_time"]["pre"], [3, 2, 1])
        self.assertEqual(r["full_on_time"]["finish"], {"a": 1, "b": 2, "c": 3})
        self.assertEqual(r["not_full_late"]["verdict"], {"a": "late_complete"})
        self.assertEqual(r["split_outcomes"]["verdict"], {
                         "a": "incomplete_at_deadline", "b": "pending", "c": "rejected"})
        self.assertEqual(r["same_peak_slow"]["finish"], {"a": 1, "b": 4, "c": 5})
        self.assertEqual(max(r["same_peak_slow"]["pre"]), 3)

    def test_grid(self):
        n = 0
        for capacity, counts, gates in product(range(4), product(range(3), repeat=4),
                                               product((0, 1), repeat=4)):
            jobs = [(str(t) + ":" + str(i), t, t+2)
                    for t, amount in enumerate(counts) for i in range(amount)]
            self.assertEqual(flow(capacity, jobs, gates), assign(capacity, jobs, gates))
            n += 1
        self.assertEqual(n, 5184)

    def test_bad_scope(self):
        for bad in [(-1, [], []), (1, [("a", 0, 1), ("a", 0, 2)], [1]),
                    (1, [("a", 2, 1)], [1, 1, 1]), (1, [("a", 1, 1)], [1])]:
            with self.assertRaises(ValueError):
                flow(*bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
