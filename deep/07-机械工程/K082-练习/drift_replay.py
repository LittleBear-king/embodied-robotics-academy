"""Synthetic center/span bookkeeping, not a real wear test or diagnosis."""
from dataclasses import dataclass,replace
from fractions import Fraction as Q
import sys
import unittest

@dataclass(frozen=True)
class Pair:
    state:str
    revision:str
    reference:str
    temperature:int | None
    low:int | None
    high:int | None

BASE=Pair("before","paper-a","mark-1",20,3,5)
WARM=Pair("warm","paper-a","mark-1",30,5,7)
RETURN=Pair("returned","paper-a","mark-1",20,2,6)
RECOVER=replace(RETURN,low=3,high=5)

def measures(r):
    if r.low is None or r.high is None: return None
    if r.low>r.high: raise ValueError("ordered paper branch endpoints required")
    return Q(r.low+r.high,2),r.high-r.low

def compare(ref,row,allow_warm=False):
    if (ref.reference,ref.revision)!=(row.reference,row.revision):
        return "other identity",None
    if ref.temperature is None or row.temperature is None: return "unrecorded temperature",None
    if ref.temperature!=row.temperature and not allow_warm: return "temperature mismatch",None
    a,b=measures(ref),measures(row)
    if a is None or b is None: return "branch observation missing",None
    return ("different paper temperature, descriptive only" if ref.temperature!=row.temperature else
            "same paper temperature, observation only"),(b[0]-a[0],b[1]-a[1])

class Tests(unittest.TestCase):
    def test_independent_pair_coordinates(self):
        self.assertEqual(measures(BASE),(Q(4),2))
        self.assertEqual(measures(WARM),(Q(6),2))
        self.assertEqual(measures(RETURN),(Q(4),4))
    def test_hot_shift_not_permanent_from_hot_record(self):
        self.assertEqual(compare(BASE,WARM),("temperature mismatch",None))
        self.assertEqual(compare(BASE,WARM,True)[1],(Q(2),0))
    def test_same_center_can_hide_span_change(self):
        self.assertEqual(compare(BASE,RETURN)[1],(Q(0),2))
        self.assertEqual(compare(BASE,RECOVER)[1],(Q(0),0))
    def test_states_retain_missing_and_identity(self):
        self.assertEqual(compare(BASE,replace(RETURN,reference="other"))[0],"other identity")
        self.assertEqual(compare(BASE,replace(RETURN,temperature=None))[0],"unrecorded temperature")
        self.assertEqual(compare(BASE,replace(RETURN,high=None))[0],"branch observation missing")
    def test_invalid_endpoint_does_not_become_negative_wear(self):
        with self.assertRaises(ValueError): measures(replace(RETURN,low=7))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for row in (BASE,WARM,RETURN,RECOVER): print(row.state,measures(row),compare(BASE,row,True))
        print("Fictional traces. No measured material, wear, lifetime, maintenance, or safety inference.")
    else: sys.exit("use --test or no argument")
