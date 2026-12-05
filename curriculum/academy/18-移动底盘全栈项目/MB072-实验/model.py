from fractions import Fraction as F
from pathlib import Path
import json


def pick(raw,requested):
    p=[tuple(map(F,v)) for v in raw]
    requested=F(requested)
    if requested<=0 or len(p)<2 or any(len(v)!=2 for v in p):
        raise ValueError('bad classroom path or request')
    if any(a[0]!=b[0] and a[1]!=b[1] for a,b in zip(p,p[1:])):
        raise ValueError('axis-aligned classroom path only')
    rem=requested
    for a,b in zip(p,p[1:]):
        d=sum(abs(x-y) for x,y in zip(a,b))
        if d and rem<=d:
            return {'requested':requested,'used':requested,
                    'point':tuple(x+(y-x)*rem/d for x,y in zip(a,b))}
        rem-=d
    return {'requested':requested,'used':requested-rem,'point':p[-1]}


def curve(point):
    x,y=map(F,point)
    if x<=0:
        return None
    return 2*y/(x*x+y*y)


def sized(v,tau,lo,hi):
    if v is None:
        return None
    v,tau,lo,hi=map(F,(v,tau,lo,hi))
    if v<0 or tau<=0 or not 0<lo<=hi:
        raise ValueError('invalid classroom contract')
    return min(hi,max(lo,v*tau))


def report(p,L):
    if L is None:
        return {'state':'unknown_request'}
    data=pick(p,L)
    return dict(data,curvature=curve(data['point']))


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    print(json.dumps([{'label':v,'fixed':report(c['path'],c['fixed']),
                       'adaptive':report(c['path'],sized(v,c['tau'],c['lower'],c['upper']))}
                      for v in c['speed_labels']],sort_keys=True,default=str))
