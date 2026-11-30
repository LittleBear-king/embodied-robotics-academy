#!/usr/bin/env python3
"""Exact arithmetic sequences/sums using synthetic movement only."""
from fractions import Fraction as Q

def accumulated(steps, initial=0):
    value=Q(initial)
    records=[value]
    for step in steps:
        value+=Q(step)
        records.append(value)
    return records

def left_hold_integral(samples):
    if len(samples)<2: return Q(0)
    total=Q(0)
    for (a,v),(b,_) in zip(samples,samples[1:]):
        dt=Q(b)-Q(a)
        if dt<=0:
            raise ValueError("sample times must increase in one reference")
        total+=dt*Q(v)
    return total

def paired_ledgers(events):
    seen=set()
    deltas=[]
    for namespace,seq,d in events:
        key=(namespace,seq)
        if key in seen:
            raise ValueError("duplicate contribution")
        seen.add(key)
        deltas.append(Q(d))
    return sum(deltas,Q(0)),sum(map(abs,deltas),Q(0))

def main():
    assert accumulated(["1/2","-1/4","1/8"],2)==[2,Q("5/2"),Q("9/4"),Q("19/8")]
    assert accumulated([],2)==[2]
    assert accumulated([3,-3])[-1]==0
    assert sum(Q(2*n+1) for n in range(0,4))==16
    print("PASS initial row, exactly three updates, empty case and arithmetic sum")
    a=[(0,2),("1/10",4),("2/5",-1),("3/5",100)]
    assert left_hold_integral(a)==Q("6/5")
    assert left_hold_integral([(0,2),("1/5",4),("2/5",-1),("3/5",100)])==1
    # Last point terminates interval; no duration was assigned to its own sample.
    assert left_hold_integral(a[:-1]+[("3/5",-500)])==Q("6/5")
    try: left_hold_integral([(0,2),(0,4)])
    except ValueError: pass
    else: raise AssertionError("duplicate time accepted")
    print("PASS unequal time intervals and final boundary; reject duplicate ticks")
    ev=[("a",0,2),("a",1,-4),("b",0,3)]
    assert paired_ledgers(ev)==(1,9)
    assert paired_ledgers([])==(0,0)
    try: paired_ledgers(ev+[("a",1,-4)])
    except ValueError: pass
    else: raise AssertionError("duplicate contribution accepted")
    print("PASS signed net, accumulated magnitude and event identity")
if __name__=="__main__": main()
