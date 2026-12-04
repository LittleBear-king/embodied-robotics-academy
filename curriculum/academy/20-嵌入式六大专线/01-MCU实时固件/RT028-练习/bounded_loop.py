from collections import deque
from itertools import product
import json
import sys
import unittest


def simulate(arrivals, queue_capacity, cap, fixed=3, deadline=5):
    if min(queue_capacity, cap, fixed, deadline) < 0 or any(n < 0 for n in arrivals):
        raise ValueError("negative input")
    waiting = deque()
    rows = []
    for k, offered in enumerate(arrivals):
        incoming = [(k, i) for i in range(offered)]
        admit = min(offered, queue_capacity - len(waiting))
        waiting.extend(incoming[:admit])
        before = len(waiting)
        served = [waiting.popleft() for _ in range(min(before, cap))]
        rows.append(dict(admit=incoming[:admit], reject=incoming[admit:],
                         pre=before, served=served, post=len(waiting),
                         done=fixed + len(served), late=fixed + len(served) > deadline))
    return rows, list(waiting)


def recurrence(arrivals, queue_capacity, cap):
    n = 0
    out = []
    for a in arrivals:
        overflow = max(0, n + a - queue_capacity)
        peak = n + a - overflow
        n = max(0, peak - cap)
        out.append((overflow, peak, n))
    return out


def infinite_backlog(arrivals, cap):
    return [max([0] + [sum(arrivals[j:k + 1]) - cap * (k - j + 1)
                       for j in range(k + 1)]) for k in range(len(arrivals))]


def report():
    a = [5, 0, 2, 0, 0]
    configs = {"drain": (10, 10), "cap": (10, 2), "finite": (3, 2)}
    return {name: simulate(a, k, g) for name, (k, g) in configs.items()}


class Tests(unittest.TestCase):
    def test_cases(self):
        r = report()
        for name, finished, drops, peak, tail in [
            ("drain", [8, 3, 5, 3, 3], 0, 5, []),
            ("cap", [5, 5, 5, 4, 3], 0, 5, []),
            ("finite", [5, 4, 5, 3, 3], 2, 3, []),
        ]:
            rows, waiting = r[name]
            self.assertEqual([x["done"] for x in rows], finished)
            self.assertEqual(sum(len(x["reject"]) for x in rows), drops)
            self.assertEqual(max(x["pre"] for x in rows), peak)
            self.assertEqual(waiting, tail)
        self.assertEqual(r["finite"][0][0]["reject"], [(0, 3), (0, 4)])
        self.assertEqual(simulate([3], 0, 2)[0][0]["served"], [])
        self.assertEqual(simulate([3], 3, 0)[1], [(0, 0), (0, 1), (0, 2)])

    def test_grid(self):
        cases = 0
        for a in product(range(4), repeat=4):
            for k, g in product(range(5), range(4)):
                rows, queued = simulate(a, k, g)
                ref = recurrence(a, k, g)
                self.assertEqual([(len(x["reject"]), x["pre"], x["post"]) for x in rows], ref)
                all_accepted = [i for x in rows for i in x["admit"]]
                all_served = [i for x in rows for i in x["served"]]
                all_rejected = [i for x in rows for i in x["reject"]]
                self.assertEqual(all_served + queued, all_accepted)
                self.assertEqual(sorted(all_accepted + all_rejected),
                                 [(tick, i) for tick, n in enumerate(a) for i in range(n)])
                # Unlimited storage is simulated by a queue large enough for every arrival.
                wide, _ = simulate(a, sum(a), g)
                self.assertEqual([x["post"] for x in wide], infinite_backlog(a, g))
                cases += 1
        self.assertEqual(cases, 5120)

    def test_reject(self):
        for args in [([1], -1, 1), ([1], 0, -1), ([-1], 1, 1), ([1], 1, 1, -1)]:
            with self.assertRaises(ValueError):
                simulate(*args)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
