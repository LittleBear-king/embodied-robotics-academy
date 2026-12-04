import itertools
import unittest
from model import evaluate, interval, report

class Tests(unittest.TestCase):
    def test_baseline(self):
        x = report()["baseline"]["episodes"][0]
        self.assertEqual(x["decision"], "full_chain")
        self.assertEqual([v["delta"][0] for v in x["edges"].values()], [3,2,4,2,3,11])

    def test_fixed(self):
        x = report()
        expected = {"wrong_generation":"incomplete", "missing_middle":"incomplete",
                    "predicate_false":"false_predicate_observed", "overlap":"unresolved_order",
                    "duplicate_notice":"incomplete", "reversed":"conflicting_order",
                    "false_with_visible":"conflicting_predicate"}
        for case, label in expected.items():
            self.assertEqual(x[case]["episodes"][0]["decision"], label)
        self.assertEqual(x["wrong_generation"]["unplanned_rows"], 2)
        m = x["missing_middle"]["episodes"][0]["edges"]
        self.assertIsNone(m["runnable->running"]["delta"])
        self.assertEqual(m["notice->visible"]["delta"],[11,11])
        self.assertEqual(x["overlap"]["episodes"][0]["edges"]["runnable->running"]["delta"],[-1,5])
        q = x["duplicate_notice"]["episodes"][0]
        self.assertEqual(q["slots"]["notice"],"duplicate")
        self.assertEqual(q["edges"]["runnable->running"]["delta"],[4,4])

    def test_order_independence(self):
        rows = [("A",1,"notice",4,4,None),("A",1,"runnable",6,6,None),
                ("A",1,"running",7,7,None),("B",1,"running",9,9,None)]
        p = [("A",1),("B",1)]
        expected = evaluate((0,20),p,rows)
        for pp, rr in itertools.product(itertools.permutations(p),itertools.permutations(rows)):
            self.assertEqual(evaluate((0,20),pp,rr),expected)

    def test_interval_grid(self):
        spans = [(a,b) for a in range(5) for b in range(a,5)]
        for a,b in itertools.product(spans, repeat=2):
            delta = {y-x for x in range(a[0],a[1]+1) for y in range(b[0],b[1]+1)}
            if all(z < 0 for z in delta):
                label = "reversed"
            elif any(z < 0 for z in delta):
                label = "unresolved"
            elif 0 in delta:
                label = "not_before"
            else:
                label = "after"
            self.assertEqual(interval(a,b),{"state":label,"delta":[min(delta),max(delta)]})
        self.assertEqual(len(spans)**2,225)

    def test_bad_rows(self):
        for row in [("A",1,"notice",4,20,None),("A",1,"notice",8,7,None),
                    ("A",1,"other",4,4,None),("A",1,"notice",True,4,None),
                    ("A",1,"notice",4,4,False),("A",1,"condition",4,4,0),
                    ("A",True,"notice",4,4,None)]:
            with self.assertRaisesRegex(ValueError,"row"):
                evaluate((0,20),[("A",1)],[row])
        with self.assertRaisesRegex(ValueError,"duplicate"):
            evaluate((0,20),[("A",1),("A",1)],[])

    def test_endpoints_and_absence(self):
        plan = [("A",1),("A",2)]
        rows = [("A",1,"runnable",1,2,None),("A",1,"running",2,3,None)]
        x = evaluate((0,4),plan,rows)["episodes"]
        self.assertEqual(x[0]["edges"]["runnable->running"],{"state":"not_before","delta":[0,2]})
        self.assertEqual(x[1]["decision"],"incomplete")
        self.assertTrue(all(v=="missing" for v in x[1]["slots"].values()))

if __name__ == "__main__":
    unittest.main()
