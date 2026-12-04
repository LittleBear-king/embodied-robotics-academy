import itertools
import unittest
from model import load, review


class BudgetTests(unittest.TestCase):
    def test_modes(self):
        d = load()
        outcomes = []
        for patch in d["modes"].values():
            rows = [[*r[:4], patch.get(r[2], r[4])] for r in d["events"]]
            outcomes.append(review(d["contract"], rows))
        self.assertEqual(outcomes, [("paper-within", (2,4,5), ()), ("reject", (2,5,6), ("budget",))])

    def test_matrix(self):
        d = load()
        c = d["contract"]
        for ticks, charges, n in itertools.product(itertools.product((1, 4, 9, 10), repeat=3), itertools.product((0,1,3,5), repeat=3), range(4)):
            rows = [["paper-line",7,step,tick,cost] for step,tick,cost in zip(c["ids"][:n],ticks,charges)]
            prefix = dict(enumerate((sum(charges[:i+1]) for i in range(n))))
            idx = next((i for i in range(n) if ticks[i] < ((1,)+ticks)[i] or ticks[i] > 9 or prefix[i] > 5), None)
            if idx is None:
                expected = ("paper-within" if n == 3 else "pending", tuple(prefix.values()), ())
            elif ticks[idx] < ((1,)+ticks)[idx]:
                expected = ("reversed", tuple(prefix[i] for i in range(idx)), ())
            else:
                failed = tuple(name for name, ok in (("deadline", ticks[idx] > 9), ("budget", prefix[idx] > 5)) if ok)
                expected = ("reject", tuple(prefix[i] for i in range(idx+1)), failed)
            self.assertEqual(review(c, rows), expected)

    def test_scope_and_equal_boundary(self):
        d = load()
        c, rows = d["contract"], d["events"]
        for trial, expected in [
            (rows[:-1], ("pending", (2,4), ())),
            (rows[:-1]+[["paper-line",6,"close",9,1]], ("wrong-scope", (), ())),
            (rows+[[*rows[-1]]], ("bad-steps", (), ())),
            (rows[:1]+rows[2:], ("bad-steps", (), ())),
            ([["paper-line",7,"head",0,2]], ("reversed", (), ())),
            (rows[:-1]+[["paper-line",7,"close",10,2]], ("reject", (2,4,6), ("deadline","budget"))),
        ]:
            self.assertEqual(review(c, trial), expected)
