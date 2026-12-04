"""Exact normalization over synthetic whole-day windows."""
from fractions import Fraction as F
def normalize(days, attempted, valid, energy_uj):
    if any(type(x) is not int for x in (days,attempted,valid,energy_uj)):
        raise ValueError("integer synthetic observation expected")
    if days<=0 or not 0<=valid<=attempted or energy_uj<0:
        raise ValueError("inconsistent observations")
    return dict(per_day=F(energy_uj,days),
                per_attempt=F(energy_uj,attempted) if attempted else None,
                per_valid=F(energy_uj,valid) if valid else None)
if __name__=="__main__":
    a=normalize(1,120,100,6000)
    b=normalize(1,90,60,4800)
    assert a==dict(per_day=6000,per_attempt=50,per_valid=60)
    assert b==dict(per_day=4800,per_attempt=F(160,3),per_valid=80)
    assert b["per_day"]<a["per_day"] and b["per_valid"]>a["per_valid"]
    assert normalize(2,240,200,12000)==a
    assert normalize(1,0,0,200)==dict(per_day=200,per_attempt=None,per_valid=None)
    assert normalize(1,4,0,200)==dict(per_day=200,per_attempt=50,per_valid=None)
    for x in [(0,1,1,1),(1,1,2,1),(1,1,1,-1),(True,1,1,1)]:
        try: normalize(*x)
        except ValueError: pass
        else: raise AssertionError("malformed denominator accepted")
    print(a,b)
