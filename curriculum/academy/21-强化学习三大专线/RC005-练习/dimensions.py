"""Verify dimensional conversion and interval-based causal ordering offline."""
from dataclasses import dataclass, replace
from fractions import Fraction as F

@dataclass(frozen=True)
class Clock:
    scale_ms:F
    offset_ms:F
    uncertainty_ms:F

def stamp(clock, raw):
    if clock.scale_ms<=0 or clock.uncertainty_ms<0: raise ValueError('clock')
    mid=raw*clock.scale_ms+clock.offset_ms
    return mid-clock.uncertainty_ms,mid+clock.uncertainty_ms

def relation(a,b):
    if a[1]<=b[0]: return 'safe'
    if a[0]>b[1]: return 'future'
    return 'uncertain'

def deg(value,unit):
    if unit=='deg': return F(value)
    if unit=='turn': return F(value)*360
    if unit=='tick4096': return F(value)*360/4096
    raise ValueError('unit')

def speed_deg_s(q0,q1,t0,t1):
    if t1[0]<=t0[1]: raise ValueError('nonpositive gap possible')
    dq=q1-q0
    return tuple(sorted([1000*dq/(t1[1]-t0[0]),1000*dq/(t1[0]-t0[1])]))

def main():
    obs=Clock(F(1,1000),F(10),F(1,2))
    policy=Clock(F(1),F(0),F(1,2))
    dec=stamp(policy,30)
    assert stamp(obs,18000)==(F(55,2),F(57,2))
    assert [relation(stamp(obs,t),dec) for t in (18000,20000,22000)]==['safe','uncertain','future']
    shifted=replace(obs,offset_ms=obs.offset_ms+5)
    assert relation(stamp(shifted,18000),dec)=='future'
    assert deg(1024,'tick4096')==deg(F(1,4),'turn')==deg(90,'deg')
    assert speed_deg_s(F(0),F(1),stamp(policy,10),stamp(policy,30))==(F(1000,21),F(1000,19))
    for f,why in [(lambda:deg(90,'unknown'),'unit'),
                  (lambda:stamp(replace(obs,scale_ms=F(0)),1),'clock'),
                  (lambda:speed_deg_s(F(1),F(2),dec,dec),'nonpositive gap possible')]:
        try: f()
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('clock relations: safe, uncertain, future; 90-degree equivalents; bounded speed; rejects verified')
if __name__=='__main__': main()
