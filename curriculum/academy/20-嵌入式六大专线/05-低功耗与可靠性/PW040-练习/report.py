"""Synthetic one-task endurance report; no external operations."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
import unittest

@dataclass(frozen=True)
class Entry:
    key:str
    unit:str
    bounds:tuple | None
    basis:str
    explanation:str

def report(entries):
    units={"energy":"mWh","reserve":"mWh","fixed_cost":"mWh","power":"mW","target":"h"}
    by={}
    for e in entries:
        if (e.key in by or e.key not in units or e.unit!=units[e.key] or
            e.basis not in {"ASSUMPTION","SYNTHETIC","UNKNOWN"} or
            not e.explanation.strip() or (e.bounds is None)!=(e.basis=="UNKNOWN")):
            raise ValueError("ambiguous entry")
        q=e.bounds
        if q is not None and (type(q) is not tuple or len(q)!=2 or
            any(type(x) is not int or x<0 for x in q) or q[0]>q[1] or
            (e.key in {"power","target"} and q[0]==0)):
            raise ValueError("invalid bound")
        by[e.key]=e
    if set(by)!=set(units): raise ValueError("declare every input")
    unmeasured=tuple((key,by[key].basis,by[key].explanation) for key in units)
    if any(e.bounds is None for e in by.values()):
        return "INCOMPLETE",None,unmeasured
    e,r,s,p,t=[by[k].bounds for k in units]
    lo=F(max(0,e[0]-r[1]-s[1]),p[1]); hi=F(max(0,e[1]-r[0]-s[0]),p[0])
    k="PASS_MODEL_ONLY" if lo>=t[1] else "FAIL_MODEL_ONLY" if hi<t[0] else "OPEN_MODEL"
    return k,(lo,hi),unmeasured

CASE=[Entry("energy","mWh",(500,560),"SYNTHETIC","paper load boundary"),
      Entry("reserve","mWh",(40,50),"ASSUMPTION","protected future task"),
      Entry("fixed_cost","mWh",(10,20),"SYNTHETIC","one start, already separated"),
      Entry("power","mW",(40,50),"ASSUMPTION","whole service envelope"),
      Entry("target","h",(8,8),"ASSUMPTION","same fictional start")]
class Cases(unittest.TestCase):
    def test_report_and_boundaries(self):
        status,span,unmeasured=report(CASE)
        self.assertEqual((status,span),("PASS_MODEL_ONLY",(F(43,5),F(51,4))))
        self.assertEqual(len(unmeasured),5)
        self.assertEqual(report(CASE[:-1]+[replace(CASE[-1],bounds=(9,9))])[0],"OPEN_MODEL")
        self.assertEqual(report(CASE[:-1]+[replace(CASE[-1],bounds=(13,13))])[0],"FAIL_MODEL_ONLY")
        self.assertEqual(report(CASE[::-1]),report(CASE))
    def test_missing(self):
        k,p,u=report(CASE[:-1]+[replace(CASE[-1],bounds=None,basis="UNKNOWN")])
        self.assertEqual((k,p,u[-1][1]),("INCOMPLETE",None,"UNKNOWN"))
    def test_invalid(self):
        for xs in [CASE[:-1],CASE+[CASE[0]],CASE[:-1]+[replace(CASE[-1],unit="s")],
                   CASE[:-1]+[replace(CASE[-1],basis="MEASURED")],
                   CASE[:-1]+[replace(CASE[-1],bounds=(True,8))]]:
            with self.assertRaises(ValueError): report(xs)
if __name__=="__main__":
    unittest.main()
