"""Paper-only cutoff and permission state machine; no battery control."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
import unittest

@dataclass(frozen=True)
class State:
    remaining:int
    phase:str="RUNNING"
    retries:int=0

def step(s,event,voc,load,loss,charge,minimum=3600,release=3750,cap=1):
    for n in (s.remaining,s.retries,voc,load,loss,charge,minimum,release,cap):
        if type(n) is not int or n<0: raise ValueError("nonnegative integer required")
    if s.phase not in {"RUNNING","CUTOFF","RECOVERED","BLOCKED"} or release<=minimum:
        raise ValueError("invalid policy or state")
    if event not in {"DEMAND","REST","PERMIT"}:
        raise ValueError("unknown event")
    if (event=="DEMAND" and not charge) or (event!="DEMAND" and (load or charge)):
        raise ValueError("inconsistent event fields")
    v=F(voc)-F(load*loss,1000)
    if s.phase=="BLOCKED": return s,"NO_ACTION",v
    if event=="REST":
        if s.phase in {"CUTOFF","RECOVERED"}:
            return replace(s,phase="RECOVERED" if v>=release else "CUTOFF"),"REST_OBSERVED",v
        return s,"REST_OBSERVED",v
    if event=="PERMIT":
        if s.phase!="RECOVERED": return s,"NOT_ELIGIBLE",v
        if s.retries>=cap: return replace(s,phase="BLOCKED"),"LIMIT",v
        if v<release: return replace(s,phase="CUTOFF"),"NOT_ELIGIBLE",v
        return replace(s,phase="RUNNING",retries=s.retries+1),"PERMISSION_ONLY",v
    if s.phase!="RUNNING": return s,"NO_ACTION",v
    if v<minimum: return replace(s,phase="CUTOFF"),"VOLTAGE",v
    if s.remaining<charge: return replace(s,phase="BLOCKED"),"CHARGE_BUDGET",v
    return replace(s,remaining=s.remaining-charge),"DELIVERED_MODEL",v

class Cases(unittest.TestCase):
    def test_loaded_boundary(self):
        s=State(80)
        self.assertEqual(step(s,"DEMAND",3700,500,200,7),(State(73),"DELIVERED_MODEL",3600))
        self.assertEqual(step(s,"DEMAND",3700,505,200,7),(State(80,"CUTOFF"),"VOLTAGE",3599))
    def test_rebound_is_not_resumption(self):
        s=State(80,"CUTOFF")
        s,tag,_=step(s,"REST",3750,0,200,0)
        self.assertEqual((s.phase,tag),("RECOVERED","REST_OBSERVED"))
        self.assertEqual(step(s,"DEMAND",3750,755,200,7)[1],"NO_ACTION")
        s,tag,_=step(s,"PERMIT",3750,0,200,0)
        self.assertEqual((s.remaining,s.retries,tag),(80,1,"PERMISSION_ONLY"))
        s,tag,v=step(s,"DEMAND",3750,755,200,7)
        self.assertEqual((s.remaining,s.phase,tag,v),(80,"CUTOFF","VOLTAGE",3599))
        s,_,_=step(s,"REST",3800,0,200,0)
        self.assertEqual(step(s,"PERMIT",3800,0,200,0)[1],"LIMIT")
    def test_errors_and_budget(self):
        self.assertEqual(step(State(1),"DEMAND",3800,100,200,2)[1],"CHARGE_BUDGET")
        self.assertEqual(step(State(3,"CUTOFF"),"REST",3749,0,200,0)[0].phase,"CUTOFF")
        for args in [("REST",3800,1,200,0),("DEMAND",3800,1,200,0),
                     ("PERMIT",3800,0,-1,0),("DEMAND",3800,True,200,1)]:
            with self.assertRaises(ValueError): step(State(2),*args)

if __name__=="__main__":
    unittest.main()
