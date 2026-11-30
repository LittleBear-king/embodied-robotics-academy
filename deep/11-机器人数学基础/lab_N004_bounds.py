#!/usr/bin/env python3
"""Exact arithmetic for synthetic mechanical tolerance stacks; drawing-free."""
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product

@dataclass(frozen=True)
class Bounds:
    lo: Q
    hi: Q
    def __post_init__(self):
        if self.lo>self.hi:
            raise ValueError("reversed limits")
    def __add__(self,other):
        return Bounds(self.lo+other.lo,self.hi+other.hi)
    def __sub__(self,other):
        return Bounds(self.lo-other.hi,self.hi-other.lo)
    def __mul__(self,other):
        ends=[a*b for a,b in product((self.lo,self.hi),(other.lo,other.hi))]
        return Bounds(min(ends),max(ends))

def B(lo,hi): return Bounds(Q(lo),Q(hi))

def verdict(got, required):
    if got.hi<required.lo or got.lo>required.hi:
        return "FAIL"
    if required.lo<=got.lo and got.hi<=required.hi:
        return "PASS"
    return "UNKNOWN"

def main():
    req=B(".04",".12")
    candidate=B("10.00","10.06")-B("9.92","9.98")
    assert candidate==B(".02",".14") and verdict(candidate,req)=="UNKNOWN"
    approved=B("10.02","10.04")-B("9.94","9.96")
    assert approved==B(".06",".10") and verdict(approved,req)=="PASS"
    assert verdict(B(".02",".04"),req)=="UNKNOWN"
    assert verdict(B(".04",".12"),req)=="PASS"
    assert verdict(B("-.05","-.01"),req)=="FAIL"
    print("PASS independent endpoints, entire-interval gates and equality")

    shared=B("-.10",".10")
    nominal_exact=Q("10.05")-Q("10.00")
    over=((B("10.05","10.05")+shared)-(B("10.00","10.00")+shared))
    assert over==B("-.15",".25")
    exact=B(nominal_exact,nominal_exact)
    assert exact==B(".05",".05") and verdict(exact,req)=="PASS"
    assert verdict(over,req)=="UNKNOWN"
    print("PASS shared additive offset cancellation vs independent envelope")

    mixed=B("-2","3")*B("-4","5")
    assert mixed==B("-12","15")
    radius=B("79.9","80.1")*B(".001",".001")
    force=B("9.6","10.4")
    tau=radius*force
    assert tau==B(".76704",".83304")
    assert verdict(tau,B(".76",".84"))=="PASS"
    assert verdict(tau,B(".77",".83"))=="UNKNOWN"
    print("PASS signed products, exact unit scaling and torque enclosure")

if __name__=="__main__":
    main()
