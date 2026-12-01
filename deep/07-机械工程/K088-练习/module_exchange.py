"""Synthetic interface cross-check, not a 2804 specification or actual compatibility."""
from dataclasses import dataclass,replace
from fractions import Fraction as Q
import sys
import unittest

KEYS=("envelope","bearing","workpoint","thermal")

@dataclass(frozen=True)
class Candidate:
    label:str
    scope:str
    envelope:tuple[int,int] | None
    bearing:tuple[str,str] | None
    workpoint:tuple[Q,Q,str] | None
    thermal:tuple[Q,str] | None

A=Candidate("concept-a","toy-assembly-r1",(10,7),("seat-left","seat-right"),
            (Q(2),Q(3),"continuous-paper"),(Q(15),"same-paper-window"))
B=Candidate("concept-b","toy-assembly-r1",(9,9),("seat-left","seat-offset"),
            (Q(4),Q(5),"brief-paper"),None)

def compare(c,scope="toy-assembly-r1"):
    if c.scope!=scope: return {k:"different paper contract" for k in KEYS}
    e=c.envelope
    a="unknown" if e is None else ("match" if e[0]<=10 and e[1]<=7 else "conflict")
    b="unknown" if c.bearing is None else ("match" if c.bearing==("seat-left","seat-right") else "conflict")
    w=c.workpoint
    k="unknown" if w is None or w[2]!="continuous-paper" else ("match" if w[0]>=2 and w[1]>=3 else "conflict")
    h=c.thermal
    t="unknown" if h is None or h[1]!="same-paper-window" else ("match" if h[0]<=15 else "conflict")
    return dict(zip(KEYS,(a,b,k,t)))

def paper_power(point): return point[0]*point[1]

def card(c):
    return {"id":c.label,"roles":compare(c),"physical_swap":False}

class Tests(unittest.TestCase):
    def test_independent_dimension_table(self):
        self.assertEqual(compare(A),{k:"match" for k in KEYS})
        self.assertEqual(compare(B),dict(zip(KEYS,("conflict","conflict","unknown","unknown"))))
        self.assertFalse(card(A)["physical_swap"])
    def test_smaller_width_not_envelope_equivalence(self):
        self.assertEqual(compare(replace(B,envelope=(9,7)))["envelope"],"match")
        self.assertEqual(compare(replace(B,envelope=(11,5)))["envelope"],"conflict")
    def test_peak_cannot_substitute_same_torque_speed_at_duration(self):
        self.assertGreater(paper_power(B.workpoint),paper_power(A.workpoint))
        self.assertEqual(compare(replace(A,workpoint=(*A.workpoint[:2],"brief-paper")))["workpoint"],"unknown")
    def test_thermal_window_not_cell_value(self):
        self.assertEqual(compare(replace(A,thermal=(Q(1),"other")))["thermal"],"unknown")
        self.assertEqual(compare(replace(A,thermal=(Q(16),"same-paper-window")))["thermal"],"conflict")
    def test_wrong_revision_does_not_inherit(self):
        self.assertEqual(set(compare(A,"toy-assembly-r2").values()),{"different paper contract"})

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for c in (A,B): print(card(c),"nominal multiplication only",paper_power(c.workpoint))
        print("Toy values only; no actual dimensions, ratings, purchase, manufacturing, or substitution.")
    else: sys.exit("use --test or no argument")
