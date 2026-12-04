from dataclasses import replace
from fractions import Fraction as F
from itertools import permutations, product
import unittest

from gate import Evidence, gate

PLAN = ("p", "q")
A = Evidence("a", "trial-r", "j1", "p", "new", "soft")
B = Evidence("b", "trial-r", "j1", "p", "reference", "ok")
C = Evidence("c", "trial-r", "j1", "q", "new", "ok")
D = Evidence("d", "trial-r", "j1", "q", "reference", "soft")


def run(rows, tolerance=F(0)):
    return gate(PLAN, rows, "trial-r", "j1", tolerance)


class GateTests(unittest.TestCase):
    def test_frozen_release_stage_and_order(self):
        wrong = replace(C, event="wrong", stage="j0", outcome="hard")
        for rows in permutations((A, B, C, D, B, wrong)):
            self.assertEqual(run(rows), (
                "ready_for_review", (F(0), F(0)), 2, 1, ("wrong",), (),
            ))

    def test_hard_stop_before_coverage(self):
        hard = replace(A, outcome="hard")
        self.assertEqual(run((hard,)), ("stop_hard", None, 0, 0, (), ()))
        self.assertEqual(run((replace(B, outcome="hard"),))[0], "stop_hard")

    def test_soft_bounds_can_stop_before_completion(self):
        self.assertEqual(run((A, B)), ("hold_incomplete", (F(0), F(1)), 1, 0, (), ()))
        self.assertEqual(run((A, B, replace(C, outcome="soft")), F(1, 4)),
                         ("stop_bound", (F(1, 2), F(1)), 1, 0, (), ()))

    def test_same_event_conflict_and_two_claims(self):
        with self.assertRaises(ValueError):
            run((A, replace(A, outcome="ok"), B))
        other = replace(A, event="a2", outcome="ok")
        self.assertEqual(run((A, other, B))[0], "hold_evidence")
        self.assertEqual(run((A, replace(other, outcome="hard"), B))[0], "stop_hard")

    def test_bad_inputs(self):
        for pairs, rows, limit in [
            (("p", "p"), (), F(0)),
            ((), (), F(0)),
            (PLAN, (), F(-1)),
            (PLAN, (replace(A, group="newest"),), F(0)),
            (PLAN, (replace(A, outcome="missing"),), F(0)),
        ]:
            with self.subTest(pairs=pairs, rows=rows, limit=limit), self.assertRaises(ValueError):
                gate(pairs, rows, "trial-r", "j1", limit)

    def test_independent_completion_grid(self):
        checks = 0
        for codes, limit in product(product((None, "ok", "soft"), repeat=4),
                                    (F(0), F(1, 4), F(1, 2))):
            rows = [replace(template, outcome=tag) for template, tag in zip((A, B, C, D), codes)
                    if tag is not None]
            versions = tuple((0, 1) if tag is None else (int(tag == "soft"),) for tag in codes)
            effects = tuple(F(a+c-b-d, 2) for a, b, c, d in product(*versions))
            lower, upper = min(effects), max(effects)
            complete = None not in codes
            expected = ("stop_bound" if lower > limit else "ready_for_review" if complete
                        else "hold_incomplete")
            self.assertEqual(run(rows, limit)[:2], (expected, (lower, upper)))
            checks += 1
        self.assertEqual(checks, 243)


if __name__ == "__main__":
    unittest.main(verbosity=2)
