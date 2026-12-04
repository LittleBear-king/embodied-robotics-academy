"""Synthetic converter traces. No hardware dependencies."""
from fractions import Fraction as F
from dataclasses import dataclass
import unittest

@dataclass(frozen=True)
class Segment:
    ticks:int
    output:int
    input:int
    ripple:int

def replay(rows, limit, transitions=0):
    if any(type(x) is not int or x<0 for x in (limit,transitions)):
        raise ValueError("invalid limits")
    if not rows: return "NO_EVIDENCE", None
    output=0
    incoming=transitions
    for r in rows:
        if (any(type(x) is not int or x<0 for x in (r.ticks,r.output,r.input,r.ripple))
                or r.ticks==0 or r.input<r.output):
            raise ValueError("invalid segment")
        output+=r.ticks*r.output
        incoming+=r.ticks*r.input
    if any(r.ripple>limit for r in rows): return "RIPPLE_OVER", None
    return "QUALIFIED", (output,incoming,F(output,incoming) if incoming else None)

class Tests(unittest.TestCase):
    def test_crossing_and_cycle(self):
        burst=[Segment(99,1,3,24),Segment(1,100,126,17)]
        fixed=[Segment(99,1,7,9),Segment(1,100,116,8)]
        self.assertEqual(replay(burst,24,8),("QUALIFIED",(199,431,F(199,431))))
        self.assertEqual(replay(fixed,24),("QUALIFIED",(199,809,F(199,809))))
        self.assertEqual(replay(burst,23,8),("RIPPLE_OVER",None))
    def test_evidence_edges(self):
        self.assertEqual(replay([],10),("NO_EVIDENCE",None))
        self.assertEqual(replay([Segment(1,0,0,0)],0),("QUALIFIED",(0,0,None)))
        self.assertEqual(replay([Segment(1,0,5,0)],0),("QUALIFIED",(0,5,F(0))))
        for row in [Segment(0,1,2,0),Segment(1,3,2,0),Segment(1,1,2,True)]:
            with self.assertRaises(ValueError): replay([row],10)
if __name__=="__main__": unittest.main()
