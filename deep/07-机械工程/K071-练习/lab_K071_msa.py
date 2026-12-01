"""Exact rational arithmetic on two fictional operators and two fictional batches."""
from fractions import Fraction as F
import unittest


def mean(xs):
    return F(sum(xs), len(xs))


def report(cells, reference):
    """Report pooled repeat variance and balanced contrasts; values are in display ticks."""
    if set(cells) != {(o, b) for o in "AB" for b in "XY"} or set(reference) != set("XY"):
        raise ValueError("expected a complete crossed table and explicit references")
    n = len(cells["A", "X"])
    if n < 2 or any(len(xs) != n for xs in cells.values()):
        raise ValueError("expected balanced replicated cells")
    m = {k: mean(xs) for k, xs in cells.items()}
    error = sum((x - m[k])**2 for k, xs in cells.items() for x in xs)
    batch = {b: mean([m["A", b], m["B", b]]) for b in "XY"}
    shift = {b: m["B", b] - m["A", b] for b in "XY"}
    return {
        "repeat_var": error / (4 * (n-1)),
        "operator_B_minus_A": mean(list(shift.values())),
        "batch_Y_minus_X": batch["Y"] - batch["X"],
        "interaction_difference": shift["Y"] - shift["X"],
        "reference_residuals": {b: batch[b] - reference[b] for b in "XY"},
    }


CELLS = {("A", "X"): [99, 100, 101], ("B", "X"): [101, 102, 103],
         ("A", "Y"): [103, 104, 105], ("B", "Y"): [105, 106, 107]}


class Tests(unittest.TestCase):
    def test_balanced_hand_result(self):
        self.assertEqual(report(CELLS, {"X": 100, "Y": 104}), {
            "repeat_var": F(1), "operator_B_minus_A": F(2),
            "batch_Y_minus_X": F(4), "interaction_difference": F(0),
            "reference_residuals": {"X": F(1), "Y": F(1)},
        })

    def test_shared_bias_invisible_to_repeat_and_contrasts(self):
        mutated = {k: [x+7 for x in xs] for k, xs in CELLS.items()}
        self.assertEqual(report(mutated, {"X": 100, "Y": 104})["reference_residuals"],
                         {"X": F(8), "Y": F(8)})
        for key in ("repeat_var", "operator_B_minus_A", "batch_Y_minus_X"):
            self.assertEqual(report(mutated, {"X": 100, "Y": 104})[key],
                             report(CELLS, {"X": 100, "Y": 104})[key])

    def test_interaction_can_cancel_main_contrast(self):
        mutated = dict(CELLS)
        mutated["B", "Y"] = [101, 102, 103]
        result = report(mutated, {"X": 100, "Y": 104})
        self.assertEqual((result["operator_B_minus_A"], result["interaction_difference"]),
                         (F(0), F(-4)))

    def test_identical_display_is_not_resolution_zero(self):
        flat = {k: [mean(xs)] * 3 for k, xs in CELLS.items()}
        self.assertEqual(report(flat, {"X": 100, "Y": 104})["repeat_var"], 0)
        self.assertEqual(F(1001, 10).__round__(), F(1004, 10).__round__())
        self.assertNotEqual(F(1001, 10), F(1004, 10))

    def test_incomplete_or_unbalanced_rejected(self):
        with self.assertRaises(ValueError):
            report({("A", "X"): CELLS["A", "X"]}, {"X": 100, "Y": 104})
        unbalanced = dict(CELLS)
        unbalanced["A", "X"] = [100, 101]
        with self.assertRaises(ValueError):
            report(unbalanced, {"X": 100, "Y": 104})


if __name__ == "__main__":
    unittest.main(verbosity=2)
