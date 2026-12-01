"""Offline standard library witness for cancellation and stable formulas."""
from decimal import Decimal, localcontext
from math import hypot, sqrt, isfinite, ulp, exp, log, expm1, log1p

def distance_gap(base, offset):
    if not isfinite(base) or not isfinite(offset) or base<=0:
        raise ValueError("finite geometry and positive base required")
    k=abs(offset)
    if k>base:
        q=base/k
        return k/(hypot(q,1)+q)
    q=k/base
    return q*k/(hypot(1,q)+1)

def reference(base,offset):
    with localcontext() as ctx:
        ctx.prec=100
        b,k=Decimal(base),Decimal(offset)
        return k*k/((b*b+k*k).sqrt()+b)

def run():
    b,o=1e8,1.0
    direct=sqrt(b*b+o*o)-b
    gold=reference("100000000","1")
    assert Decimal(0)<gold<Decimal("0.000000005")
    assert direct==0
    stable=distance_gap(b,o)
    assert abs(Decimal.from_float(stable)-gold)/gold<Decimal("3e-16")
    print("PASS a distance difference collapses to zero, stable gap matches Decimal")
    for n in [100,10000,1000000,100000000]:
        exact=reference(str(n),"1")
        s=distance_gap(float(n),1.0)
        assert abs(Decimal.from_float(s)-exact)/exact<Decimal("4e-16")
    assert ulp(1e16)==2 and ulp(b)>float(gold)
    assert b*b+1==b*b and hypot(b,1)==b
    print("PASS reference sweep and both lost-increment mechanisms")
    local=(1.0,0.0)
    global_a=(1e16,0.0)
    global_b=(1e16+local[0],0.0)
    assert hypot(global_b[0]-global_a[0],0)==0
    assert float(Decimal("10000000000000001")-Decimal("10000000000000000"))==1
    print("PASS algebra cannot recover rounding at data ingestion")
    huge=1e308
    assert not isfinite(huge*huge)
    assert isfinite(hypot(huge,huge))
    assert not isfinite(hypot(huge,1.0)+huge)
    scaled=distance_gap(huge,1)
    assert 0<scaled<1e-307
    assert distance_gap(huge,1e200)>0
    assert distance_gap(1e-308,huge)==huge
    print("PASS overflow-sensitive rationalized form and scaled alternative")
    tiny=1e-16
    assert exp(tiny)-1==0 and log(1+tiny)==0
    assert expm1(tiny)!=0 and log1p(tiny)!=0
    assert abs(expm1(tiny)-tiny)<1e-30 and abs(log1p(tiny)-tiny)<1e-30
    print("PASS companion stable primitives for near-one differences")
    assert distance_gap(8,0)==0
    assert abs(distance_gap(8,3)-distance_gap(8,-3))<1e-15
    for bad in [0.0,-1.0,float("inf"),float("nan")]:
        try:
            distance_gap(bad,1.0)
        except ValueError:
            pass
        else:
            raise AssertionError("missed invalid base")
    print("PASS zeros, sign symmetry and explicit domain")
if __name__=="__main__":
    run()

