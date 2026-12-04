import itertools
import unittest
from model import evaluate, report

class TestMigration(unittest.TestCase):
    def test_base(self):
        x = report()["base"]
        self.assertEqual(x, {
            "changes":[{"task":"f@g1","source_end":3,"target_start":7,
                        "src":0,"dst":1,"unobserved_gap":4}],
            "markers":[{"id":"m1","task":"f@g1","status":"paired",
                        "marker_to_seen_run":3}]})

    def test_examples(self):
        x = report()
        for k, keys, statuses in [
            ("same_tick", [0], ["paired"]),
            ("inside_run", [None], ["marker_inside_running"]),
            ("new_lifetime", [None], ["missing_endpoint"]),
            ("competing", [None,None], ["ambiguous_markers","nearest_cpu_mismatch"]),
            ("intervening", [None], ["nearest_cpu_mismatch"]),
            ("no_marker", [], [])]:
            with self.subTest(k=k):
                self.assertEqual([m["status"] for m in x[k]["markers"]], statuses)
                self.assertEqual([m["marker_to_seen_run"] for m in x[k]["markers"]], keys)
        self.assertFalse(x["new_lifetime"]["changes"])
        self.assertEqual(len(x["no_marker"]["changes"]), 1)
        self.assertEqual(len(x["intervening"]["changes"]), 2)

    def test_invalid(self):
        for why, runs, markers in [
            ("overlap", [("A",0,1,4),("A",1,3,5)], []),
            ("overlap", [("A",0,1,4),("B",0,3,5)], []),
            ("run", [("A",True,1,4)], []),
            ("run", [("A",0,1,13)], []),
            ("marker", [], [("m","A",1,1,3)]),
            ("marker", [], [("m","A",0,1,12)]),
            ("duplicate", [], [("m","A",0,1,2),("m","B",1,0,3)])]:
            with self.subTest(why=why):
                with self.assertRaisesRegex(ValueError, why):
                    evaluate((0,12), runs, markers)

    def test_same_cpu_and_exclusive_boundaries(self):
        z = evaluate((0,10), [("A",0,1,4),("A",0,4,5),("B",0,5,8)], [])
        self.assertEqual(z["changes"], [])
        z = evaluate((0,10), [("A",0,1,4),("A",1,4,6)], [("m","A",0,1,4)])
        self.assertEqual(z["markers"][0]["marker_to_seen_run"], 0)
        self.assertEqual(z["changes"][0]["unobserved_gap"], 0)

    def test_permutations(self):
        rows = [("A",0,1,3),("A",1,6,8),("B",0,3,5),("B",1,8,9)]
        marks = [("a","A",0,1,4),("b","B",0,1,7)]
        expected = evaluate((0,10), rows, marks)
        for r, m in itertools.product(itertools.permutations(rows), itertools.permutations(marks)):
            self.assertEqual(evaluate((0,10), r, m), expected)

    def test_cartesian(self):
        n = 0
        for e, t, s, a, b in itertools.product(range(1,5),range(1,7),range(1,7),range(3),range(3)):
            if e > s:
                continue
            m = evaluate((0,8), [("A",a,0,e),("A",b,s,7)], [("m","A",0,1,t)])
            if t < e or s < t:
                status = "marker_inside_running"
            elif (a,b) == (0,1):
                status = "paired"
            else:
                status = "nearest_cpu_mismatch"
            self.assertEqual(m["markers"][0]["status"], status)
            self.assertEqual(m["markers"][0]["marker_to_seen_run"], s-t if status == "paired" else None)
            self.assertEqual(len(m["changes"]), int(a != b))
            n += 1
        self.assertEqual(n, 972)

if __name__ == "__main__":
    unittest.main()
