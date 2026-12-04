"""Synthetic gate, not a safety controller. Uses ideal independent acceleration bounds."""
import argparse,json,math
from pathlib import Path
HERE=Path(__file__).resolve().parent
def decision(q,v,target,fault='none'):
    if any(type(x) not in (int,float) or not math.isfinite(x) for xs in (q,v,target) for x in xs): return 'REJECT_BAD'
    limits=((0.,1.),(-.5,.5))
    def inside(a):
        return all(lo<=x<=hi for x,(lo,hi) in zip(a,limits,strict=True)) and sum(a)<=1.2
    if not inside(q): return 'REJECT_STATE'
    if not inside(target): return 'REJECT_TARGET'
    if fault=='endpoints': return 'ACCEPT'
    # During the delay, externally assumed constant velocity. Then monotone independent braking.
    # Check all swept axis bounds; for sum upper bound use a conservative axis-aligned box.
    stop=[x+math.copysign(abs(w)*.1+w*w/4,w) for x,w in zip(q,v,strict=True)]
    lo=[min(x,y) for x,y in zip(q,stop,strict=True)]
    hi=[max(x,y) for x,y in zip(q,stop,strict=True)]
    if any(a<lower or b>upper for a,b,(lower,upper) in zip(lo,hi,limits,strict=True)) or sum(hi)>1.2:
        return 'REJECT_STOP'
    return 'ACCEPT'
def samples():
    d=json.loads((HERE/'cases.json').read_text())
    assert d['schema']=='rb4.v1' and d['units']==['rad','rad/s','rad']
    return d['cases']
def run(fault):
    ok=True
    for key,q,v,t,ref in samples():
        got=decision(q,v,t,fault); ok &= got==ref
        print(key,got,'expected',ref)
    return int(not ok)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--fault',choices=['none','endpoints'],default='none')
    raise SystemExit(run(p.parse_args().fault))
