"""Pure rational calculations on invented multi-head value tables."""
from fractions import Fraction as F
from itertools import product, permutations
import json
import sys
import unittest


def mean(xs):
    return F(sum(xs), len(xs))


def scatter(xs):
    center = mean(xs)
    return mean(tuple((x - center) ** 2 for x in xs))


def pair_reference(xs):
    return F(sum((a - b)**2 for a, b in product(xs, repeat=2)), 2 * len(xs)**2)


def common_noise(common, split, truth):
    worlds = [(truth + common * u + split * v, truth + common * u - split * v)
              for u, v in product((-1, 1), repeat=2)]
    return (mean(tuple(scatter(w) for w in worlds)),
            mean(tuple((mean(w) - truth) ** 2 for w in worlds)),
            mean(tuple(mean(tuple((x - truth) ** 2 for x in w)) for w in worlds)))


def choose(heads, legal):
    columns = tuple(tuple(row[a] for row in heads) for a in legal)
    average_first = max(map(mean, columns))
    minimum_first = max(map(min, columns))
    head_maxima = tuple(max(row[a] for a in legal) for row in heads)
    selected = max(legal, key=heads[0].__getitem__)
    return (average_first, mean(head_maxima), minimum_first, min(head_maxima), heads[1][selected])


def report():
    return dict(same_spread=str(scatter((4, 4))),
                same_error=[str((mean((4, 4)) - t) ** 2) for t in (4, -3)],
                variance_bias=list(map(str, common_noise(5, 1, 0))),
                operators=list(map(str, choose(((10, 2, 99), (0, 6, 100)), (0, 1)))),
                table_cases=3**1 + 3**2 + 3**3 + 3**4 + 3**5,
                noise_cases=4 * 4 * 3)


class Tests(unittest.TestCase):
    def test_pair_identity(self):
        for n in range(1, 6):
            for xs in product((-1, 0, 2), repeat=n):
                self.assertEqual(scatter(xs), pair_reference(xs))

    def test_noise_exhaustion_vs_closed(self):
        for c, f, truth in product(range(4), range(4), (-2, 0, 2)):
            self.assertEqual(common_noise(c, f, truth), (f*f, c*c, c*c+f*f))

    def test_exact_outputs(self):
        self.assertEqual(report()["same_error"], ["0", "49"])
        self.assertEqual(report()["variance_bias"], ["1", "25", "26"])
        self.assertEqual(report()["operators"], ["5", "8", "2", "6", "0"])

    def test_head_permutation_and_alignment(self):
        heads = ((10, 2), (0, 6))
        for ordered in permutations(heads):
            self.assertEqual(choose(ordered, (0, 1))[:4], choose(heads, (0, 1))[:4])
        wrong = ((10, 2), (6, 0))
        self.assertNotEqual(choose(heads, (0, 1))[0], choose(wrong, (0, 1))[0])

    def test_non_identification(self):
        q = (4, 4)
        self.assertEqual((mean(q), scatter(q)), (4, 0))
        self.assertEqual((mean(q) - 4, mean(q) - (-3)), (0, 7))

    def test_illegal_action(self):
        q = ((10, 2, 99), (0, 6, 100))
        self.assertEqual(choose(q, (0, 1))[0], 5)
        self.assertEqual(choose(q, (0, 1, 2))[0], F(199, 2))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
