"""Exact artificial interval accounting. No device I/O, simulation or hardware."""
from dataclasses import dataclass, replace
from itertools import product, permutations
import json
import sys
import unittest

VERSION="paper-energy-impact-v1"
CLOCK="interval-counter-v1"
DT=10
BASE_FORCE=10

@dataclass(frozen=True)
class Bin:
    trial: str
    slot: int
    start_ms: int
    voltage_v: int | None
    bus_current_a: int | None
    normal_force_n: int | None
    clock: str=CLOCK
    version: str=VERSION

def row(trial,slot,v,i,f):
    return Bin(trial,slot,slot*DT,v,i,f)

def summarize(trial,rows,n=4):
    if type(n) is not int or n<1:
        raise ValueError("plan")
    data={}
    for r in rows:
        if (r.trial,r.clock,r.version)!=(trial,CLOCK,VERSION):
            raise ValueError("identity")
        if type(r.slot) is not int or not 0<=r.slot<n or r.slot in data:
            raise ValueError("slot")
        if type(r.start_ms) is not int or r.start_ms!=r.slot*DT:
            raise ValueError("time")
        if any(x is not None and type(x) is not int
               for x in (r.voltage_v,r.bus_current_a,r.normal_force_n)):
            raise ValueError("quantity")
        if (r.voltage_v is not None and r.voltage_v<0
            or r.normal_force_n is not None and r.normal_force_n<0):
            raise ValueError("quantity-range")
        data[r.slot]=r
    positive=returned=impulse=excess=0
    force_values=[]
    missing_e=[]
    missing_f=[]
    for s in range(n):
        r=data.get(s)
        if r is None or r.voltage_v is None or r.bus_current_a is None:
            missing_e.append(s)
        else:
            q=r.voltage_v*r.bus_current_a*DT
            positive+=max(q,0)
            returned+=max(-q,0)
        if r is None or r.normal_force_n is None:
            missing_f.append(s)
        else:
            f=r.normal_force_n
            force_values.append(f)
            impulse+=f*DT
            excess+=max(f-BASE_FORCE,0)*DT
    return dict(energy=dict(known_positive_mj=positive,known_return_mj=returned,
                            net_mj=None if missing_e else positive-returned,
                            missing_slots=missing_e),
                force=dict(known_impulse_mn_s=impulse,known_excess_mn_s=excess,
                           known_peak_n=max(force_values,default=None),
                           complete_impulse_mn_s=None if missing_f else impulse,
                           missing_slots=missing_f))

A=tuple(row("A",k,12,i,f) for k,(i,f) in enumerate(((2,50),(-1,20),(1,0),(0,0))))
B=tuple(row("B",k,12,i,f) for k,(i,f) in enumerate(((2,50),(-2,50),(2,0),(0,0))))

def report():
    return dict(contract=VERSION, clock=CLOCK, dt_ms=DT, baseline_n=BASE_FORCE,
                A=summarize("A",A),B=summarize("B",B),
                missing_voltage_A=summarize("A",A[:1]+(replace(A[1],voltage_v=None),)+A[2:]))

class Verify(unittest.TestCase):
    def test_same_aggregates_not_same_details(self):
        r=report()
        a,b=r["A"],r["B"]
        self.assertEqual((a["energy"]["net_mj"],b["energy"]["net_mj"]),(240,240))
        self.assertEqual((a["energy"]["known_positive_mj"],b["energy"]["known_positive_mj"]),(360,480))
        self.assertEqual((a["energy"]["known_return_mj"],b["energy"]["known_return_mj"]),(120,240))
        self.assertEqual((a["force"]["known_peak_n"],b["force"]["known_peak_n"]),(50,50))
        self.assertEqual((a["force"]["complete_impulse_mn_s"],b["force"]["complete_impulse_mn_s"]),(700,1000))
        self.assertEqual((a["force"]["known_excess_mn_s"],b["force"]["known_excess_mn_s"]),(500,800))

    def test_independent_grid(self):
        cards=list(product((0,6,12),(-2,-1,0,1,2),(0,10,50)))
        for (v,i,f),(w,k,g) in product(cards,cards):
            d=summarize("A",(row("A",0,v,i,f),row("A",1,w,k,g)),n=2)
            net=10*(v*i+w*k)
            magnitude=10*(v*abs(i)+w*abs(k))
            self.assertEqual(d["energy"]["known_positive_mj"]*2, magnitude+net)
            self.assertEqual(d["energy"]["known_return_mj"]*2, magnitude-net)
            self.assertEqual(d["force"]["known_excess_mn_s"],10*(f+g-min(f,10)-min(g,10)))
        self.assertEqual(len(cards)**2,2025)

    def test_mixed_missing_not_zero(self):
        m=report()["missing_voltage_A"]
        self.assertIsNone(m["energy"]["net_mj"])
        self.assertEqual(m["energy"]["known_positive_mj"],360)
        self.assertEqual(m["force"]["complete_impulse_mn_s"],700)
        row_missing=summarize("A",A[:1]+A[2:])
        self.assertEqual(row_missing["force"]["missing_slots"],[1])
        self.assertIsNone(row_missing["force"]["complete_impulse_mn_s"])

    def test_aligned_powers_not_product_of_means(self):
        a=(row("A",0,10,2,0),row("A",1,14,0,0))
        b=(row("B",0,10,0,0),row("B",1,14,2,0))
        self.assertEqual(summarize("A",a,n=2)["energy"]["net_mj"],200)
        self.assertEqual(summarize("B",b,n=2)["energy"]["net_mj"],280)

    def test_order(self):
        expected=summarize("A",A)
        for p in permutations(A):
            self.assertEqual(summarize("A",p),expected)

    def test_identity_and_half_open_window(self):
        for kw in ({"trial":"B"},{"clock":"wrong-clock"},{"version":"v2"},
                   {"start_ms":40},{"slot":4},{"bus_current_a":True},
                   {"normal_force_n":-1},{"voltage_v":-1}):
            with self.assertRaises(ValueError):
                summarize("A",A[:1]+(replace(A[1],**kw),)+A[2:])
        with self.assertRaises(ValueError):
            summarize("A",A+(A[-1],))

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
