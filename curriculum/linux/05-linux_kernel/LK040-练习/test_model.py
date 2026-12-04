from itertools import combinations_with_replacement, permutations, product
import unittest
from model import bounded_order, nearest, rank, report, summarize

class TestTail(unittest.TestCase):
    def test_tail(self):
        t=report()
        want = {"complete":(20,9,[9,9],[2,2]), "tail_missing":(18,1,[1,None],[0,2]),
                "tail_bounded":(18,1,[1,20],[0,2]), "one_missing":(19,9,[1,9],[1,2])}
        for k, ans in want.items():
            x = t[k]
            self.assertEqual((x["exact_count"],x["exact_only_quantile"],x["planned_quantile_bounds"],
                              x["planned_exceed_count_bounds"]),ans)

    def test_fixed_states(self):
        t=report()
        x=t["mixed"]
        self.assertEqual(x["threshold_counts"],{"pass":1,"exceed":0,"unknown":4})
        self.assertEqual(x["unplanned_rows"],1)
        self.assertEqual([d["kind"] for d in x["details"].values()],
                         ["bounded","exact","unresolved_order","clock_mismatch","conflicting_order"])
        self.assertEqual(x["details"]["a"]["bounds"],[4,6])
        d=t["duplicate"]
        self.assertEqual(d["details"]["a"]["kind"],"duplicate")
        self.assertEqual(d["details"]["b"]["threshold"],"exceed")
        self.assertIsNone(t["no_exact"]["exact_only_quantile"])
        self.assertEqual(t["no_exact"]["planned_quantile_bounds"],[5,7])

    def test_bounded_cartesian_against_realizations(self):
        spans=list(combinations_with_replacement(range(4),2))
        n=0
        for bounds in product(spans,repeat=3):
            for k in (1,2,3):
                sample=[sorted(x)[k-1] for x in product(*(range(lo,hi+1) for lo,hi in bounds))]
                self.assertEqual(bounded_order(bounds,k,3),[min(sample),max(sample)])
                n+=1
        self.assertEqual(n,3000)

    def test_rank_and_boundary(self):
        for n in (1,18,19,20,21,40):
            k=rank(n,19,20)
            self.assertLess(20*(k-1),19*n)
            self.assertGreaterEqual(20*k,19*n)
            self.assertEqual(nearest(list(range(1,n+1)),19,20),k)
        x=summarize(["a"],[],1,1,4,4)
        self.assertEqual(x["threshold_counts"]["pass"],1)
        self.assertEqual(x["details"]["a"]["kind"],"missing")

    def test_order(self):
        p=["a","b","c"]
        rows=[("a","c","c",(0,0),(4,4)),("b","c","c",(0,1),(6,7)),
              ("c","c","c",(1,1),(2,2))]
        expected=summarize(p,rows,2,3,4)
        for pp,rr in product(permutations(p),permutations(rows)):
            self.assertEqual(summarize(pp,rr,2,3,4),expected)

    def test_invalid(self):
        for p,n,d in [([],1,1),(["a"],0,1),(["a"],3,2),(["a","a"],1,1)]:
            with self.assertRaises(ValueError):
                summarize(p,[],n,d,4)
        for a,b in [((2,1),(3,3)),((True,1),(2,3)),((1,3),(-1,1))]:
            with self.assertRaisesRegex(ValueError,"row"):
                summarize(["a"],[("a","c","c",a,b)],1,1,4)
        with self.assertRaisesRegex(ValueError,"support"):
            summarize(["a"],[("a","c","c",(0,0),(9,9))],1,1,4,5)

if __name__ == "__main__":
    unittest.main()
