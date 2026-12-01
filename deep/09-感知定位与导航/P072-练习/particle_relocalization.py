"""Deterministic AMCL-inspired classroom model; not ROS or an AMCL implementation."""
from collections import Counter
from fractions import Fraction as Q
import sys
import unittest

MAP = (("local-junction", (0, 1)), ("similar-junction", (8, 9)))
SYMMETRIC = {0: 4, 1: 1, 8: 4, 9: 1}
DISTINCTIVE = {0: 1, 1: 1, 8: 8, 9: 1}
LOCAL = {0: Q(1, 2), 1: Q(1, 2)}
GLOBAL = {x: Q(1, 4) for _, cluster in MAP for x in cluster}


def update(belief, likelihood):
    unnormalized = {x: w*likelihood[x] for x, w in belief.items() if x in likelihood}
    if len(unnormalized) != len(belief):
        raise ValueError("measurement undefined at particle support")
    z = sum(unnormalized.values())
    if not z:
        raise ValueError("zero evidence in represented support")
    return {x: w/z for x, w in unnormalized.items()}


def move(belief, delta):
    return {x+delta: w for x, w in belief.items()}


def resample_counts(belief, n):
    cumulative, total = [], Q(0)
    for x, w in sorted(belief.items()):
        total += w
        cumulative.append((x, total))
    if total != 1 or n <= 0:
        raise ValueError("requires normalized nonempty synthetic prior and positive count")
    return dict(Counter(next(x for x, c in cumulative if c > Q(2*i+1, 2*n)) for i in range(n)))


def examples():
    local_a = update(LOCAL, SYMMETRIC)
    local_b = update(local_a, SYMMETRIC)
    after_jump_without_reinit = update(local_b, DISTINCTIVE)
    recovered_ambiguous = update(GLOBAL, SYMMETRIC)
    recovered_distinctive = update(recovered_ambiguous, DISTINCTIVE)
    return local_a, local_b, after_jump_without_reinit, recovered_ambiguous, recovered_distinctive


class Test(unittest.TestCase):
    def test_local_concentration_on_correct_initial_neighborhood(self):
        a, b, _, _, _ = examples()
        self.assertEqual(a, {0: Q(4, 5), 1: Q(1, 5)})
        self.assertEqual(b, {0: Q(16, 17), 1: Q(1, 17)})

    def test_tight_wrong_support_cannot_be_repaired_by_more_copies(self):
        _, local, after_jump, _, _ = examples()
        self.assertEqual(after_jump, local)
        self.assertNotIn(8, resample_counts(after_jump, 100))
        self.assertEqual(move(LOCAL, 1), {1: Q(1, 2), 2: Q(1, 2)})

    def test_global_reinit_retains_two_modes_until_distinctive_scan(self):
        _, _, _, both, combined = examples()
        self.assertEqual(both, {0: Q(2,5), 1: Q(1,10), 8: Q(2,5), 9: Q(1,10)})
        self.assertEqual(resample_counts(both, 10), {0: 4, 1: 1, 8: 4, 9: 1})
        self.assertEqual(combined, {0: Q(2,19), 1: Q(1,38), 8: Q(16,19), 9: Q(1,38)})
        self.assertEqual(MAP, (("local-junction", (0, 1)), ("similar-junction", (8, 9))))

    def test_no_undefined_or_empty_measurement_queried(self):
        with self.assertRaises(ValueError):
            update(LOCAL, {})
        with self.assertRaises(ValueError):
            update(LOCAL, {0: 0, 1: 0})


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        names = ("local once", "local twice", "jump without support repair", "global two modes", "distinctive evidence")
        for name, m in zip(names, examples()):
            print(name, m)
        print("unchanged artificial map", MAP)
