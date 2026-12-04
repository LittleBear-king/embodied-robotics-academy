from itertools import product
import json
import sys
import unittest


def bounds(period, observations):
    if period <= 0 or any(j < 0 or work < 0 for j, work in observations):
        raise ValueError("outside classroom model")
    out = []
    for k, (jitter, work) in enumerate(observations):
        start = k * period
        complete = start + period
        visible = complete + jitter
        returned = visible + work
        next_start = start + 2 * period
        out.append(dict(half="A" if k % 2 == 0 else "B", epoch=k // 2 + 1,
                        marker="half" if k % 2 == 0 else "full",
                        start=start, complete=complete, visible=visible,
                        returned=returned, next_start=next_start,
                        slack=next_start - returned))
    return out


def race(period, observations, reclaim_first=True):
    if period <= 0 or any(j < 0 or work < 0 for j, work in observations):
        raise ValueError("outside classroom model")
    duration = len(observations)
    wakeups = {}
    outstanding = (set(), set())
    marked = []
    for index, (jitter, work) in enumerate(observations):
        when = (index + 1) * period + jitter + work
        wakeups.setdefault(when, []).append(index)
    # Explicitly make two additional claims to check the last supplied A and B.
    for t in range((duration + 1) * period + 1):
        if reclaim_first:
            for i in wakeups.get(t, ()):
                outstanding[i % 2].discard(i)
        if t % period == 0:
            index = t // period
            prior = outstanding[index % 2]
            if index >= 2 and index - 2 in prior:
                marked.append(index - 2)
            if index < duration:
                prior.add(index)
        if not reclaim_first:
            for i in wakeups.get(t, ()):
                outstanding[i % 2].discard(i)
    return marked


def report():
    period = 4
    items = [(1, 2), (1, 3), (2, 3), (0, 1)]
    return dict(period=period, rows=bounds(period, items),
                collisions=race(period, items),
                strict_equal_collisions=race(period, items, False))


class Tests(unittest.TestCase):
    def test_examples(self):
        r = report()
        self.assertEqual([row["slack"] for row in r["rows"]], [1, 0, -1, 3])
        self.assertEqual([row["marker"] for row in r["rows"]],
                         ["half", "full", "half", "full"])
        self.assertEqual(r["collisions"], [2])
        self.assertEqual(r["strict_equal_collisions"], [1, 2])
        self.assertEqual(race(2, [(0, 0)]), [])

    def test_grid(self):
        n = 0
        pair = tuple(product(range(3), range(4)))
        for period in range(1, 5):
            for items in product(pair, repeat=3):
                rows = bounds(period, items)
                self.assertEqual(race(period, items),
                                 [i for i, row in enumerate(rows) if row["slack"] < 0])
                self.assertEqual(race(period, items, False),
                                 [i for i, row in enumerate(rows) if row["slack"] <= 0])
                n += 1
        self.assertEqual(n, 6912)

    def test_reject(self):
        for p, rows in [(0, []), (4, [(-1, 2)]), (4, [(1, -2)])]:
            for fn in (bounds, race):
                with self.assertRaises(ValueError):
                    fn(p, rows)
        self.assertEqual(bounds(4, []), [])
        self.assertEqual(race(4, []), [])


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
