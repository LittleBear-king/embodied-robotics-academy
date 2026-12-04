from itertools import combinations, permutations
import unittest

from model import evaluate, load

D = load()
ID, CHANNELS, EVENTS = (D[x] for x in ("identity", "channels", "events"))
A = [row for row in EVENTS if row[0] == "a"]

def q(events=EVENTS, end=30, key=ID, attempt="a", channels=CHANNELS):
    return evaluate(key, ID, channels, attempt, events, end)

class ModelTests(unittest.TestCase):
    def test_fixed(self):
        fixes = [
            (q(), ("complete", 7)),
            (q(attempt="b"), ("refused:back", None)),
            (q(attempt="c"), ("unknown:notify", None)),
            (q(end=9), ("unknown:application", None)),
            (q(end=10), ("complete", 7)),
            (q(end=1), ("unknown:topology", None)),
            (q(key=ID[:3]+["round-b"]), ("foreign", None)),
            (q(A + [A[-1]]), ("conflict", None)),
            (q(A[:-1]+[["a","application",7,"adopted"]]), ("conflict", None)),
            (q(A[:3] + A[4:]), ("unknown:back", None)),
        ]
        for result, expected in fixes:
            self.assertEqual(result, expected)
        for arg in (-1, False, 9.0):
            with self.assertRaises(ValueError):
                q(end=arg)
        with self.assertRaises(ValueError):
            q(channels=CHANNELS[:-1])

    def test_subsets_and_cutoffs(self):
        for n in range(7):
            for ix in combinations(range(6), n):
                for end in range(11):
                    first = next((row for i,row in enumerate(A) if i not in ix or row[2] >= end), None)
                    expected = ("unknown:"+first[1], None) if first else ("complete",7)
                    self.assertEqual(q([A[i] for i in ix], end), expected)

    def test_permutations(self):
        for rows in permutations(A):
            self.assertEqual(q(rows), ("complete",7))

if __name__ == "__main__":
    unittest.main()
