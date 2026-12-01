"""Exact synthetic axial stack. Never loads CAD or issues manufacturing data."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import sys
import unittest


@dataclass(frozen=True)
class Dim:
    rev: str
    nominal: Q
    half: Q


DIMS = tuple(Dim("D-K094-r1", Q(n), Q(h))
             for n, h in (("18", ".10"), ("16.8", ".15"), (".25", ".05"), (".25", ".05")))
LOWER, UPPER = Q(".40"), Q("1.10")
SIGNS = (1, -1, -1, -1)


def review(dims, revision):
    if len(dims) != 4 or any(d.rev != revision for d in dims):
        raise ValueError("missing term or mismatched drawing")
    if any(d.half < 0 or d.nominal < d.half for d in dims):
        raise ValueError("invalid synthetic dimension")
    nominal = sum(s*d.nominal for s, d in zip(SIGNS, dims))
    span = sum(d.half for d in dims)
    low, high = nominal-span, nominal+span
    return nominal, low, high, (low >= LOWER, high <= UPPER), "loaded-alignment-unknown"


def enumerate_corners(dims):
    values = [w-t-left-right for w, t, left, right in
              product(*[(d.nominal-d.half, d.nominal+d.half) for d in dims])]
    return min(values), max(values)


class Tests(unittest.TestCase):
    def test_nominal_and_two_extremes(self):
        self.assertEqual(review(DIMS, "D-K094-r1"),
                         (Q(".70"), Q(".35"), Q("1.05"), (False, True),
                          "loaded-alignment-unknown"))

    def test_corner_enumeration_matches_signed_bound(self):
        self.assertEqual(enumerate_corners(DIMS), review(DIMS, "D-K094-r1")[1:3])
        self.assertEqual(Q("17.9")-Q("16.95")-2*Q(".30"), Q(".35"))
        self.assertEqual(Q("18.10")-Q("16.65")-2*Q(".20"), Q("1.05"))

    def test_mixed_rev_and_missing_term_held_back(self):
        with self.assertRaises(ValueError):
            review(DIMS[:-1], "D-K094-r1")
        with self.assertRaises(ValueError):
            review((replace(DIMS[0], rev="D-K094-r2"),)+DIMS[1:], "D-K094-r1")

    def test_hypothetical_nominal_shift_hits_both_closed_bounds(self):
        changed = (replace(DIMS[0], nominal=Q("18.05")),)+DIMS[1:]
        self.assertEqual(review(changed, "D-K094-r1")[1:4], (LOWER, UPPER, (True, True)))
        self.assertEqual(review(changed, "D-K094-r1")[-1], "loaded-alignment-unknown")

    def test_negative_half_not_silently_accepted(self):
        with self.assertRaises(ValueError):
            review(DIMS[:3]+(replace(DIMS[3], half=Q("-.05")),), "D-K094-r1")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print("PAPER_ONLY", review(DIMS, "D-K094-r1"))
        print("independent corners", enumerate_corners(DIMS))
    else:
        unittest.main()
