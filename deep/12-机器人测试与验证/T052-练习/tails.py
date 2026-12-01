"""Synthetic integer microseconds, neither real measurements nor field thresholds."""
from dataclasses import dataclass
from fractions import Fraction
from collections import Counter
import sys
import unittest


@dataclass(frozen=True)
class Row:
    seq: int
    wait_us: int | None


def fixture(tail=60_000, missing=()):
    return tuple(Row(i,None if i in missing else tail if i==99 else 2_000)
                 for i in range(100))


def nearest_rank(values, percent):
    if type(percent) is not int or not 1 <= percent <= 100 or not values:
        raise ValueError("invalid nearest-rank input")
    k = (len(values)*percent+99)//100
    return sorted(values)[k-1]


def rank_by_counts(values, percent):
    target = (len(values)*percent+99)//100
    total = 0
    for value,count in sorted(Counter(values).items()):
        total += count
        if total >= target:
            return value
    raise ValueError("empty")


def report(rows, cutoff_us=20_000):
    if {r.seq for r in rows} != set(range(100)) or len(rows)!=100:
        raise ValueError("not a complete set of opportunities")
    if type(cutoff_us) is not int or cutoff_us < 0:
        raise ValueError("bad cutoff")
    if any(r.wait_us is not None and (type(r.wait_us) is not int or r.wait_us<0) for r in rows):
        raise ValueError("bad observed delay")
    v = [r.wait_us for r in rows if r.wait_us is not None]
    missing = len(rows)-len(v)
    late = sum(x>cutoff_us for x in v)
    return {
        "observed":len(v), "unobserved":missing, "opportunities":len(rows),
        "nearest_rank_p50_p95_p99_us":tuple(nearest_rank(v,p) for p in (50,95,99)) if v else None,
        "max_observed_us":max(v) if v else None,
        "mean_observed_us":Fraction(sum(v),len(v)) if v else None,
        "known_late":late, "late_fraction_observed":Fraction(late,len(v)) if v else None,
        "late_fraction_all_bounds":(Fraction(late,len(rows)),Fraction(late+missing,len(rows))),
    }


class Checks(unittest.TestCase):
    def test_tail_witness(self):
        r=report(fixture())
        self.assertEqual(r["nearest_rank_p50_p95_p99_us"],(2_000,)*3)
        self.assertEqual(r["mean_observed_us"],2_580)
        self.assertEqual(r["max_observed_us"],60_000)
        self.assertEqual(r["late_fraction_all_bounds"],(Fraction(1,100),)*2)

    def test_boundary_and_missing(self):
        boundary=report(fixture(tail=20_000))
        absent=report(fixture(missing=(99,)))
        self.assertEqual(boundary["known_late"],0)
        self.assertEqual(absent["unobserved"],1)
        self.assertEqual(absent["late_fraction_observed"],0)
        self.assertEqual(absent["late_fraction_all_bounds"],(0,Fraction(1,100)))
        self.assertEqual(absent["max_observed_us"],2_000)

    def test_rank_multiple_implementations(self):
        for n in range(1,103):
            vals=[(7*i*i+11*i) % 37 for i in range(n)]
            for p in (1,50,95,99,100):
                self.assertEqual(nearest_rank(vals,p),rank_by_counts(vals,p))

    def test_known_late_plus_unknown_remains_a_range(self):
        result = report(fixture(missing=(0,1,2,3,4,5,6,7,8,9)))
        self.assertEqual(result["observed"],90)
        self.assertEqual(result["late_fraction_observed"],Fraction(1,90))
        self.assertEqual(result["late_fraction_all_bounds"],(Fraction(1,100),Fraction(11,100)))
        self.assertEqual(result["nearest_rank_p50_p95_p99_us"],(2000,2000,60_000))

    def test_all_unknown(self):
        r=report(fixture(missing=range(100)))
        self.assertIsNone(r["max_observed_us"])
        self.assertIsNone(r["late_fraction_observed"])
        self.assertEqual(r["late_fraction_all_bounds"],(0,1))

    def test_identity_reordering_and_duplicates(self):
        a=fixture()
        self.assertEqual(report(a),report(a[::-1]))
        with self.assertRaises(ValueError):
            report(a[:-1]+a[:1])
        with self.assertRaises(ValueError):
            report(a[:-1]+(Row(99,-1),))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for name,rows in (("observed tail",fixture()),("one missing",fixture(missing=(99,))),
                          ("on deadline",fixture(tail=20_000))):
            print(name,report(rows))
    else:
        sys.exit("use --test or no argument")
