#!/usr/bin/env python3
"""Exact synthetic current/charge/energy accounting. No hardware."""
from fractions import Fraction as F
from dataclasses import dataclass
import json

@dataclass(frozen=True)
class Segment:
    name: str
    mV: int
    mA: int | F
    ms: int

def direct(rows):
    if not rows or any(r.ms<=0 or r.mV<=0 or r.mA<0 for r in rows):
        raise ValueError("positive duration, voltage and nonnegative one-way current required")
    if len({r.name for r in rows})!=len(rows):
        raise ValueError('ambiguous segment identity')
    ms=sum(r.ms for r in rows)
    mAms=sum(r.mA*r.ms for r in rows)
    nJ=sum(r.mV*r.mA*r.ms for r in rows)
    return {'duration_ms':ms,'charge_mAh':F(mAms,3600000),'energy_J':F(nJ,10**9),
            'energy_mWh':F(nJ,3600000000),'average_mA':F(mAms,ms),
            'average_mW':F(nJ,ms*1000),'peak_mA':max(r.mA for r in rows)}

def estimate_upstream(load, battery_mV, efficiency, q_mA):
    if len({r.name for r in load})!=len(load):
        raise ValueError('ambiguous segment identity')
    if not 0<efficiency<=1 or battery_mV<=0 or q_mA<0:
        raise ValueError('invalid simplified converter')
    # efficiency is defined here excluding quiescent draw (not always how vendor curves are defined).
    return tuple(Segment(r.name,battery_mV,
                         F(r.mV*r.mA,battery_mV)/efficiency+q_mA,r.ms) for r in load)

def fixture():
    baseline=[Segment('sleep',3300,1,950),Segment('process',3300,50,50)]
    raised=[Segment('sleep',3300,1,950),Segment('process',3300,50,50),Segment('retry',3300,50,50)]
    different_v=[Segment('first',5000,100,500),Segment('second',3000,10,500)]
    return baseline,raised,different_v

if __name__=='__main__':
    source,retry,different_v=fixture()
    after=estimate_upstream(source,12000,F(4,5),F(1,10))
    print(json.dumps({'load':direct(source),'retry_cycle':direct(retry),'estimate_source':direct(after),
                      'voltage_is_varying':direct(different_v)},default=str,sort_keys=True,indent=2))
