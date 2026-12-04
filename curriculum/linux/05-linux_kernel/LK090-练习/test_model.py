from copy import deepcopy
from itertools import combinations_with_replacement,product
import json
from pathlib import Path
import unittest
from model import report

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class Acceptance(unittest.TestCase):
    def test_default_and_unchanged(self):
        d=deepcopy(D)
        self.assertEqual(report(**d),("paper-range-passed",dict.fromkeys(("scope","timing","abi","defense"),"pass"),(-3,1)))
        self.assertEqual(d,D)

    def test_scope_is_not_nominal(self):
        d=deepcopy(D);d["candidate"]["actual_scope"]["value"]=["业务摘要","额外点"]
        self.assertEqual(report(**d),("blocked",{"scope":"fail","timing":"unproved","abi":"pass","defense":"pass"},None))
        d=deepcopy(D);d["candidate"]["actual_scope"]["build"]="旧纸"
        self.assertEqual(report(**d)[1]["scope"],"unproved")

    def test_other_gates(self):
        d=deepcopy(D);d["candidate"]["elapsed"]=[4,8];d["candidate"]["abi"]["value"]=False
        self.assertEqual(report(**d),("blocked",{"scope":"pass","timing":"unproved","abi":"fail","defense":"pass"},(-2,4)))
        d["candidate"]["service"]["value"]=None;d["candidate"]["deny_effect"]["value"]=False
        self.assertEqual(report(**d)[1]["defense"],"fail")

    def test_incomparable_and_ill_typed(self):
        d=deepcopy(D);d["baseline"]["coverage"]=False
        self.assertEqual(report(**d),("baseline-coverage",None,None))
        d=deepcopy(D);d["candidate"]["window"][1]=9
        self.assertEqual(report(**d),("candidate-identity",None,None))
        d=deepcopy(D);d["candidate"]["abi"]["value"]=1
        with self.assertRaises(ValueError):
            report(**d)

    def test_independent_possible_differences(self):
        spans=list(combinations_with_replacement(range(6),2))
        n=0
        for a,b,x,y in product(spans,spans,(True,False,None),(True,False,None)):
            d=deepcopy(D);d["baseline"]["elapsed"]=list(a);d["candidate"]["elapsed"]=list(b)
            d["candidate"]["abi"]["value"]=x;d["candidate"]["service"]["value"]=y
            diffs={end-start for start in range(a[0],a[1]+1) for end in range(b[0],b[1]+1)}
            possible={p<=d["limit"] for p in diffs}
            paper=(next(iter(possible)) if len(possible)==1 else None,x,y)
            baseline="blocked" if False in paper else "unproved" if None in paper else "paper-range-passed"
            status,rows,bounds=report(**d)
            self.assertEqual(status,baseline)
            self.assertEqual(bounds,(min(diffs),max(diffs)))
            self.assertEqual(rows["timing"],{True:"pass",False:"fail",None:"unproved"}[paper[0]])
            n+=1
        self.assertEqual(n,3969)

    def test_missing_is_not_false(self):
        d=deepcopy(D);d["candidate"]["abi"]=None;d["candidate"]["elapsed"]=None
        self.assertEqual(report(**d),("unproved",{"scope":"pass","timing":"unproved","abi":"unproved","defense":"pass"},None))


if __name__=="__main__":
    unittest.main()
