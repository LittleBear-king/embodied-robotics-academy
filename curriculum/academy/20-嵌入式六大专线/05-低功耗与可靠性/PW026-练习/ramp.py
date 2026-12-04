"""Synthetic discrete startup records; every row covers one complete tick."""
from dataclasses import dataclass
import unittest

@dataclass(frozen=True)
class Tick:
    core: tuple
    io: tuple
    clock: str

def audit(rows, hold, core_min=3000, io_min=1800):
    def integer(x): return type(x) is int and x >= 0
    def good_range(x):
        return type(x) is tuple and len(x)==2 and all(map(integer,x)) and x[0]<=x[1]
    if not all(map(integer,(hold,core_min,io_min))) or not hold:
        raise ValueError("invalid startup policy")
    if not rows: return "NO_WINDOW", None, None
    fast=slow=0
    earliest=latest=None
    for end, row in enumerate(rows,1):
        if (not good_range(row.core) or not good_range(row.io)
            or row.clock not in {"INVALID","UNKNOWN","VALID"}):
            raise ValueError("invalid tick")
        possible=row.core[1]>=core_min and row.io[1]>=io_min and row.clock!="INVALID"
        guaranteed=row.core[0]>=core_min and row.io[0]>=io_min and row.clock=="VALID"
        fast=fast+1 if possible else 0
        slow=slow+1 if guaranteed else 0
        if earliest is None and fast>=hold: earliest=end
        if latest is None and slow>=hold: latest=end
    return ("GUARANTEED" if latest is not None else
            "POSSIBLE_ONLY" if earliest is not None else "NOT_RELEASED",earliest,latest)

def t(core, io=(1800,1800), clock="VALID"):
    return Tick(core,io,clock)

class Cases(unittest.TestCase):
    def test_edges_and_restart(self):
        rows=[t((2999,2999)),t((3000,3000)),t((2999,2999)),
              t((3000,3000)),t((3001,3001))]
        self.assertEqual(audit(rows,2),("GUARANTEED",5,5))
        self.assertEqual(audit(rows[:-1],2),("NOT_RELEASED",None,None))
        self.assertEqual(audit(rows,1),("GUARANTEED",2,2))
    def test_uncertain_tracks_and_false_clock(self):
        rows=[t((2999,3000)),t((3000,3001)),t((3000,3001))]
        self.assertEqual(audit(rows,2),("GUARANTEED",2,3))
        self.assertEqual(audit(rows[:-1],2),("POSSIBLE_ONLY",2,None))
        failed=[t((3000,3000),clock="INVALID"),t((3000,3000),(1799,1799)),
                t((3000,3000),clock="UNKNOWN")]
        self.assertEqual(audit(failed,1),("POSSIBLE_ONLY",3,None))
        self.assertEqual(audit(failed,2),("NOT_RELEASED",None,None))
    def test_zero_window_and_bad_inputs(self):
        self.assertEqual(audit([],1),("NO_WINDOW",None,None))
        for rows,hold in [([t((3000,2999))],1),([t((True,3000))],1),
                          ([t((3000,3000),clock="TOGGLES")],1),([],0)]:
            with self.assertRaises(ValueError): audit(rows,hold)

if __name__=="__main__":
    unittest.main()
