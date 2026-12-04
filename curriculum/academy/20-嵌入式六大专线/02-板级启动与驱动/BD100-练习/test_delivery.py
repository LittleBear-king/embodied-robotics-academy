import unittest
from dataclasses import replace
from itertools import product
from delivery_model import Receipt, assess

IDS = ("BD095","BD096","BD097","BD098","BD099")
def fresh(n, d="verified", normal="pass", opt="pass"):
    return Receipt("paper-capstone",n,d,normal,opt)

class Review(unittest.TestCase):
    def test_named_handoff(self):
        g = tuple(fresh(i) for i in IDS)
        r = assess(g)
        self.assertEqual(r.overall,"paper_handoff_review")
        self.assertEqual((r.target_hardware,r.power_authority),("not_tested","not_authorized"))
        self.assertEqual(assess(g[::-1]),r)
        mixed = g[:2]+(fresh("BD097","different","not_run","not_run"),)+g[3:4]
        r = assess(mixed)
        self.assertEqual(r.overall,"blocked")
        self.assertEqual(r.rows[2][1],"identity_blocker")
        self.assertEqual(r.rows[4][1],"incomplete")

    def test_independent_full_matrix(self):
        possibilities = (("missing","not_run","not_run"),("different","not_run","not_run")) + tuple(
            ("verified",t1,t2) for t1,t2 in product(("pass","fail","not_run"),repeat=2))
        worlds = ((False,),(True,),(False,True))
        local = {}
        for d,n,o in possibilities:
            keys = ({"different":0,"verified":1,"missing":2}[d],
                    {"fail":0,"pass":1,"not_run":2}[n],{"fail":0,"pass":1,"not_run":2}[o])
            local[(d,n,o)] = frozenset(all(w) for w in product(*(worlds[i] for i in keys)))
        oracle = {frozenset((False,)):"blocked",frozenset((True,)):"paper_handoff_review",
                  frozenset((False,True)):"await_evidence"}
        by_lesson = tuple(tuple(fresh(n,*p) for p in possibilities) for n in IDS)
        totals = [0,0,0]
        for indices in product(range(len(possibilities)),repeat=5):
            choices = [local[possibilities[i]] for i in indices]
            expected = oracle[frozenset(all(w) for w in product(*choices))]
            found = assess(tuple(row[j] for row,j in zip(by_lesson,indices)))
            self.assertEqual(found.overall,expected)
            self.assertEqual((found.target_hardware,found.power_authority),("not_tested","not_authorized"))
            totals[("blocked","await_evidence","paper_handoff_review").index(expected)] += 1
        self.assertEqual(totals,[157926,3124,1])

    def test_execution_not_inferred(self):
        r = assess((fresh("BD095","verified","pass","not_run"),))
        self.assertEqual(r.overall,"await_evidence")
        self.assertEqual(r.rows[0],("BD095","incomplete","verified","pass","not_run"))
        r = assess((fresh("BD095","verified","pass","fail"),))
        self.assertEqual(r.rows[0][1],"replay_blocker")

    def test_bad_receipts(self):
        a = fresh("BD095")
        for bad in ([a], (a,a), (replace(a, scope="wrong"),), (fresh("BD999"),),
                    (replace(a,digest_check="different"),),(replace(a,digest_check="missing"),)):
            with self.assertRaises(ValueError):
                assess(bad)

if __name__ == "__main__":
    unittest.main()
