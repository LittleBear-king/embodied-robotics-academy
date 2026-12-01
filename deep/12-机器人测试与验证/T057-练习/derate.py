"""Invented categorical capability table; not hardware data or a control policy."""
from itertools import product
import sys
import unittest


BASE=6


def cap(thermal, supply, compute):
    if (thermal not in ("normal","held") or supply not in ("normal","limited")
            or compute not in ("normal","limited")):
        raise ValueError("unsupported teaching category")
    upper={"thermal":4 if thermal=="held" else BASE,
           "supply":3 if supply=="limited" else BASE,
           "compute":4 if compute=="limited" else BASE}
    limit=min(upper.values())
    return limit,tuple(k for k,v in upper.items() if v==limit) if limit<BASE else ()


def replay(labels, offered=5):
    if type(offered) is not int or offered<0:
        raise ValueError("invalid synthetic workload")
    q=0
    results=[]
    for t,s,c in labels:
        upper,why=cap(t,s,c)
        service=min(q+offered,upper)
        q=q+offered-service
        results.append((upper,service,q,why))
    return tuple(results)


A=("normal","normal","normal")
H=("held","normal","normal")
C=("normal","normal","limited")
S=("normal","limited","normal")
HC=("held","normal","limited")
ALL=("held","limited","limited")


class Checks(unittest.TestCase):
    def test_equal_report_different_limit(self):
        a,b = replay((A,H,H,A,A)),replay((A,C,C,A,A))
        self.assertEqual([x[:3] for x in a],[x[:3] for x in b])
        self.assertNotEqual(a[1][3],b[1][3])
        self.assertEqual([x[2] for x in a],[0,1,2,1,0])

    def test_ties_and_dominance(self):
        self.assertEqual(cap(*HC),(4,("thermal","compute")))
        self.assertEqual(cap(*ALL),(3,("supply",)))
        self.assertEqual(cap(*S),(3,("supply",)))

    def test_recovery_must_drain(self):
        rows=replay((A,ALL,ALL,A,A,A,A))
        self.assertEqual([x[2] for x in rows],[0,2,4,3,2,1,0])
        self.assertEqual(rows[3][0],6)
        self.assertEqual(rows[3][2],3)

    def test_low_demand_can_hide_constraint(self):
        a,b=replay((A,A),offered=3),replay((HC,S),offered=3)
        self.assertEqual([x[1:3] for x in a],[x[1:3] for x in b])
        self.assertNotEqual([x[0] for x in a],[x[0] for x in b])

    def test_invalid_categories_and_counts(self):
        with self.assertRaises(ValueError): cap("unknown","normal","normal")
        for count in (-1,True,1.2):
            with self.assertRaises(ValueError): replay((A,),count)

    def test_independent_bounds_and_conservation(self):
        for labels in product(("normal","held"),("normal","limited"),("normal","limited")):
            amount,_=cap(*labels)
            allowed=[x for x in range(7) if (labels[0]=="normal" or x<=4)
                     and (labels[1]=="normal" or x<=3)
                     and (labels[2]=="normal" or x<=4)]
            self.assertEqual(max(allowed),amount)
        for i,tr in enumerate(replay((A,H,ALL,S,HC,A,A)),1):
            _,_,q,_=tr
            self.assertEqual(sum(r[1] for r in replay((A,H,ALL,S,HC,A,A)[:i]))+q,5*i)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for label,seq in (("thermal", (A,H,H,A,A)),("compute",(A,C,C,A,A)),
                          ("combined",(A,ALL,ALL,A,A,A,A))):
            print(label,replay(seq))
    else:
        sys.exit("use --test or no argument")
