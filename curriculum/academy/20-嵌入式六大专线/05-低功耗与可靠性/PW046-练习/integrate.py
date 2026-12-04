"""Synthetic signed power in mW, time in ms, energy in microjoules."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest

@dataclass(frozen=True)
class Segment:
    left:int
    right:int
    mode:str
    values:tuple | None = None

def integrate(rows, start, stop):
    if not rows or any(type(i) is not int for i in (start,stop)) or start>=stop:
        raise ValueError("invalid window")
    pos=start
    measured=F(0)
    uncertainty=[F(0),F(0)]
    gaps=[]
    for r in rows:
        if (any(type(i) is not int for i in (r.left,r.right)) or r.left!=pos or
                not r.left<r.right<=stop):
            raise ValueError("not one ordered partition")
        dt=r.right-r.left
        pos=r.right
        a=r.values
        if r.mode=="LINEAR":
            if type(a) is not tuple or len(a)!=2 or any(type(x) is not int for x in a):
                raise ValueError("missing endpoints")
            measured+=F(dt*(a[0]+a[1]),2)
        elif r.mode in {"BOUNDED","GAP"}:
            if (r.mode=="GAP" and a is not None or r.mode=="BOUNDED" and
                (type(a) is not tuple or len(a)!=2 or any(type(x) is not int for x in a)
                 or a[0]>a[1])):
                raise ValueError("invalid bound")
            gaps.append((r.left,r.right,r.mode))
            for k in range(2):
                uncertainty[k]=None if a is None or uncertainty[k] is None else uncertainty[k]+dt*a[k]
        else:
            raise ValueError("unsupported shape")
    if pos!=stop: raise ValueError("unmarked trailing interval")
    bounds=tuple(None if v is None else measured+v for v in uncertainty)
    return ("UNKNOWN" if None in bounds else "BOUNDED" if gaps else "EXACT_MODEL",
            measured,bounds,tuple(gaps))

class Cases(unittest.TestCase):
    def test_irregular_signed(self):
        q=[Segment(0,1,"LINEAR",(2,4)),Segment(1,4,"LINEAR",(4,-2)),
           Segment(4,6,"LINEAR",(-2,-2))]
        self.assertEqual(integrate(q,0,6),("EXACT_MODEL",2,(2,2),()))
        self.assertEqual(integrate([Segment(0,1,"LINEAR",(1,2))],0,1)[1],F(3,2))
    def test_nonlinear_and_gaps(self):
        a=Segment(0,1,"LINEAR",(2,4))
        self.assertEqual(integrate([a,Segment(1,4,"BOUNDED",(-2,4))],0,4),
                         ("BOUNDED",3,(-3,15),((1,4,"BOUNDED"),)))
        self.assertEqual(integrate([a,Segment(1,4,"GAP")],0,4),
                         ("UNKNOWN",3,(None,None),((1,4,"GAP"),)))
    def test_partition_and_mode(self):
        for r in [Segment(0,2,"BOUNDED",(3,1)),Segment(1,2,"LINEAR",(1,2)),
                  Segment(0,1,"LINEAR",(1,2)),Segment(0,2,"INTERPOLATE",(1,2)),
                  Segment(0,2,"LINEAR",(1,True))]:
            with self.assertRaises(ValueError): integrate([r],0,2)
if __name__=="__main__":
    unittest.main()
