"""Synthetic signed power accounting, mW * ms -> microjoules."""
from dataclasses import dataclass
import unittest

@dataclass(frozen=True)
class Window:
    start:int
    end:int
    kind:str
    lower:int | None
    upper:int | None

def audit(windows,start,end):
    if any(type(x) is not int for x in (start,end)) or not 0<=start<end or not windows:
        raise ValueError("invalid target window")
    prev=start
    known=[0,0]
    missing=[0,0]
    gap_ms=0
    for w in windows:
        if (any(type(x) is not int for x in (w.start,w.end)) or
            w.start!=prev or not w.start<w.end<=end or w.kind not in {"OBSERVED","GAP"}):
            raise ValueError("intervals must form one ordered partition")
        lo,hi=w.lower,w.upper
        if (any(x is not None and type(x) is not int for x in (lo,hi)) or
            (w.kind=="OBSERVED" and None in (lo,hi)) or
            (None not in (lo,hi) and lo>hi)):
            raise ValueError("invalid power bound")
        dt=w.end-w.start; prev=w.end
        row=known if w.kind=="OBSERVED" else missing
        if w.kind=="GAP": gap_ms+=dt
        for j,x in enumerate((lo,hi)):
            row[j]=None if x is None or row[j] is None else row[j]+dt*x
    if prev!=end: raise ValueError("unmarked end gap")
    total=tuple(None if g is None else k+g for k,g in zip(known,missing))
    label=("UNBOUNDED_UPPER_AND_LOWER" if total==(None,None) else
           "NO_UPPER" if total[1] is None else "NO_LOWER" if total[0] is None
           else "BOUNDED_GAPS" if gap_ms else "OBSERVED_MODEL")
    return label,(tuple(known),tuple(missing),total,gap_ms)

class Cases(unittest.TestCase):
    def test_signed_and_bounded(self):
        wc=[Window(0,3,"OBSERVED",4,4),Window(3,5,"GAP",-7,6),
            Window(5,6,"OBSERVED",-2,-2)]
        self.assertEqual(audit(wc,0,6),("BOUNDED_GAPS",((10,10),(-14,12),(-4,22),2)))
    def test_independent_missing_sides(self):
        self.assertEqual(audit([Window(0,2,"GAP",-3,None)],0,2),
                         ("NO_UPPER",((0,0),(-6,None),(-6,None),2)))
        self.assertEqual(audit([Window(0,2,"GAP",None,-2)],0,2)[0],"NO_LOWER")
        self.assertEqual(audit([Window(0,2,"GAP",None,None)],0,2)[0],"UNBOUNDED_UPPER_AND_LOWER")
    def test_partition(self):
        self.assertEqual(audit([Window(0,2,"OBSERVED",0,0)],0,2)[0],"OBSERVED_MODEL")
        for w in ([Window(0,1,"OBSERVED",1,1),Window(0,2,"GAP",0,1)],
                  [Window(1,2,"GAP",0,1)], [Window(0,1,"GAP",0,1)],
                  [Window(0,2,"OBSERVED",None,1)],
                  [Window(0,2,"GAP",True,3)]):
            with self.assertRaises(ValueError): audit(w,0,2)
if __name__=="__main__": unittest.main()
