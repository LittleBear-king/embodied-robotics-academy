import itertools
import unittest
from collections import Counter
from fractions import Fraction
from model import fixture, metrics, quantile

def cumulative(xs,p):
    freq=Counter(xs)
    for x in freq:
        below=sum(v for k,v in freq.items() if k<x)
        at=below+freq[x]
        if Fraction(below,len(xs))<p<=Fraction(at,len(xs)):
            return x
    raise AssertionError("missing rank")

def brute_run(flags):
    return max([0]+[j-i for i in range(len(flags)) for j in range(i+1,len(flags)+1)
                    if all(flags[i:j])])

class TestTail(unittest.TestCase):
    def test_reference(self):
        f=fixture()
        a,b,c=[metrics(f[k],f["threshold"]) for k in ("stable","cluster","separated")]
        self.assertEqual([x["mean"] for x in (a,b,c)],["10"]*3)
        self.assertEqual([x["variance"] for x in (a,b,c)],["0","16","16"])
        self.assertEqual([x["p99"] for x in (a,b,c)],[10,18,18])
        self.assertEqual([x["longest"] for x in (a,b,c)],[[0,0],[4,4],[1,1]])
        self.assertEqual([x["variation"] for x in (a,b,c)],[0,10,80])

    def test_rank_independent(self):
        for xs in itertools.product((0,1,2),repeat=5):
            for p in (Fraction(1,10),Fraction(1,5),Fraction(1,2),Fraction(95,100),Fraction(1,1)):
                self.assertEqual(quantile(xs,p),cumulative(xs,p))

    def test_missing_independent(self):
        for xs in itertools.product((0,2,None),repeat=5):
            all_flags=list(itertools.product(*[(v>1,) if v is not None else (False,True) for v in xs]))
            counts=[sum(a) for a in all_flags]
            runs=[brute_run(a) for a in all_flags]
            y=metrics(xs,1)
            self.assertEqual((y["exceed"],y["longest"]),([min(counts),max(counts)],[min(runs),max(runs)]))

    def test_unknown_not_zero_or_adjacent(self):
        y=metrics([9,None,20],14)
        self.assertEqual(y["observed"],2)
        self.assertEqual(y["variation"],0)
        self.assertEqual(y["observed_pairs"],0)
        self.assertEqual(y["mean"],"29/2")
        self.assertEqual(y["longest"],[1,2])
        self.assertIsNone(metrics([None],14)["p99"])

    def test_percentile_hides_rare_spike(self):
        y=metrics([10]*99+[110],14)
        self.assertEqual((y["mean"],y["p99"],y["max"],y["exceed"]),("11",10,110,[1,1]))

    def test_invalid(self):
        for xs,h in (([],0),([-1],2),([False],2),([2],True),([1.0],5)):
            with self.assertRaises(ValueError):
                metrics(xs,h)
