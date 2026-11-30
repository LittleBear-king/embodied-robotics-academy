#!/usr/bin/env python3
"""Synthetic mathematical sensor-evidence milestone. No device IO."""
from dataclasses import dataclass
from fractions import Fraction as Q
from math import floor

@dataclass(frozen=True)
class Reading:
    raw:int|None
    unit:str
    revision:str
    epoch:str
    time_ms:int
    quality:str="ok"

def scalar(data):
    if data.raw is None:
        return None,"missing"
    if data.unit!="count" or data.revision!="SYN-r1":
        return None,"contract"
    if data.quality!="ok":
        return None,"quality"
    if not 200<=data.raw<=1000:
        return None,"domain"
    return Q(data.raw-400,20),"valid"

def pair(old,new, max_ms=30):
    left,ls=scalar(old);right,rs=scalar(new)
    if ls!="valid" or rs!="valid" or old.epoch!=new.epoch:
        return None,"incomparable"
    dt=new.time_ms-old.time_ms
    if not 0<dt<=max_ms:
        return None,"interval"
    return (right-left)*1000/dt,"valid"

def quantize_for_display(value):
    v=Q(value)*8
    i=floor(v)
    rem=v-i
    if rem>Q(1,2) or rem==Q(1,2) and i%2: i+=1
    return Q(i,8)

def classify_interval(lo,hi,rlo,rhi):
    if hi<rlo or lo>rhi: return "fail"
    if rlo<=lo<=hi<=rhi: return "pass"
    return "unknown"

def main():
    x=Reading(400,"count","SYN-r1","run-1",0)
    y=Reading(440,"count","SYN-r1","run-1",20)
    assert scalar(x)==(0,"valid") and scalar(y)==(2,"valid")
    assert pair(x,y)==(100,"valid")
    assert scalar(Reading(None,"count","SYN-r1","run-1",0))==(None,"missing")
    assert scalar(Reading(440,"count","SYN-r2","run-1",20))==(None,"contract")
    print("PASS independent calibration anchors, correct 100 deg/s and distinct valid zero")
    for row,expected in [
        (Reading(440,"deg","SYN-r1","run-1",20),"incomparable"),
        (Reading(440,"count","SYN-r1","run-2",20),"incomparable"),
        (Reading(440,"count","SYN-r1","run-1",20,"stale"),"incomparable"),
        (Reading(440,"count","SYN-r1","run-1",0),"interval"),
        (Reading(440,"count","SYN-r1","run-1",31),"interval"),
        (Reading(1001,"count","SYN-r1","run-1",20),"incomparable")]:
        assert pair(x,row)==(None,expected)
    print("PASS six negative cases without silently filling a value")
    val=Q(199,100)
    assert quantize_for_display(val)==2
    assert classify_interval(val-Q(".04"),val+Q(".04"),Q(0),Q(2))=="unknown"
    assert classify_interval(Q("1.95"),Q(2),Q(0),Q(2))=="pass"
    assert classify_interval(Q("2.01"),Q("2.02"),Q(0),Q(2))=="fail"
    print("PASS display rounding must not replace interval acceptance")
if __name__=="__main__": main()
