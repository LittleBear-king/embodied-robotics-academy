import itertools
import unittest
from model import classify, report

class TestShared(unittest.TestCase):
    def test_cases(self):
        r=report()
        self.assertEqual(r["one"]["claimed_bounds_among_planned"],[1,1])
        self.assertEqual(r["both"]["claimed_bounds_among_planned"],[2,2])
        self.assertEqual(r["complete_negative"]["whole_line"],"none_confirmed_for_complete_scope")
        self.assertEqual(r["incomplete_negative"]["whole_line"],"unresolved")
        self.assertEqual(r["stale_unknown"]["owners"]["B"]["state"],"unknown")
        self.assertEqual(set(r["stale_unknown"]["excluded_rows"].values()),{1})
        self.assertEqual(r["duplicate"]["owners"]["A"]["state"],"ambiguous")
        self.assertEqual(r["duplicate"]["claimed_bounds_among_planned"],[0,1])

    def test_state_grid(self):
        n=0
        plan=[("A",1),("B",2),("C",3)]
        # None: no eligible evidence; list of length 2: duplicated evidence.
        choices=(None,[True],[False],[True,True],[True,False])
        for vector,full in itertools.product(itertools.product(choices,repeat=3),(False,True)):
            rows=[("L","W",o,g,3,"trusted",v)
                  for (o,g),complete in zip(plan,vector) if complete is not None for v in complete]
            result=classify("L","W",(2,4),plan,rows,full)
            fill=[(v[0],) if v in ([True],[False]) else (False,True) for v in vector]
            candidates=[sum(x) for x in itertools.product(*fill)]
            self.assertEqual(result["claimed_bounds_among_planned"],[min(candidates),max(candidates)])
            expected=("at_least_one_confirmed" if min(candidates)>0 else
                      "none_confirmed_for_complete_scope" if full and max(candidates)==0 else "unresolved")
            self.assertEqual(result["whole_line"],expected)
            n+=1
        self.assertEqual(n,250)

    def test_line_and_invocation(self):
        rows=[("Q","I","A",1,1,"trusted",True),("L","Q","A",1,1,"trusted",True)]
        a=classify("L","I",(0,2),[("A",1)],rows,True)
        self.assertEqual(a["excluded_rows"]["other_invocation"],2)
        self.assertEqual(a["claimed_bounds_among_planned"],[0,1])

    def test_row_permutations(self):
        plan=[("A",1),("B",2)]
        rows=[("L","I","A",1,1,"trusted",True),("L","I","A",1,1,"trusted",False),
              ("L","I","B",1,1,"trusted",True),("L","I","B",2,2,"trusted",False)]
        result=classify("L","I",(0,2),plan,rows,True)
        for p,rs in itertools.product(itertools.permutations(plan),itertools.permutations(rows)):
            self.assertEqual(classify("L","I",(0,2),p,rs,True),result)

    def test_quality(self):
        rows=[("L","I","A",1,0,"unknown",True),("L","I","B",2,2,"trusted",None)]
        r=classify("L","I",(0,2),[("A",1),("B",2)],rows,True)
        self.assertEqual(r["excluded_rows"]["unverified"],2)
        self.assertEqual(r["whole_line"],"unresolved")

    def test_malformed(self):
        for bad in ((),(("A",True),),(("A",1),("A",2))):
            with self.assertRaises(ValueError):
                classify("L","I",(0,2),bad,[],True)
        with self.assertRaisesRegex(ValueError,"row"):
            classify("L","I",(0,2),[("A",1)],[("L","I","A",1,1,"trusted",1)],True)

if __name__=="__main__":
    unittest.main()
