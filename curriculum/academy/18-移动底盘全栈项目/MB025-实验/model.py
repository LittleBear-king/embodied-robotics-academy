import json
from fractions import Fraction as Q
from pathlib import Path

CLASSES=('transient','sustained','unknown')

def piece(d,a,b,torque):
    d,a,b,torque=map(Q,(d,a,b,torque))
    u,v=torque*a,torque*b
    if min(u,v)>=0:
        return d*(u+v)/2,Q(0)
    if max(u,v)<=0:
        return Q(0),-d*(u+v)/2
    up=max(u,v); down=-min(u,v)
    return d*up*up/(2*(up+down)),d*down*down/(2*(up+down))

def summarize(segments,destinations=None,covered=True):
    if not covered or not segments or any(row is None or any(v is None for v in row) for row in segments):
        return 'uncovered',None
    buckets={k:Q(0) for k in CLASSES}
    out=Q(0); back=Q(0)
    for d,w0,w1,t,k in segments:
        if k not in CLASSES or Q(d)<=0:
            return 'invalid_ledger',None
        buckets[k]+=Q(d)
        a,b=piece(d,w0,w1,t)
        out+=a; back+=b
    mechanics=(out,back,out-back,tuple(buckets[k] for k in CLASSES))
    if destinations is None or any(v is None for v in destinations):
        return 'destinations_uncovered',(mechanics,None)
    pieces=tuple(map(Q,destinations))
    if len(pieces)!=3 or any(v<0 for v in pieces):
        return 'invalid_destinations',(mechanics,None)
    rem=back-sum(pieces)
    state=('paper_balance' if rem==0 else 'destination_gap' if rem>0 else 'destination_excess')
    return state,(mechanics,(pieces,rem))

def strings(x):
    if x is None:return None
    if isinstance(x,tuple):return [strings(y) for y in x]
    return str(x)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for name,args in data.items():
        s,r=summarize(*args)
        out[name]={'state':s,'ledger':strings(r)}
    print(json.dumps({'cases':out,'real_storage_observed':False,'real_thermal_headroom_established':False},sort_keys=True))
if __name__=='__main__':
    main()
