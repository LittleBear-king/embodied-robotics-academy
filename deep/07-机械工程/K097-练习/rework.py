"""Fictional one-parameter cutout review. No geometry generation or machining."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Draft:
    version: str
    depth: Q
    stock: Q = Q(5)
    min_wall: Q = Q(3)
    min_gap: Q = Q(".2")
    intrusion: tuple[Q, ...] = (Q(".8"), Q("1.4"), Q("2.1"))


BEFORE = Draft("paper-r1", Q(1))
AFTER = replace(BEFORE, version="paper-r2", depth=Q("1.8"))


def evidence(d):
    if not 0 <= d.depth <= d.stock:
        raise ValueError("outside synthetic stock")
    gaps = tuple(d.depth-p for p in d.intrusion)
    wall = d.stock-d.depth
    feasible_window = (max(d.intrusion)+d.min_gap, d.stock-d.min_wall)
    return (gaps, wall, tuple(i for i, g in enumerate(gaps) if g < d.min_gap),
            wall >= d.min_wall, feasible_window)


def compare(old, new):
    if old.version == new.version or replace(new, version=old.version, depth=old.depth) != old:
        raise ValueError("not a distinct one-dimension paper revision")
    return "PAPER_ONLY", evidence(old), evidence(new)


class Tests(unittest.TestCase):
    def test_preserves_original_and_residual_failure(self):
        scope, old, new = compare(BEFORE, AFTER)
        self.assertEqual(scope, "PAPER_ONLY")
        self.assertEqual(old[:4], ((Q(".2"), Q("-.4"), Q("-1.1")), 4, (1, 2), True))
        self.assertEqual(new[:4], ((Q(1), Q(".4"), Q("-.3")), Q("3.2"), (2,), True))

    def test_impossibility_in_one_dimensional_family(self):
        lower, upper = evidence(AFTER)[4]
        self.assertEqual((lower, upper), (Q("2.3"), Q(2)))
        self.assertGreater(lower, upper)
        self.assertFalse(evidence(replace(AFTER, depth=lower))[3])
        self.assertIn(2, evidence(replace(AFTER, depth=upper))[2])

    def test_two_edits_or_reused_identity_is_not_same_comparison(self):
        with self.assertRaises(ValueError):
            compare(BEFORE, replace(AFTER, stock=Q("5.1")))
        with self.assertRaises(ValueError):
            compare(BEFORE, replace(AFTER, version=BEFORE.version))

    def test_first_order_changes_preserve_witness_order(self):
        _, old, new = compare(BEFORE, AFTER)
        self.assertEqual(tuple(b-a for a, b in zip(old[0], new[0])), (Q(".8"),)*3)
        self.assertEqual(new[1]-old[1], Q("-.8"))

    def test_physical_domain_in_paper_model(self):
        with self.assertRaises(ValueError):
            evidence(replace(AFTER, depth=Q(6)))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print(compare(BEFORE, AFTER))
    else:
        unittest.main()
