"""Synthetic charge-coordinate integration. mAh * mV = µWh."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest

@dataclass(frozen=True)
class Segment:
    charge: int
    first: int
    last: int
    efficiency_permille: int

def estimate(rows, cutoff, shape):
    def nonneg(v): return type(v) is int and v>=0
    if not nonneg(cutoff) or shape not in {"LINEAR","STAIR"}:
        raise ValueError("invalid policy")
    for s in rows:
        if (not all(map(nonneg,(s.charge,s.first,s.last,s.efficiency_permille)))
            or not s.charge or s.last>s.first or s.efficiency_permille>1000):
            raise ValueError("invalid segment")
    if not rows: return ("NO_WINDOW",None)
    q=energy=load=F(0)
    verdict="END_OF_TRACE"
    for s in rows:
        if s.first<cutoff:
            verdict="CUTOFF"
            break
        dq=F(s.charge)
        end=s.first if shape=="STAIR" else s.last
        if end<cutoff:
            dq*=F(s.first-cutoff,s.first-end)
            end=cutoff
            verdict="CUTOFF"
        part=dq*F(s.first+end,2)
        q+=dq
        energy+=part
        load+=part*F(s.efficiency_permille,1000)
        if verdict=="CUTOFF":break
    return verdict,(q,energy,load)

class Cases(unittest.TestCase):
    def test_modes_and_crossing(self):
        rows=[Segment(100,4000,3800,900),Segment(100,3800,3400,800)]
        self.assertEqual(estimate(rows,3600,"LINEAR"),("CUTOFF",(150,575000,499000)))
        self.assertEqual(estimate(rows,3600,"STAIR"),("END_OF_TRACE",(200,780000,664000)))
    def test_exact_edges_and_no_resume(self):
        rows=[Segment(1,3600,3599,1000),Segment(1,4000,4000,1000)]
        self.assertEqual(estimate(rows,3600,"LINEAR"),("CUTOFF",(0,0,0)))
        self.assertEqual(estimate([Segment(1,3601,3600,1000)],3600,"LINEAR"),
                         ("END_OF_TRACE",(1,F(7201,2),F(7201,2))))
        self.assertEqual(estimate([Segment(2,3601,3598,333)],3600,"LINEAR")[1][0],F(2,3))
        self.assertEqual(estimate([],3600,"STAIR"),("NO_WINDOW",None))
    def test_invalid_and_zero_efficiency(self):
        self.assertEqual(estimate([Segment(1,3600,3600,0)],3600,"LINEAR")[1],(1,3600,0))
        for s in [Segment(0,4000,3900,1000),Segment(1,3900,4000,900),
                  Segment(1,3900,3900,1001),Segment(True,3900,3900,0)]:
            with self.assertRaises(ValueError): estimate([s],3600,"LINEAR")

if __name__=="__main__":
    unittest.main()
