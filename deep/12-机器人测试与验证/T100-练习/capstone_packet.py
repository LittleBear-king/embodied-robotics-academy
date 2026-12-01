"""Final fictional review: evidence logic only, no deployment or physical rights."""
from dataclasses import dataclass, replace
from fractions import Fraction
import json
import sys
import unittest

@dataclass(frozen=True)
class Row:
    name:str
    claim:str
    case:str
    revision:str
    source:str
    run:str
    interval:tuple[int,int] | None

CLAIMS = {"timing":("table","stage","backstage"),"label":("table","stage")}
LIMITS = {"timing":4, "label":1}
ROWS = (
    Row("a","timing","table","toy-v1","checker","A",(2,3)),
    Row("b","timing","stage","toy-v1","checker","B",(5,6)),
    Row("c","timing","backstage","toy-v1","recorder","C",None),
    Row("d","label","table","toy-v1","checker","D",(1,1)),
    Row("e","label","stage","toy-v1","checker","B",(0,2)),
    Row("f","timing","backstage","toy-old","checker","C",(1,1)),
    Row("g","timing","backstage","toy-v1","candidate","C",(1,1)),
)
def audit(rows):
    seen=set()
    kept={}
    excluded=[]
    for r in rows:
        if r.name in seen: raise ValueError("duplicate evidence identity")
        seen.add(r.name)
        if r.claim not in CLAIMS or r.case not in CLAIMS[r.claim]:
            raise ValueError("not part of this fictional contract")
        if r.revision!="toy-v1" or r.source!="checker" or r.interval is None:
            excluded.append(r.name)
            continue
        if any(type(x)!=int for x in r.interval) or len(r.interval)!=2 or r.interval[0]>r.interval[1]:
            raise ValueError("invalid interval")
        kept.setdefault((r.claim,r.case),[]).append(r)
    result={}
    for claim,cases in CLAIMS.items():
        by_case={}
        for case in cases:
            rr=kept.get((claim,case),[])
            limit=LIMITS[claim]
            if any(r.interval[0]>limit for r in rr): state="definite paper exceedance"
            elif not rr or any(r.interval[1]>limit for r in rr): state="unresolved"
            else: state="within tested paper bounds"
            by_case[case]={"state":state,"witnesses":sorted(r.name for r in rr)}
        bad=sum(x["state"]=="definite paper exceedance" for x in by_case.values())
        unknown=sum(x["state"]=="unresolved" for x in by_case.values())
        result[claim]={"cases":by_case,
            "scope_fraction_bounds":[str(Fraction(bad,len(cases))),str(Fraction(bad+unknown,len(cases)))]}
    return {"project":"fictional duck exercise","results":result,"excluded":sorted(excluded),
            "hardware_qualification":False,"population_estimate":False}

class Test(unittest.TestCase):
    def test_independent_case_labels(self):
        x=audit(ROWS)
        a=x["results"]["timing"]
        self.assertEqual([v["state"] for v in a["cases"].values()],
             ["within tested paper bounds","definite paper exceedance","unresolved"])
        self.assertEqual(a["scope_fraction_bounds"],["1/3","2/3"])
        self.assertEqual(x["results"]["label"]["scope_fraction_bounds"],["0","1/2"])
        self.assertEqual(x["excluded"],["c","f","g"])
    def test_missing_cannot_be_replaced_with_old_or_self_claimed(self):
        self.assertEqual(audit(ROWS)["results"]["timing"]["cases"]["backstage"],
             {"state":"unresolved","witnesses":[]})
    def test_replacing_one_witness_changes_only_one_claim(self):
        rr=ROWS+(Row("h","timing","backstage","toy-v1","checker","H",(0,0)),)
        x,y=audit(rr),audit(ROWS)
        self.assertEqual(x["results"]["label"],y["results"]["label"])
        self.assertEqual(x["results"]["timing"]["scope_fraction_bounds"],["1/3","1/3"])
    def test_touching_boundary_and_scope(self):
        rr=tuple(replace(r,interval=(4,4)) if r.name=="b" else r for r in ROWS)
        self.assertEqual(audit(rr)["results"]["timing"]["scope_fraction_bounds"],["0","1/3"])
        self.assertFalse(audit(rr)["hardware_qualification"])
    def test_duplicate_and_wrong_contract_row_fail(self):
        with self.assertRaises(ValueError): audit((*ROWS,ROWS[0]))
        with self.assertRaises(ValueError): audit((replace(ROWS[0],case="outside"),))
    def test_conflicting_other_record_does_not_hide_known_failure(self):
        rr=ROWS+(Row("h","timing","stage","toy-v1","checker","H",(0,1)),)
        self.assertEqual(audit(rr)["results"]["timing"]["cases"]["stage"]["state"],
                         "definite paper exceedance")
        self.assertEqual(audit(rr),audit(reversed(rr)))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1: print(json.dumps(audit(ROWS),sort_keys=True,indent=2))
    else: sys.exit("use --test or no argument")
