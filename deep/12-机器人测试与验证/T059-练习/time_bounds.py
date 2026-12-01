"""Exact synthetic time bounds, no network clock, device or sample acquisition."""
from dataclasses import dataclass
import sys
import unittest


@dataclass(frozen=True)
class Record:
    src: int
    dst: int
    offset_lo: int
    offset_hi: int


def classify(r, deadline):
    if any(type(x) is not int for x in (r.src,r.dst,r.offset_lo,r.offset_hi,deadline)):
        raise ValueError("integer synthetic timestamps only")
    if r.offset_lo > r.offset_hi or deadline<0:
        raise ValueError("invalid bound")
    raw = r.dst-r.src
    lo,hi=raw-r.offset_hi,raw-r.offset_lo
    if hi<0:
        return raw,(lo,hi),"negative throughout; inconsistent"
    if lo<0:
        return raw,(lo,hi),"straddles causality; unresolved"
    if hi<=deadline:
        return raw,(lo,hi),"within for whole interval"
    if lo>deadline:
        return raw,(lo,hi),"late for whole interval"
    return raw,(lo,hi),"deadline straddle"


CASES=(
    Record(100,94,-13,-11),
    Record(100,94,-8,-4),
    Record(100,94,-5,-3),
    Record(100,120,0,0),
    Record(100,119,-2,2),
    Record(100,126,-1,2),
)


class Checks(unittest.TestCase):
    def test_hands(self):
        observations=[classify(r,20) for r in CASES]
        self.assertEqual([x[1] for x in observations],[(5,7),(-2,2),(-3,-1),(20,20),(17,21),(24,27)])
        self.assertEqual([x[2] for x in observations],[
            "within for whole interval","straddles causality; unresolved",
            "negative throughout; inconsistent","within for whole interval",
            "deadline straddle","late for whole interval"])

    def test_bounds_by_direct_forward_map(self):
        for r in CASES:
            true_values=[x-r.src for x in range(r.dst-r.offset_hi,r.dst-r.offset_lo+1)]
            self.assertEqual(classify(r,20)[1],(min(true_values),max(true_values)))

    def test_coordinate_shift_equivariance(self):
        for r in CASES:
            b=Record(r.src,r.dst+15,r.offset_lo+15,r.offset_hi+15)
            self.assertEqual(classify(r,20)[1:],classify(b,20)[1:])

    def test_change_unit_not_decision(self):
        for r in CASES:
            raw, bounds, reason = classify(r,20)
            z=Record(*(1000*x for x in (r.src,r.dst,r.offset_lo,r.offset_hi)))
            self.assertEqual(classify(z,20_000),(raw*1000,tuple(b*1000 for b in bounds),reason))

    def test_touch_zero_boundaries(self):
        self.assertEqual(classify(Record(0,0,-4,0),20)[2],"within for whole interval")
        self.assertEqual(classify(Record(0,0,0,4),20)[2],"straddles causality; unresolved")

    def test_wider_uncertainty_never_strengthens(self):
        self.assertEqual(classify(Record(0,21,0,0),20)[2],"late for whole interval")
        self.assertEqual(classify(Record(0,21,-2,3),20)[2],"deadline straddle")
        with self.assertRaises(ValueError): classify(Record(0,21,3,-2),20)


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for row in CASES:
            print(row,classify(row,20))
    else:
        sys.exit("use --test or no argument")
