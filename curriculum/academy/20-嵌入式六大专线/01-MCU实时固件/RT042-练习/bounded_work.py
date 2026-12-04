from itertools import product
import json
import sys
import unittest


def heavy(n, base, item):
    if not 1 <= n <= 128 or min(base, item) < 0:
        raise ValueError("outside synthetic domain")
    path = [n]
    while path[-1] > 1:
        path.append((path[-1] + 1) // 2)
    return dict(path=path, depth=len(path), bytes=sum(base + item*k for k in path))


def enumerate_paths(n, base, item):
    frontier = [(n, (), 0)]
    depth = 0
    max_used = 0
    while frontier:
        current, parent, spent = frontier.pop()
        path = parent + (current,)
        spent += base + current * item
        depth = max(depth, len(path))
        max_used = max(max_used, spent)
        if current > 1:
            smaller = current // 2
            frontier.append((smaller, path, spent))
            frontier.append((current-smaller, path, spent))
    return depth, max_used


def bounded_indices(n, input_capacity, pending_capacity, scratch):
    if not (0 < n <= input_capacity <= 128):
        return dict(status="length_reject", leaves=[], peak_pending=0)
    if pending_capacity < heavy(n, 0, 0)["depth"] or scratch < 1:
        return dict(status="resource_reject", leaves=[], peak_pending=0)
    pending = [(0, n)]
    used = 1
    leaves = []
    while pending:
        start, end = pending.pop()
        if end-start == 1:
            leaves.append(start)
            continue
        cut = (start + end) // 2
        pending.extend(((cut, end), (start, cut)))
        used = max(used, len(pending))
    return dict(status="ok", leaves=leaves, peak_pending=used)


def report():
    return {
        "held_parent_scratch": heavy(9, 8, 2),
        "fixed_slots": bounded_indices(9, 16, 5, 1),
        "insufficient_slots": bounded_indices(9, 16, 4, 1),
        "no_scratch": bounded_indices(9, 16, 5, 0),
        "too_long": bounded_indices(17, 16, 6, 1),
    }


class Tests(unittest.TestCase):
    def test_examples(self):
        r = report()
        self.assertEqual(r["held_parent_scratch"], dict(path=[9, 5, 3, 2, 1],
                         depth=5, bytes=80))
        self.assertEqual(r["fixed_slots"]["leaves"], list(range(9)))
        self.assertLessEqual(r["fixed_slots"]["peak_pending"], 5)
        self.assertEqual(r["insufficient_slots"]["leaves"], [])
        self.assertEqual(r["too_long"]["status"], "length_reject")
        self.assertEqual(r["no_scratch"]["status"], "resource_reject")

    def test_grid(self):
        n = 0
        for size, base, item in product(range(1, 129), range(4), range(4)):
            a = heavy(size, base, item)
            self.assertEqual((a["depth"], a["bytes"]), enumerate_paths(size, base, item))
            result = bounded_indices(size, 128, a["depth"], 1)
            self.assertEqual(result["leaves"], list(range(size)))
            self.assertLessEqual(result["peak_pending"], a["depth"])
            n += 1
        self.assertEqual(n, 2048)

    def test_invalid(self):
        for args in [(0, 8, 2), (129, 8, 2), (1, -1, 0)]:
            with self.assertRaises(ValueError):
                heavy(*args)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
