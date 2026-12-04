from itertools import product
import json
import sys
import unittest


def plan(capacity, head, tail, count, direction):
    if capacity <= 0 or min(head, tail, count) < 0 or direction not in ("read", "write"):
        raise ValueError("outside model")
    used = head - tail
    if not 0 <= used <= capacity:
        return dict(status="bad_snapshot")
    cursor = tail if direction == "read" else head
    limit = used if direction == "read" else capacity - used
    if count > limit:
        return dict(status="insufficient", limit=limit)
    offset = cursor % capacity
    first = min(count, capacity - offset)
    second = count - first
    spans = ([(offset, first)] if first else []) + ([(0, second)] if second else [])
    return dict(status="ok", limit=limit, spans=spans, after=cursor + count)


def independent(capacity, head, tail, count, direction):
    if head < tail or head > tail + capacity:
        return dict(status="bad_snapshot")
    if direction == "read":
        candidates = list(range(tail, head))
        cursor = tail
    else:
        candidates = list(range(head, tail + capacity))
        cursor = head
    if len(candidates) < count:
        return dict(status="insufficient", limit=len(candidates))
    addresses = [x % capacity for x in candidates[:count]]
    groups = []
    for address in addresses:
        if groups and groups[-1][0] + groups[-1][1] == address:
            groups[-1][1] += 1
        else:
            groups.append([address, 1])
    return dict(status="ok", limit=len(candidates),
                spans=[tuple(x) for x in groups], after=cursor + count)


def report():
    return {name: plan(*args) for name, args in {
        "tail_crossing": (8, 12, 6, 5, "read"),
        "write_crossing": (8, 14, 12, 5, "write"),
        "starts_at_zero": (8, 12, 8, 4, "read"),
        "exact_tail": (8, 12, 6, 2, "read"),
        "full_equal_index": (8, 14, 6, 8, "read"),
        "empty_equal_index": (8, 6, 6, 1, "read"),
        "not_a_queue_snapshot": (8, 17, 6, 1, "read"),
    }.items()}


class Tests(unittest.TestCase):
    def test_examples(self):
        r = report()
        self.assertEqual(r["tail_crossing"]["spans"], [(6, 2), (0, 3)])
        self.assertEqual(r["write_crossing"]["spans"], [(6, 2), (0, 3)])
        self.assertEqual(r["exact_tail"]["spans"], [(6, 2)])
        self.assertEqual(r["starts_at_zero"]["spans"], [(0, 4)])
        self.assertEqual(r["full_equal_index"]["spans"], [(6, 2), (0, 6)])
        self.assertEqual(r["empty_equal_index"], dict(status="insufficient", limit=0))
        self.assertEqual(r["not_a_queue_snapshot"], dict(status="bad_snapshot"))

    def test_grid(self):
        n = 0
        for cap, h, t, count, mode in product(
                range(1, 10), range(17), range(17), range(12), ("read", "write")):
            a = plan(cap, h, t, count, mode)
            self.assertEqual(a, independent(cap, h, t, count, mode))
            if a["status"] == "ok":
                self.assertLessEqual(len(a["spans"]), 2)
                self.assertEqual(sum(size for _, size in a["spans"]), count)
                occupied = {i % cap for i in range(t, h)}
                selected = {i for j, size in a["spans"] for i in range(j, j + size)}
                self.assertEqual(len(selected), count)
                if mode == "read":
                    self.assertTrue(selected <= occupied)
                else:
                    self.assertFalse(selected & occupied)
            n += 1
        self.assertEqual(n, 62424)

    def test_reject(self):
        for bad in [(0, 0, 0, 0, "write"), (8, 0, -1, 0, "read"), (8, 1, 0, 1, "peek")]:
            with self.assertRaises(ValueError):
                plan(*bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
