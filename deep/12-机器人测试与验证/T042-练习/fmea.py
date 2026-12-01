"""Synthetic offline FMEA worksheet. No risk acceptance and no hardware."""
from dataclasses import dataclass, replace
import math
import sys
import unittest


@dataclass(frozen=True)
class Row:
    name: str
    effect: str
    phase: str
    severity: int
    occurrences: int | None
    demands: int | None
    detection: int | None


def occurrence(k, n):
    if k is None and n is None:
        return None
    if type(k) is not int or type(n) is not int or not 0 <= k <= n or n == 0:
        raise ValueError("invalid evidence counts")
    # Worksheet-specific illustrative thresholds, NOT industry scales.
    return 1 if 100 * k < n else 2 if 100 * k < 5 * n else 3


def scores(row):
    vals = row.severity, occurrence(row.occurrences, row.demands), row.detection
    if any(v is not None and (type(v) is not int or not 1 <= v <= 3) for v in vals):
        raise ValueError("expected toy 1..3 scale")
    return vals


def evaluate(row):
    s, o, d = scores(row)
    if s == 3:
        return "review severity before release", None if None in (o, d) else s * o * d
    return ("evidence needed", None) if None in (o, d) else ("compare actions", s * o * d)


def comparable(left, right):
    return (left.effect, left.phase) == (right.effect, right.phase)


def dominates(left, right):
    if not comparable(left, right):
        return None
    a, b = scores(left), scores(right)
    if None in a or None in b:
        return None
    return all(x >= y for x, y in zip(a, b)) and any(x > y for x, y in zip(a, b))


def zero_upper(n, alpha=.05):
    if type(n) is not int or n <= 0 or not 0 < alpha < 1:
        raise ValueError("need independent trials and valid confidence level")
    return -math.expm1(math.log(alpha) / n)


def examples():
    return (
        Row("early_stale_replay", "unexpected pose retained", "simulated handoff", 3, 0, 300, 2),
        Row("persistent_ui_marker", "panel clutter only", "offline preview", 1, 8, 100, 2),
        Row("cancel_late", "unexpected pose retained", "simulated handoff", 2, 5, 100, 1),
        Row("identifier_missing", "unexpected pose retained", "simulated handoff", 2, None, None, None),
    )


class TestWorksheet(unittest.TestCase):
    def test_equal_product_not_equal_action(self):
        a, b, *_ = examples()
        self.assertEqual(evaluate(a)[1], evaluate(b)[1])
        self.assertNotEqual(evaluate(a)[0], evaluate(b)[0])
        self.assertIsNone(dominates(a, b))

    def test_same_scope_conflicting_axes(self):
        a, _, c, _ = examples()
        self.assertTrue(comparable(a, c))
        self.assertFalse(dominates(a, c))
        self.assertFalse(dominates(c, a))

    def test_dominance_scoped(self):
        a, *_ = examples()
        improved = replace(a, detection=1)
        self.assertTrue(dominates(a, improved))
        self.assertFalse(dominates(improved, a))
        self.assertIsNone(dominates(a, replace(improved, phase="offline preview")))

    def test_pending_is_not_low(self):
        *_, pending = examples()
        self.assertEqual(evaluate(pending), ("evidence needed", None))
        self.assertEqual(evaluate(replace(pending, severity=3)), ("review severity before release", None))

    def test_count_boundaries(self):
        self.assertEqual([occurrence(k, 100) for k in (0, 1, 4, 5)], [1, 2, 2, 3])
        for pair in [(3, 2), (0, 0), (None, 10), (False, 3)]:
            with self.assertRaises(ValueError):
                occurrence(*pair)

    def test_zero_count(self):
        p = zero_upper(300)
        self.assertAlmostEqual((1 - p) ** 300, .05, places=12)
        self.assertGreater(zero_upper(30), p)

    def test_score_validation(self):
        a, *_ = examples()
        for d in (0, 4, True):
            with self.assertRaises(ValueError):
                evaluate(replace(a, detection=d))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 1:
        for row in examples():
            print(row.name, scores(row), evaluate(row))
        print(f"0/300 IID trials: upper bound {zero_upper(300):.5%}, not zero")
    else:
        sys.exit("use --test or no argument")
