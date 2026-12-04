from fractions import Fraction
import itertools
import unittest
from model import load, measure


class TailTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        c = d["contract"]
        expected = [("paper-within", 9, 0, 5, 5), ("hold", 9, 1, 5, 9), ("reject", 9, 0, 8, 8)]
        for patch, want in zip(d["modes"].values(), expected):
            rows = [[k, 4, "critical-section", patch.get(k, v)] for k, v in zip(c["planned"], d["values"])]
            self.assertEqual(measure(c, rows), want)

    def test_completion_reference(self):
        c = dict(load()["contract"], planned=["x", "y", "z", "w"], p_num=3, p_den=4)
        for vector in itertools.product((0, 3, 5, 8, None), repeat=4):
            rows = [[k, 4, c["span"], v] for k, v in zip(c["planned"], vector)]
            possibilities = itertools.product(*(range(10) if v is None else (v,) for v in vector))
            outcomes = set()
            for possible in possibilities:
                outcomes.add(next(t for t in range(10) if Fraction(sum(x <= t for x in possible), 4) >= Fraction(3, 4)))
            low, finite_high = min(outcomes), max(outcomes)
            decision = "paper-within" if finite_high <= 5 else "reject" if low > 5 else "hold"
            # 9 is strictly above every fixed value; its appearance proves unboundedness
            # when replacing unrestricted missing values by a larger common sentinel.
            high = None if finite_high == 9 else finite_high
            self.assertEqual(measure(c, rows), (decision, 3, vector.count(None), low, high))

    def test_wrong_scope(self):
        d = load()
        c = d["contract"]
        rows = [[k, 4, c["span"], v] for k, v in zip(c["planned"], d["values"])]
        for invalid in (["a", 4, c["span"], 2], ["other", 4, c["span"], 2], ["other", 3, c["span"], 2], ["other", 4, "other", 2]):
            self.assertEqual(measure(c, rows + [invalid])[0], "bad-scope")
        replaced_generation = [[*rows[0]]]+ rows[1:]
        replaced_generation[0][1] = 3
        self.assertEqual(measure(c, replaced_generation)[0], "bad-scope")
        self.assertEqual(measure(c, rows[:-1]), ("hold", 9, 1, 5, 9))
        self.assertEqual(measure(c, list(reversed(rows))), ("paper-within", 9, 0, 5, 5))
