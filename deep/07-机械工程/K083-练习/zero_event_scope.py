"""Exact zero-event paper bound. No physical observations or production claims."""
from dataclasses import dataclass,replace
import math
import sys
import unittest

@dataclass(frozen=True)
class Exposure:
    unit:str
    frame:int
    scope:str
    failure:bool | None

SCOPE="paper-r1"
ROWS=tuple(Exposure(f"unit{i}",frame,SCOPE,False) for i in range(3) for frame in range(100))

def upper(n,alpha):
    if type(n)!=int or n<=0 or not math.isfinite(alpha) or not 0<alpha<1:
        raise ValueError("positive count and a predeclared tail probability")
    return -math.expm1(math.log(alpha)/n)

def audit(rows,declared_units, scope, independent_assumed=False, alpha=.05):
    if not independent_assumed: return "independence not established",None
    if not declared_units or len(set(declared_units))!=len(declared_units):
        raise ValueError("declare a unique nonempty unit list")
    seen=set()
    results={}
    for row in rows:
        if row.scope!=scope: continue
        if row.unit not in declared_units or (row.unit,row.frame) in seen:
            raise ValueError("unknown or duplicated paper observation")
        seen.add((row.unit,row.frame))
        results.setdefault(row.unit,[]).append(row.failure)
    if any(x is True for seq in results.values() for x in seq):
        return "zero-event method not applicable",None
    if any(unit not in results or any(x is not False for x in results[unit]) for unit in declared_units):
        return "missing unit or unresolved outcome",None
    return "fictional upper limit only",upper(len(declared_units),alpha)

class Tests(unittest.TestCase):
    def test_independent_half(self):
        p=upper(3,1/8)
        self.assertAlmostEqual(p,.5)
        self.assertAlmostEqual((1-p)**3,1/8)
    def test_fifty_nine_for_five_percent(self):
        self.assertGreater(upper(58,.05),.05)
        self.assertLessEqual(upper(59,.05),.05)
    def test_repeated_frames_never_add_units(self):
        x=audit(ROWS,("unit0","unit1","unit2"),SCOPE,True)
        self.assertEqual(x[1],upper(3,.05))
        self.assertLess(upper(300,.05),.01)
    def test_unknown_and_no_independence(self):
        self.assertIsNone(audit(ROWS,("unit0","unit1","unit2"),SCOPE)[1])
        self.assertIsNone(audit(ROWS,("unit0","unit1","unit2","unit3"),SCOPE,True)[1])
        self.assertIsNone(audit((replace(ROWS[0],failure=None),*ROWS[1:]),("unit0","unit1","unit2"),SCOPE,True)[1])
    def test_nonzero_and_duplicates(self):
        self.assertIn("not applicable",audit((replace(ROWS[0],failure=True),*ROWS[1:]),
                      ("unit0","unit1","unit2"),SCOPE,True)[0])
        with self.assertRaises(ValueError): audit((*ROWS,ROWS[0]),("unit0","unit1","unit2"),SCOPE,True)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print(audit(ROWS,("unit0","unit1","unit2"),SCOPE,True))
        print("59 units paper upper",upper(59,.05))
        print("No actual independence, fault rate, lifetime, or qualification established.")
    else: sys.exit("use --test or no argument")
