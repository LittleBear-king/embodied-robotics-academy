"""Synthetic 3-axis joint distributions, exact arithmetic and no hardware."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import combinations, permutations, product
import json
import sys
import unittest


STATES=tuple(product((0,1),repeat=3))


def family(t):
    t=F(t)
    if not 0<=t<=F(1,4):
        raise ValueError("incompatible pair margins")
    return {x:t if sum(x)%2 else F(1,4)-t for x in STATES}


def summarize(table):
    if set(table)!=set(STATES) or sum(table.values())!=1 or any(x<0 for x in table.values()):
        raise ValueError("incomplete or invalid joint")
    one=[]; pairs=[]
    counts=defaultdict(F)
    for i in range(3):
        one.append(sum(w for x,w in table.items() if x[i]))
    for i,j in combinations(range(3),2):
        pairs.append(tuple(sum(w for x,w in table.items() if (x[i],x[j])==p)
                           for p in product((0,1),repeat=2)))
    for x,w in table.items():
        counts[sum(x)]+=w
    den=pairs[0][-1]
    return {"high_margins":one,"pair_margins":pairs,"high_count":dict(sorted(counts.items())),
            "all_high":table[(1,1,1)],"at_least_two":sum(w for k,w in counts.items() if k>=2),
            "third_given_first_two_high":table[(1,1,1)]/den if den else None,
            "pair_covariances":[p[-1]-one[i]*one[j]
                     for (i,j),p in zip(combinations(range(3),2),pairs)]}


class Tests(unittest.TestCase):
    def test_triplet_risk(self):
        ts=(0,F(1,8),F(1,4))
        r=[summarize(family(t)) for t in ts]
        self.assertEqual([q["all_high"] for q in r],list(ts))
        self.assertEqual([q["at_least_two"] for q in r],[F(3,4),F(1,2),F(1,4)])
        self.assertEqual([q["third_given_first_two_high"] for q in r],[0,F(1,2),1])

    def test_pair_identity(self):
        for n in range(33):
            q=summarize(family(F(n,128)))
            self.assertEqual(q["high_margins"],[F(1,2)]*3)
            self.assertEqual(q["pair_margins"],[(F(1,4),)*4]*3)
            self.assertEqual(q["pair_covariances"],[0]*3)

    def test_axis_permutation(self):
        for order in permutations(range(3)):
            for t in (0,F(1,8),F(1,4)):
                r=family(t)
                self.assertEqual({tuple(x[i] for i in order):w for x,w in r.items()},r)

    def test_ticket_oracle(self):
        for k in range(65):
            # Draw two fair bits and an independent complement flag with k of 64 tickets.
            count={x:0 for x in STATES}
            for a,b,z in product((0,1),(0,1),range(64)):
                count[a,b,a^b^(z<k)]+=1
            self.assertEqual({x:F(n,256) for x,n in count.items()},family(F(k,256)))

    def test_invalid(self):
        for t in (F(-1,8),F(3,8)):
            with self.assertRaises(ValueError):
                family(t)
        f=family(0)
        for bad in ({},dict(list(f.items())[:-1]),f | {(0,0,0):F(-1,2)}):
            with self.assertRaises(ValueError):
                summarize(bad)

    def test_zero_condition(self):
        q=summarize({x:F(int(x==(0,0,0))) for x in STATES})
        self.assertEqual(q["all_high"],0)
        self.assertIsNone(q["third_given_first_two_high"])


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-joint-parameters-v1","unit":"binary category",
          "even":summarize(family(0)),"independent":summarize(family(F(1,8))),
          "odd":summarize(family(F(1,4)))},default=str,sort_keys=True))
    else:
        unittest.main()
