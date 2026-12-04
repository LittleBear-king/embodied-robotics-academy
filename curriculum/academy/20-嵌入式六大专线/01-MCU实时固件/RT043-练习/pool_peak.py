from itertools import product
from collections import defaultdict
import json
import sys
import unittest


def verify(rows):
    if len(rows) != len({name for name, _, _, _ in rows}):
        raise ValueError("duplicate identity")
    if any(start < 0 or start >= end for _, _, start, end in rows):
        raise ValueError("invalid lifetime")


def sweep(rows, acquire_first=False):
    verify(rows)
    opens, closes = defaultdict(set), defaultdict(set)
    for name, family, start, end in rows:
        opens[start].add((name, family))
        closes[end].add((name, family))
    live = set()
    samples = []
    for t in sorted(set(opens) | set(closes)):
        if acquire_first:
            live.update(opens[t])
            samples.append((t, tuple(sorted(live))))
            live.difference_update(closes[t])
        else:
            live.difference_update(closes[t])
            live.update(opens[t])
            samples.append((t, tuple(sorted(live))))
    return samples


def direct(rows, acquire_first=False):
    verify(rows)
    points = sorted({when for _, _, start, end in rows for when in (start, end)})
    return [
        (t, tuple(sorted((name, family) for name, family, start, end in rows
                         if start <= t and (t <= end if acquire_first else t < end))))
        for t in points
    ]


def summary(trace):
    families = sorted({family for _, live in trace for _, family in live})
    return dict(shared=max((len(live) for _, live in trace), default=0),
                separate={family: max(sum(x == family for _, x in live) for _, live in trace)
                          for family in families},
                witness=[t for t, live in trace
                         if len(live) == max((len(x) for _, x in trace), default=0)])


def bytes_required(slots, usable, alignment):
    if slots < 0 or usable <= 0 or alignment <= 0:
        raise ValueError("invalid size")
    stride = ((usable + alignment - 1) // alignment) * alignment
    return stride * slots


def report():
    rows = [("a", "A", 0, 3), ("b", "A", 1, 3),
            ("c", "B", 3, 7), ("d", "B", 3, 5), ("e", "B", 4, 6)]
    return {mode: dict(summary=summary(sweep(rows, first)), trace=sweep(rows, first))
            for mode, first in (("release_first", False), ("acquire_first", True))}


class Tests(unittest.TestCase):
    def test_fixed(self):
        r = report()
        self.assertEqual(r["release_first"]["summary"],
                         dict(shared=3, separate={"A": 2, "B": 3}, witness=[4]))
        self.assertEqual(r["acquire_first"]["summary"],
                         dict(shared=4, separate={"A": 2, "B": 3}, witness=[3]))
        self.assertEqual(bytes_required(3, 26, 8), 96)
        self.assertEqual(bytes_required(5, 26, 8), 160)

    def test_grid(self):
        ranges = [(a, b) for a in range(5) for b in range(a+1, 5)]
        n = 0
        for a, b, c, first in product(ranges, ranges, ranges, (False, True)):
            rows = [("a", "A", *a), ("b", "B", *b), ("c", "A", *c)]
            self.assertEqual(sweep(rows, first), direct(rows, first))
            n += 1
        self.assertEqual(n, 2000)

    def test_negative(self):
        for bad in [[("a", "A", 0, 0)], [("a", "B", -1, 2)],
                    [("a", "A", 0, 2), ("a", "B", 0, 1)]]:
            with self.assertRaises(ValueError):
                sweep(bad)
        self.assertEqual(sweep([]), [])
        self.assertEqual(summary([]), dict(shared=0, separate={}, witness=[]))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
