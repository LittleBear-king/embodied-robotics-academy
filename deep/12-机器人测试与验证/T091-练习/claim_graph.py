"""Toy claim structure; does not prove actual safety or deployment."""
from dataclasses import dataclass,replace
import sys
import unittest

SCOPE="paper-duck/rc-a/demo"
@dataclass(frozen=True)
class Artifact:
    role: str
    scope: str
    result: str

@dataclass(frozen=True)
class Argument:
    claims: tuple=()
    evidence: tuple=()
    assumptions: tuple=()
    counterexamples: tuple=()

RULES={"task":Argument(("time","outcome"),(),("sync",),("independent loss",)),
       "time":Argument((),("window-outcome",),("clock-domain",),()),
       "outcome":Argument((),("endpoint",),(),())}
EVIDENCE={
    "window-outcome":Artifact("window-outcome",SCOPE,"confirmed"),
    "endpoint":Artifact("endpoint",SCOPE,"confirmed"),
    "sync":Artifact("sync",SCOPE,"confirmed"),
    "clock-domain":Artifact("clock-domain",SCOPE,"confirmed"),
    "independent loss":Artifact("independent loss",SCOPE,"not observed in toy scope"),
}

def assess(root,rules,evidence,scope=SCOPE):
    if not scope: raise ValueError("explicit scope")
    needs=[]
    negative=[]
    seen=set()
    def inspect(node,stack):
        if node in stack: raise ValueError("claim cycle")
        if node in seen: return
        if node not in rules: raise ValueError("unknown claim")
        row=rules[node]
        if not (row.claims or row.evidence or row.assumptions):
            raise ValueError("unsupported empty claim")
        for role in (*row.evidence,*row.assumptions):
            item=evidence.get(role)
            if item is None or (item.role,item.scope)!=(role,scope) or item.result!="confirmed":
                needs.append(role)
        for role in row.counterexamples:
            item=evidence.get(role)
            if item is None or (item.role,item.scope)!=(role,scope):
                needs.append(role)
            elif item.result=="valid counterexample":
                negative.append(role)
            elif item.result!="not observed in toy scope":
                needs.append(role)
        for child in row.claims: inspect(child,stack|{node})
        seen.add(node)
    inspect(root,set())
    state="counterexample blocks" if negative else "limited evidence" if needs else "paper support only"
    return state,tuple(negative),tuple(needs)

class Tests(unittest.TestCase):
    def test_full_paper_and_missing_independent_inputs(self):
        self.assertEqual(assess("task",RULES,EVIDENCE),("paper support only",(),()))
        for role in ("sync","clock-domain","endpoint","independent loss"):
            data={k:v for k,v in EVIDENCE.items() if k!=role}
            self.assertIn(role,assess("task",RULES,data)[2])
    def test_counterexample_and_lack_both_retained(self):
        e=dict(EVIDENCE)
        e["independent loss"]=replace(e["independent loss"],result="valid counterexample")
        del e["sync"]
        self.assertEqual(assess("task",RULES,e),("counterexample blocks",("independent loss",),("sync",)))
    def test_role_or_scope_is_not_exchangeable(self):
        e=dict(EVIDENCE)
        e["endpoint"]=replace(e["endpoint"],scope="other")
        e["sync"]=replace(e["clock-domain"])
        self.assertEqual(set(assess("task",RULES,e)[2]),{"endpoint","sync"})
    def test_cycle_or_dead_link(self):
        for r in ({"task":Argument(("task",))},{"task":Argument(("absent",))},{"task":Argument()}):
            with self.assertRaises(ValueError): assess("task",r,EVIDENCE)
    def test_pending_counterexample_review_is_unknown_not_refuted(self):
        e=dict(EVIDENCE)
        e["independent loss"]=replace(e["independent loss"],result="pending")
        self.assertEqual(assess("task",RULES,e),("limited evidence",(),("independent loss",)))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print(assess("task",RULES,EVIDENCE))
        print(assess("task",RULES,{k:v for k,v in EVIDENCE.items() if k!="clock-domain"}))
        print("Synthetic claim only; no real product or authorization.")
    else: sys.exit("use --test or no argument")
