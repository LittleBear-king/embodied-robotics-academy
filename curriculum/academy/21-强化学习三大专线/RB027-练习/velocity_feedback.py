from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Pos:
    tick:int
    received:int
    q:int
    source:str="paper-position"
    units:tuple=("ms","mrad")
    version:str="velocity-paper-v1"
    axis:str="paper-joint"
    epoch:int=1

@dataclass(frozen=True)
class Speed:
    left:int
    right:int
    received:int
    v:F|int
    source:str="paper-independent-speed"
    units:tuple=("ms","mrad/ms")
    version:str="velocity-paper-v1"
    axis:str="paper-joint"
    epoch:int=1

def identity(x):
    return (x.version=="velocity-paper-v1" and x.axis=="paper-joint"
            and type(x.epoch) is int and x.epoch==1)

def compare(a,b,now,witness=None):
    if type(now) is not int or now<0:
        return "INVALID",None,None,None,None
    if a is None or b is None:
        return "GAP_UNKNOWN",None,None,None,None
    if any(not identity(x) or x.source!="paper-position" or x.units!=("ms","mrad")
           or any(type(z) is not int for z in (x.tick,x.received,x.q))
           or not 0<=x.tick<=x.received for x in (a,b)) or a.tick>=b.tick:
        return "INVALID",None,None,None,None
    if max(a.received,b.received)>now:
        return "NOT_AVAILABLE",None,None,None,None
    if b.tick-a.tick>8:
        return "GAP_UNKNOWN",None,None,None,None
    age=now-b.tick
    secant=F(b.q-a.q,b.tick-a.tick)
    mid=F(a.tick+b.tick,2)
    if age>3:
        return "STALE",secant,mid,age,None
    if witness is None:
        return "ESTIMATE_ONLY",secant,mid,age,None
    if (not identity(witness) or witness.source!="paper-independent-speed"
            or witness.units!=("ms","mrad/ms")
            or any(type(t) is not int for t in (witness.left,witness.right,witness.received))
            or type(witness.v) not in (int,F)
            or (witness.left,witness.right)!=(a.tick,b.tick)
            or witness.received<witness.right):
        return "WITNESS_MISMATCH",secant,mid,age,None
    if witness.received>now:
        return "WITNESS_PENDING",secant,mid,age,None
    delta=secant-witness.v
    return ("AGREE" if delta==0 else "DISAGREE",secant,mid,age,delta)

A,B=Pos(2,3,8),Pos(6,7,12)
W=Speed(2,6,8,1)

class Checks(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(compare(A,B,8,W),("AGREE",1,4,2,0))
        self.assertEqual(compare(A,B,8,replace(W,v=2)),("DISAGREE",1,4,2,-1))
        self.assertEqual(compare(A,replace(B,q=8),8,replace(W,v=0)),("AGREE",0,4,2,0))

    def test_arrival_and_age(self):
        self.assertEqual(compare(A,B,6,W)[0],"NOT_AVAILABLE")
        self.assertEqual(compare(A,B,7,W),("WITNESS_PENDING",1,4,1,None))
        self.assertEqual(compare(A,B,9,W)[0],"AGREE")
        self.assertEqual(compare(A,B,10,W),("STALE",1,4,4,None))
        self.assertEqual(compare(A,replace(B,received=10),10,W)[0],"STALE")

    def test_gaps_and_direction(self):
        self.assertEqual(compare(A,None,8)[0],"GAP_UNKNOWN")
        self.assertEqual(compare(A,Pos(10,11,-8),11)[1],-2)
        self.assertEqual(compare(A,Pos(11,11,-8),11)[0],"GAP_UNKNOWN")
        self.assertEqual(compare(A,Pos(2,4,2),8)[0],"INVALID")

    def test_meta(self):
        for kw in (dict(epoch=2),dict(axis="other"),dict(q=True),dict(source="echo"),
                   dict(units=("s","rad")),dict(version="different")):
            self.assertEqual(compare(A,replace(B,**kw),8,W)[0],"INVALID")
        for kw in (dict(left=1),dict(right=7),dict(source="position-difference"),
                   dict(received=5),dict(epoch=2),dict(v=True)):
            self.assertEqual(compare(A,B,8,replace(W,**kw))[0],"WITNESS_MISMATCH")

    def test_same_ends_hidden_shape(self):
        # q=t and q=t+(t-2)(t-6), equal at times 2 and 6, slopes at 6 are 1 and 5.
        linear=lambda t:t
        curved=lambda t:t+(t-2)*(t-6)
        self.assertEqual(tuple(linear(t) for t in (2,6)),tuple(curved(t) for t in (2,6)))
        self.assertNotEqual(linear(5),curved(5))
        self.assertEqual(compare(A,B,8)[0],"ESTIMATE_ONLY")

    def test_grid(self):
        count=0
        for dt,start,dq,age in product(range(1,9),range(-4,5),range(-3,4),range(5)):
            a=Pos(1,1,start)
            b=Pos(1+dt,1+dt,start+dq)
            out=compare(a,b,b.tick+age)
            self.assertEqual(out[1]*dt,dq)
            self.assertEqual(out[2]*2,2+dt)
            self.assertEqual(out[0],"ESTIMATE_ONLY" if age<=3 else "STALE")
            count+=1
        self.assertEqual(count,2520)

def report():
    print("velocity-paper-v1; ms mrad mrad/ms; physical=UNVERIFIED")
    for name,now,w in (
        ("unavailable",6,W),("pending-witness",7,W),("available",8,W),
        ("wrong-value",8,replace(W,v=2)),("wrong-window",8,replace(W,left=1)),
        ("no-witness",8,None),("stale",10,W),
    ):
        print(name,compare(A,B,now,w))
    print("grid=2520; fields=status,secant,midpoint-label,end-age,observed-delta")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
