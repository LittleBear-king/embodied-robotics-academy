"""Causal snapshot contract for a simulated robot. No dependencies or hardware."""
from dataclasses import dataclass, replace
from math import isfinite
import unittest
@dataclass(frozen=True)
class Event:
    name: str
    sampled: int
    arrived: int
    value: float
    unit: str

# Source clocks already mapped to common monotonic ms; commanded velocity is a request, not a measured speed.
SCHEMA = (("body_pitch","rad",30,1.6),("cmd_speed","m/s",100,1.0))
def snapshot(events, tick):
    out=[]
    for name,unit,ttl,scale in SCHEMA:
        eligible=[]
        for e in events:
            if e.name!=name or e.arrived>tick: continue
            if e.sampled>e.arrived: raise ValueError("clock order")
            if e.unit!=unit or not isfinite(e.value): raise ValueError("unit/value")
            if tick-e.sampled<=ttl: eligible.append(e)
        if not eligible: out.extend((0.0,0.0,1.0)); continue
        key=max((e.sampled,e.arrived) for e in eligible)
        final=[e for e in eligible if (e.sampled,e.arrived)==key]
        if len(set(e.value for e in final))!=1: raise ValueError("conflicting duplicate")
        e=final[0]; out.extend((max(-1,min(1,e.value/scale)),1.0,(tick-e.sampled)/ttl))
    return tuple(out)
def packet():
    return [Event("body_pitch",80,90,0.16,"rad"), Event("cmd_speed",60,61,0.5,"m/s"),
            Event("foot_force_true",95,96,120,"N"), Event("fall_next_tick",100,100,1,"bool"),
            Event("body_pitch",99,105,0.64,"rad")]
class Tests(unittest.TestCase):
    def test_hand(self):
        actual=snapshot(packet(),100); expected=(0.1,1.0,2/3,0.5,1.0,0.4)
        self.assertEqual(len(actual),len(expected))
        for a,b in zip(actual,expected): self.assertAlmostEqual(a,b)
    def test_privileged_twins(self):
        p=packet(); other=p[:2]+[replace(e,value=-99) for e in p[2:]]
        self.assertEqual(snapshot(p,100),snapshot(other,100))
    def test_legal_change(self):
        p=packet(); p[0]=replace(p[0],value=-0.32)
        self.assertNotEqual(snapshot(p,100),snapshot(packet(),100))
    def test_stale(self):
        self.assertEqual(snapshot(packet(),140)[:3],(0,0,1))
    def test_permutation(self):
        self.assertEqual(snapshot(packet(),100),snapshot(packet()[::-1],100))
    def test_units(self):
        with self.assertRaises(ValueError): snapshot([replace(packet()[0],unit="deg")],100)
    def test_clock(self):
        with self.assertRaises(ValueError): snapshot([replace(packet()[0],sampled=95)],100)
    def test_conflict(self):
        p=packet()
        with self.assertRaises(ValueError): snapshot(p+[replace(p[0],value=0.21)],100)
    def test_late_arrival(self):
        self.assertAlmostEqual(snapshot(packet(),105)[0],0.4)
    def test_clip(self):
        self.assertEqual(snapshot([replace(packet()[0],value=4)],100)[0],1)
if __name__=="__main__":
    print("actor@100",snapshot(packet(),100))
    print("actor@105",snapshot(packet(),105))
    unittest.main()
