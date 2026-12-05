from fractions import Fraction as F
from pathlib import Path
import json


def make(points,times):
    p=[tuple(map(F,v)) for v in points]
    t=list(map(F,times))
    if len(p)!=len(t) or len(p)<2 or t[0]!=0 or any(a>=b for a,b in zip(t,t[1:])):
        raise ValueError('invalid relative time')
    if any(len(x)!=2 for x in p) or any(a[0]!=b[0] and a[1]!=b[1] for a,b in zip(p,p[1:])):
        raise ValueError('classroom paths must be axis-aligned')
    return p,t


def position(points,times,when):
    p,t=make(points,times)
    q=F(when)
    if not 0<=q<=t[-1]:
        return None
    if q==t[-1]:
        return p[-1]
    for i in range(len(t)-1):
        if t[i]<=q<t[i+1]:
            x=(q-t[i])/(t[i+1]-t[i])
            return tuple(a+(b-a)*x for a,b in zip(p[i],p[i+1]))


def report(points,times):
    p,t=make(points,times)
    steps=[tuple(b-a for a,b in zip(x,y)) for x,y in zip(p,p[1:])]
    speeds=[tuple(x/(t[i+1]-t[i]) for x in v) for i,v in enumerate(steps)]
    return {'duration':t[-1],'length':sum(abs(x) for v in steps for x in v),
            'segment_velocity':speeds,'position_at_3':position(p,t,3),
            'first_middle_time':t[1]}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    variants={'uniform':(c['points'],c['uniform']),
              'redistributed':(c['points'],c['redistributed']),
              'dwell':(c['dwell_points'],c['dwell'])}
    print(json.dumps({k:report(*v) for k,v in variants.items()},sort_keys=True,default=str))
