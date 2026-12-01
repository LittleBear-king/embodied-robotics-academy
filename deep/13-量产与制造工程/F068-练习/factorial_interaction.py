"""Fixed synthetic process experiment. No production settings or qualification."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Measurement:
    id: str
    guide: int
    early_check: int
    response: int


ORDER = ((0,0), (1,0), (0,1), (1,1))
DATA = tuple(Measurement(f"teaching-{i}-{j}", a, b, v)
             for i, ((a,b), values) in enumerate(zip(ORDER, ((9,11),(7,9),(8,10),(2,4))), 1)
             for j, v in enumerate(values, 1))
HOLDOUT = tuple(Measurement(f"validation-{i}", a, b, val)
                for i, ((a, b), val) in enumerate(zip(ORDER, (12,10,11,5)), 1))


def contrasts(rows):
    cells = defaultdict(list)
    if len({r.id for r in rows}) != len(rows):
        raise ValueError("duplicate teaching observation")
    for r in rows:
        key = (r.guide, r.early_check)
        if key not in ORDER:
            raise ValueError("outside teaching factor levels")
        cells[key].append(r.response)
    if any(not cells[k] for k in ORDER) or len({len(cells[k]) for k in ORDER}) != 1:
        raise ValueError("missing or unequal cell coverage in this teaching model")
    m00, m10, m01, m11 = (Q(sum(cells[k]), len(cells[k])) for k in ORDER)
    a0, a1 = m10-m00, m11-m01
    b0, b1 = m01-m00, m11-m10
    return {"means": (m00,m10,m01,m11), "guide_by_check": (a0,a1), "check_by_guide": (b0,b1),
            "guide_main": (a0+a1)/2, "check_main": (b0+b1)/2, "interaction_diff_diff": a1-a0}


def verify_holdout(training, holdout):
    if {r.id for r in training} & {r.id for r in holdout}:
        return "training-reused-evidence"
    try:
        t, h = contrasts(training), contrasts(holdout)
    except ValueError:
        return "training-insufficient-input"
    return ("training-contrast-reproduced-not-approved"
            if t["interaction_diff_diff"] == h["interaction_diff_diff"]
            else "training-holdout-contrast-conflicts")


class Test(unittest.TestCase):
    def test_independent_mathematical_values(self):
        c = contrasts(DATA)
        self.assertEqual(c["means"], (10,8,9,3))
        self.assertEqual(c["guide_by_check"], (-2,-6))
        self.assertEqual(c["check_by_guide"], (-1,-5))
        self.assertEqual((c["guide_main"], c["check_main"], c["interaction_diff_diff"]), (-4,-3,-4))

    def test_difference_in_differences_cancels_constant_offset(self):
        self.assertEqual(contrasts(HOLDOUT)["means"], (12,10,11,5))
        self.assertEqual(verify_holdout(DATA, HOLDOUT), "training-contrast-reproduced-not-approved")

    def test_no_double_or_missing_cell_promotion(self):
        with self.assertRaises(ValueError):
            contrasts(DATA[:-1])
        with self.assertRaises(ValueError):
            contrasts(DATA+(DATA[0],))

    def test_independent_conflicting_trend_and_same_source_fail(self):
        self.assertEqual(verify_holdout(DATA, DATA), "training-reused-evidence")
        wrong = HOLDOUT[:-1]+(Measurement("validation-4", 1, 1, 11),)
        self.assertEqual(verify_holdout(DATA, wrong), "training-holdout-contrast-conflicts")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        print("paper training", contrasts(DATA))
        print("paper holdout", contrasts(HOLDOUT))
        print(verify_holdout(DATA, HOLDOUT))
