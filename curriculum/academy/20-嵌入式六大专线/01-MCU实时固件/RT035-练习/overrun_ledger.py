from collections import deque
from itertools import product
import json
import sys
import unittest


def modulus_candidates(modulus, old, new, advance_max):
    if modulus <= 0 or not (0 <= old < modulus and 0 <= new < modulus) or advance_max < 0:
        raise ValueError("invalid cursor")
    return list(range((new - old) % modulus, advance_max + 1, modulus))


def analytical(capacity, batches):
    if capacity <= 0 or any(write < 0 or read < 0 for write, read in batches):
        raise ValueError("invalid input")
    cursor = 0
    producer = 0
    total = 0
    history = []
    for write, read in batches:
        producer += write
        oldest = max(0, producer - capacity)
        ready = max(cursor, oldest)
        lost = (cursor, ready)
        total += ready - cursor
        cursor = min(producer, ready + read)
        history.append(dict(head=producer, tail=cursor, lost=lost, consumed=(ready, cursor),
                            total_loss=total))
    return history


def by_item(capacity, batches):
    queue = deque()
    next_id = 0
    retired = 0
    loss = 0
    history = []
    for write, read in batches:
        start = retired
        for _ in range(write):
            if len(queue) == capacity:
                item = queue.popleft()
                if item != retired:
                    raise RuntimeError("unexpected queue order")
                retired += 1
                loss += 1
            queue.append(next_id)
            next_id += 1
        gap = start, retired
        read_start = retired
        for _ in range(read):
            if not queue:
                break
            item = queue.popleft()
            if item != retired:
                raise RuntimeError("unexpected queue order")
            retired += 1
        history.append(dict(head=next_id, tail=retired, lost=gap,
                            consumed=(read_start, retired), total_loss=loss))
    return history


def address_identity(capacity, block_id):
    if capacity <= 0 or block_id < 0:
        raise ValueError("invalid identity")
    epoch, offset = divmod(block_id, capacity)
    return offset, epoch


def report():
    return {
        "batch_report": analytical(4, [(3, 1), (4, 2), (7, 0), (0, 4), (0, 3)]),
        "ambiguous": modulus_candidates(8, 6, 2, 23),
        "bounded_unique": modulus_candidates(8, 6, 2, 7),
        "same_slot": [address_identity(4, g) for g in (1, 5, 9)],
    }


class Tests(unittest.TestCase):
    def test_examples(self):
        r = report()
        self.assertEqual([e["lost"] for e in r["batch_report"]],
                         [(0, 0), (1, 3), (5, 10), (10, 10), (14, 14)])
        self.assertEqual([e["total_loss"] for e in r["batch_report"]], [0, 2, 7, 7, 7])
        self.assertEqual(r["batch_report"][3]["consumed"], (10, 14))
        self.assertEqual(r["ambiguous"], [4, 12, 20])
        self.assertEqual(r["bounded_unique"], [4])
        self.assertEqual(r["same_slot"], [(1, 0), (1, 1), (1, 2)])

    def test_exhaustive(self):
        n = 0
        operations = tuple(product(range(5), range(4)))
        for capacity in range(1, 7):
            for batches in product(operations, repeat=3):
                got = analytical(capacity, batches)
                self.assertEqual(got, by_item(capacity, batches))
                self.assertTrue(all(0 <= x["head"] - x["tail"] <= capacity for x in got))
                n += 1
        self.assertEqual(n, 48000)

    def test_reject_and_ambiguity(self):
        for args in [(0, []), (4, [(-1, 2)]), (4, [(1, -2)])]:
            with self.assertRaises(ValueError):
                analytical(*args)
        for args in [(0, 0, 0, 0), (8, -1, 2, 2), (8, 1, 8, 1)]:
            with self.assertRaises(ValueError):
                modulus_candidates(*args)
        self.assertEqual(modulus_candidates(8, 6, 2, 3), [])
        self.assertEqual(modulus_candidates(8, 2, 2, 8), [0, 8])


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
