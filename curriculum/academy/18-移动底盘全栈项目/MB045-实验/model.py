from fractions import Fraction as F
from pathlib import Path
import json

def constraints(box):
    b=tuple(tuple(map(F,s)) for s in box)
    if len(b)!=2 or any(len(p)!=2 or p[0]>p[1] for p in b):
        raise ValueError('ordered wheel constraints')
    return b

def ray(wheels,box):
    q=tuple(map(F,wheels))
    b=constraints(box)
    if len(q)!=2:raise ValueError('two wheels')
    lo,hi=F(0),F(1)
    for w,(a,z) in zip(q,b):
        if not w:
            if not a<=0<=z:return None
        else:
            l,h=sorted((a/w,z/w))
            lo,hi=max(lo,l),min(hi,h)
    if lo>hi:return None
    return (hi,tuple(hi*w for w in q))

def clip(wheels,box):
    q=tuple(map(F,wheels))
    if len(q)!=2:raise ValueError('two wheels')
    return tuple(max(l,min(h,w)) for w,(l,h) in zip(q,constraints(box)))

def body(wheels):
    l,r=map(F,wheels)
    v,w=(l+r)/2,(r-l)/2
    status='curvature' if v else 'pivot' if w else 'rest'
    return v,w,status,w/v if v else None

if __name__=='__main__':
    b=json.loads(Path(__file__).with_name('cases.json').read_text())
    for k,q,box in b:
        r=ray(q,box)
        c=clip(q,box)
        print(k,'radial',(str(r[0]),str(body(r[1]))) if r else 'empty','clip',str(body(c)))
