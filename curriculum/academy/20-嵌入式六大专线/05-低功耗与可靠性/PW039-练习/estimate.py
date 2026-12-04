"""Synthetic support sets for voltage lookup and charge counting."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest

@dataclass(frozen=True)
class Candidate:
    percent:int
    voltage:tuple

def reconcile(reading, candidates, initial, spent, capacity):
    def box(x):
        return (type(x) is tuple and len(x)==2 and
                all(type(z) is int and z>=0 for z in x) and x[0]<=x[1])
    for x in (reading,initial,spent,capacity):
        if x is not None and not box(x): raise ValueError("invalid observation")
    for c in candidates:
        if type(c.percent) is not int or not 0<=c.percent<=100 or not box(c.voltage):
            raise ValueError("invalid lookup candidate")
    if capacity is not None and capacity[0]<=0: raise ValueError("nonpositive capacity")
    if any(x is None for x in (reading,initial,spent,capacity)) or not candidates:
        return "UNMEASURED",None
    by_v=tuple(sorted({c.percent for c in candidates
                       if c.voltage[0]<=reading[1] and reading[0]<=c.voltage[1]}))
    remaining=(initial[0]-spent[1],initial[1]-spent[0])
    scaled=[F(100*q,c) for q in remaining for c in capacity]
    raw=(min(scaled),max(scaled))
    by_q=(max(0,raw[0]),min(100,raw[1]))
    admissible=tuple(x for x in by_v if by_q[0]<=x<=by_q[1])
    status="DISJOINT" if not admissible else "ONE_GRID_STATE" if len(admissible)==1 else "MULTIPLE_GRID_STATES"
    return status,(by_v,raw,admissible)

class Cases(unittest.TestCase):
    def test_same_v_and_intersection(self):
        xs=[Candidate(40,(3599,3600)),Candidate(65,(3600,3601)),Candidate(90,(3800,3810))]
        self.assertEqual(reconcile((3600,3600),xs,(45,70),(0,0),(100,100)),
                         ("ONE_GRID_STATE",((40,65),(45,70),(65,))))
        self.assertEqual(reconcile((3600,3600),xs,(40,65),(0,0),(100,100))[0],
                         "MULTIPLE_GRID_STATES")
        self.assertEqual(reconcile((3600,3600),xs,(80,90),(0,0),(100,100))[0],"DISJOINT")
    def test_capacity_and_missing(self):
        xs=[Candidate(40,(3600,3600)),Candidate(50,(3600,3600))]
        self.assertEqual(reconcile((3600,3600),xs,(50,56),(10,10),(80,100)),
                         ("MULTIPLE_GRID_STATES",((40,50),(40,F(115,2)),(40,50))))
        self.assertEqual(reconcile((3600,3600),xs,None,(10,10),(80,100))[0],"UNMEASURED")
        self.assertEqual(reconcile((3600,3600),xs,(1,1),(2,2),(100,100))[0],"DISJOINT")
    def test_invalid(self):
        for x,q in [(Candidate(101,(1,2)),(1,1)),(Candidate(True,(1,2)),(1,1)),
                    (Candidate(3,(2,1)),(1,1)),(Candidate(5,(1,2)),(0,1))]:
            with self.assertRaises(ValueError): reconcile((1,1),[x],(1,2),(0,0),q)
if __name__=="__main__":
    unittest.main()
