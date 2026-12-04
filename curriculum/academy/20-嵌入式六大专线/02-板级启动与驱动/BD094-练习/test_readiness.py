from itertools import product
import unittest
from readiness_model import Reading, evaluate

def row(node, lo, hi, mark="paper-mark", run="A"):
    return Reading(run,mark,node,lo,hi)

class Review(unittest.TestCase):
    def test_named_rows(self):
        s = row("source",9,11)
        load = row("load",10,12)
        self.assertEqual(evaluate("A","match",(s,),"good"),
                         ("await_evidence","match",("inside","missing"),"good"))
        self.assertEqual(evaluate("A","match",(s,row("load",6,8)),"good")[:3],
                         ("await_evidence","match",("inside","crosses")))
        self.assertEqual(evaluate("A","match",(s,row("load",6,7)))[0],"counterevidence")
        self.assertEqual(evaluate("A","different",(s,load))[0],"counterevidence")
        self.assertEqual(evaluate("A","match",(s,load),"not_good"),
                         ("paper_evidence_complete","match",("inside","inside"),"not_good"))

    def test_independent_worlds(self):
        vals = set(range(6,15))
        window = set(range(8,13))
        options = [None]+[(a,b) for a in sorted(vals) for b in sorted(vals) if a <= b]
        totals = [0,0,0]
        for cfg,src,dst in product(("match","different","unknown"),options,options):
            rows = tuple(row(n,*spec) for n,spec in zip(("source","load"),(src,dst)) if spec)
            cfg_values = {"match":(True,),"different":(False,),"unknown":(False,True)}[cfg]
            sets = [vals if x is None else set(range(x[0],x[1]+1)) for x in (src,dst)]
            possible = {flag and s in window and d in window
                        for flag,s,d in product(cfg_values,*sets)}
            want = {frozenset((False,)):"counterevidence",
                    frozenset((True,False)):"await_evidence",
                    frozenset((True,)):"paper_evidence_complete"}[frozenset(possible)]
            got = evaluate("A",cfg,rows)
            self.assertEqual(got[0],want)
            independent_marks = tuple(
                "missing" if x is None else "inside" if not subset-window
                else "outside" if not subset & window else "crosses"
                for x,subset in zip((src,dst),sets))
            self.assertEqual(got[2],independent_marks)
            totals[("counterevidence","await_evidence","paper_evidence_complete").index(want)] += 1
        self.assertEqual(totals,[3148,2975,225])

    def test_no_flag_substitution(self):
        both = (row("source",8,8),row("load",12,12))
        for flag in (None,"good","not_good"):
            self.assertEqual(evaluate("A","match",both,flag)[:3],
                             ("paper_evidence_complete","match",("inside","inside")))
            self.assertEqual(evaluate("A","match",(),flag)[:3],
                             ("await_evidence","match",("missing","missing")))

    def test_invalid(self):
        good = row("source",8,12)
        for bad in ([good], (good,good), (row("load",8,12,run="B"),),
                    (row("load",8,12,mark="historical"),),
                    (row("load",12,8),), (row("load",True,8),), (row("other",8,12),)):
            with self.assertRaises(ValueError):
                evaluate("A","match",bad)

if __name__ == "__main__":
    unittest.main()
