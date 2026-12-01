"""Synthetic paired counters only; no live probes, timers, traces or measurements."""
from dataclasses import dataclass, replace
from fractions import Fraction
import sys
import unittest


@dataclass(frozen=True)
class Result:
    key: int
    span: int | None
    probe_cost: int
    work: int


WORK=(3,4,4,3,5,4,3,4)
DIRECT=(1,1,0,1,1,0,1,1)
QUEUE=(0,0,0,0,4,0,0,0)


def fixture(mode):
    if mode not in ("reference","with probe","probe with missing"):
        raise ValueError("unknown synthetic mode")
    return tuple(Result(i, None if mode=="probe with missing" and i==4
                        else w if mode=="reference" else w+DIRECT[i]+QUEUE[i],
                        0 if mode=="reference" else DIRECT[i], w)
                 for i,w in enumerate(WORK))


def compare(a,b):
    def indexed(rows):
        if len(rows)!=len(WORK) or {r.key for r in rows} != set(range(len(WORK))):
            raise ValueError("need complete identity ledger")
        return {r.key:r for r in rows}
    a,b=indexed(a),indexed(b)
    if any(a[i].work!=b[i].work for i in a):
        raise ValueError("workload mismatch")
    pairs={i:(b[i].span-a[i].span,b[i].probe_cost,
              b[i].span-a[i].span-b[i].probe_cost)
           for i in sorted(a) if a[i].span is not None and b[i].span is not None}
    missing=tuple(i for i in sorted(a) if i not in pairs)
    avg=Fraction(sum(d[0] for d in pairs.values()),len(pairs)) if pairs else None
    return pairs,missing,avg


class Checks(unittest.TestCase):
    def test_manual_pairs(self):
        p,m,avg=compare(fixture("reference"),fixture("with probe"))
        self.assertEqual(m,())
        self.assertEqual(p[4],(5,1,4))
        self.assertEqual(p[2],(0,0,0))
        self.assertEqual(avg,Fraction(10,8))

    def test_missing_is_not_zero(self):
        p,m,avg=compare(fixture("reference"),fixture("probe with missing"))
        self.assertNotIn(4,p)
        self.assertEqual(m,(4,))
        self.assertEqual(avg,Fraction(5,7))

    def test_order_invariance_and_wrong_workload(self):
        a,b=fixture("reference"),fixture("with probe")
        self.assertEqual(compare(a,b),compare(a,b[::-1]))
        with self.assertRaises(ValueError):
            compare(a,(Result(0,5,1,4),*b[1:]))

    def test_all_paired_values_unavailable(self):
        a,b = fixture("reference"), fixture("with probe")
        self.assertEqual(compare(a,tuple(replace(x,span=None) for x in b)),
                         ({},tuple(range(8)),None))

    def test_pairwise_sum_sanity(self):
        a,b = fixture("reference"), fixture("probe with missing")
        paired, missing, _ = compare(a,b)
        self.assertEqual(missing,(4,))
        self.assertEqual(sum(x[0] for x in paired.values()),
                         sum(b[i].span-a[i].span for i in paired))

    def test_empty_identity_refusal(self):
        with self.assertRaises(ValueError):
            compare(fixture("reference"),fixture("with probe")[:-1])
        b = fixture("with probe")
        with self.assertRaises(ValueError):
            compare(fixture("reference"),b[:-1]+b[:1])


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for mode in ("with probe","probe with missing"):
            print(mode,compare(fixture("reference"),fixture(mode)))
    else:
        sys.exit("use --test or no argument")
