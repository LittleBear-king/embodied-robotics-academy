"""Synthetic peak voltage and interval budgets; no hardware access."""
from fractions import Fraction as F
from dataclasses import dataclass
import unittest

@dataclass(frozen=True)
class Window:
    voc: tuple
    load: tuple
    resistance: tuple
    extra: tuple | None

def estimate(w, floor):
    def interval(x):
        return type(x) is tuple and len(x)==2 and all(type(z) is int and z>=0 for z in x) and x[0]<=x[1]
    if (type(floor) is not int or floor<0 or
        not all(interval(x) for x in (w.voc,w.load,w.resistance)) or
        (w.extra is not None and not interval(w.extra))):
        raise ValueError("invalid voltage budget")
    if w.extra is None: return "UNMEASURED",None
    v,i,r,d=w.voc,w.load,w.resistance,w.extra
    # mA * mOhm -> uV. The other voltage fields are mV.
    low=F(v[0]-d[1])-F(i[1]*r[1],1000)
    high=F(v[1]-d[0])-F(i[0]*r[0],1000)
    return ("PASS" if low>=floor else "FAIL" if high<floor else "INDETERMINATE",
            (low,high,low-floor,high-floor))

class Cases(unittest.TestCase):
    def test_baseline_and_peak(self):
        self.assertEqual(estimate(Window((3700,3700),(0,0),(200,200),(0,0)),3600),
                         ("PASS",(3700,3700,100,100)))
        self.assertEqual(estimate(Window((3700,3700),(500,500),(200,200),(0,0)),3600),
                         ("PASS",(3600,3600,0,0)))
        self.assertEqual(estimate(Window((3700,3700),(505,505),(200,200),(0,0)),3600),
                         ("FAIL",(3599,3599,-1,-1)))
    def test_ranges_and_unmeasured(self):
        w=Window((3690,3710),(490,510),(180,220),(0,8))
        self.assertEqual(estimate(w,3600),
                         ("INDETERMINATE",(F(17849,5),F(18109,5),F(-151,5),F(109,5))))
        self.assertEqual(estimate(Window(w.voc,w.load,w.resistance,None),3600),("UNMEASURED",None))
    def test_invalid(self):
        for w in [Window((3000,2999),(0,0),(0,0),(0,0)),
                  Window((True,2999),(0,0),(0,0),(0,0)),
                  Window((3000,3000),(0,1),(0,0),(-1,0))]:
            with self.assertRaises(ValueError): estimate(w,3600)
if __name__=="__main__":
    unittest.main()
