"""Synthetic matched temperature comparisons. No battery operations."""
from dataclasses import dataclass, replace
import unittest

@dataclass(frozen=True)
class Row:
    specimen:str
    load_profile:str
    cutoff_rule:str
    boundary:str
    temperature_kind:str
    start_rule:str
    temperature:tuple | None
    capacity:tuple | None

def compare(a,b):
    fields=("specimen","load_profile","cutoff_rule","boundary","temperature_kind","start_rule")
    def good(value,signed):
        return (type(value) is tuple and len(value)==2 and
                all(type(x) is int and (signed or x>=0) for x in value) and value[0]<=value[1])
    for r in (a,b):
        if any(type(getattr(r,f)) is not str or not getattr(r,f).strip() for f in fields):
            raise ValueError("missing metadata")
        if ((r.temperature is not None and not good(r.temperature,True)) or
            (r.capacity is not None and not good(r.capacity,False))):
            raise ValueError("invalid interval")
    conflict=tuple(f for f in fields if getattr(a,f)!=getattr(b,f))
    if conflict: return "INCOMPARABLE",conflict
    if any(v is None for v in (a.capacity,b.capacity,a.temperature,b.temperature)):
        return "UNMEASURED",()
    if a.temperature[1]>=b.temperature[0]:
        return "TEMPERATURE_NOT_SEPARATED",()
    low,high=b.capacity[0]-a.capacity[1],b.capacity[1]-a.capacity[0]
    return ("B_HIGHER" if low>0 else "A_HIGHER" if high<0 else
            "EXACT_TIE_IN_MODEL" if low==high==0 else "CAPACITY_UNCERTAIN",
            (low,high))

A=Row("paper-17","load-L","cutoff-K","source-terminal","ambient","initial-S",(-2,2),(80,90))
B=replace(A,temperature=(18,22),capacity=(95,105))

class Cases(unittest.TestCase):
    def test_interval_classes(self):
        self.assertEqual(compare(A,B),("B_HIGHER",(5,25)))
        self.assertEqual(compare(A,replace(B,capacity=(70,79))),("A_HIGHER",(-20,-1)))
        self.assertEqual(compare(A,replace(B,capacity=(90,105))),("CAPACITY_UNCERTAIN",(0,25)))
        self.assertEqual(compare(A,replace(B,capacity=(85,95))),("CAPACITY_UNCERTAIN",(-5,15)))
        self.assertEqual(compare(replace(A,capacity=(90,90)),replace(B,capacity=(90,90))),
                         ("EXACT_TIE_IN_MODEL",(0,0)))
    def test_incomparable_and_unmeasured(self):
        self.assertEqual(compare(A,replace(B,load_profile="other",cutoff_rule="other")),
                         ("INCOMPARABLE",("load_profile","cutoff_rule")))
        self.assertEqual(compare(A,replace(B,temperature=(2,22)))[0],"TEMPERATURE_NOT_SEPARATED")
        self.assertEqual(compare(B,A)[0],"TEMPERATURE_NOT_SEPARATED")
        self.assertEqual(compare(A,replace(B,capacity=None))[0],"UNMEASURED")
    def test_invalid(self):
        for b in (replace(B,boundary=" "),replace(B,capacity=(True,1)),
                  replace(B,capacity=(10,9)),replace(B,temperature=(2,-2))):
            with self.assertRaises(ValueError): compare(A,b)
if __name__=="__main__":
    unittest.main()
