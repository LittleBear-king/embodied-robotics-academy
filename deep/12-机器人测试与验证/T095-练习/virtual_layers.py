"""Compare synthetic layer evidence only; no real simulator, HIL or site task."""
from dataclasses import dataclass,replace
from fractions import Fraction as Q
import sys
import unittest

@dataclass(frozen=True)
class Row:
    layer: str
    candidate: str
    contract: str
    unit: str
    role: str
    interval: tuple | None

BASE=Row("model","paper-a","finish-v1","toy-tick","goal-finish",(Q(4),Q(4)))
SIM=replace(BASE,layer="simulation",interval=(Q(4),Q(9,2)))
HIL=replace(BASE,layer="virtual-hil",interval=(Q(17,4),Q(19,4)))
FIELD=replace(BASE,layer="virtual-site",role="request-announced",interval=(Q(7,2),Q(4)))

def difference(base,row,tolerance=Q(1,2)):
    if not isinstance(tolerance,Q) or tolerance<0: raise ValueError("declare toy tolerance")
    if (base.candidate,base.contract,base.unit,base.role)!=(row.candidate,row.contract,row.unit,row.role):
        return "not comparable by identity, contract, unit or role",None
    for r in (base,row):
        if r.interval is None: return "independent observation missing",None
        if (len(r.interval)!=2 or any(not isinstance(x,Q) for x in r.interval)
            or r.interval[0]>r.interval[1]):
            raise ValueError("invalid exact comparison interval")
    lo=row.interval[0]-base.interval[1]
    hi=row.interval[1]-base.interval[0]
    state=("within paper tolerance" if -tolerance<=lo<=hi<=tolerance else
           "outside throughout paper difference" if lo>tolerance or hi< -tolerance
           else "paper difference straddles tolerance")
    return state,(lo,hi)

class Audit(unittest.TestCase):
    def test_three_different_reasons(self):
        self.assertEqual(difference(BASE,SIM),("within paper tolerance",(Q(0),Q(1,2))))
        self.assertEqual(difference(BASE,HIL),("paper difference straddles tolerance",(Q(1,4),Q(3,4))))
        self.assertIsNone(difference(BASE,FIELD)[1])
    def test_reordered_roles_mismatch_even_if_values_identical(self):
        self.assertIsNone(difference(BASE,replace(FIELD,interval=BASE.interval))[1])
        for field in ("candidate","unit","contract"):
            self.assertIn("not comparable",difference(BASE,replace(SIM,**{field:"other"}))[0])
    def test_independent_missing_and_outside_fail(self):
        self.assertIn("missing",difference(BASE,replace(SIM,interval=None))[0])
        self.assertEqual(difference(BASE,replace(SIM,interval=(Q(5),Q(6))))[0],
                         "outside throughout paper difference")
    def test_independent_corner_enumeration(self):
        for other in (SIM,HIL):
            expected=[b-a for a in SIM.interval for b in other.interval]
            self.assertEqual(difference(SIM,other)[1],(min(expected),max(expected)))
    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            difference(BASE,replace(SIM,interval=(Q(2),Q(1))))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for r in (SIM,HIL,FIELD): print(r.layer,difference(BASE,r))
        print("All layers are fictional; no real HIL or field evidence.")
    else: sys.exit("use --test or no argument")
