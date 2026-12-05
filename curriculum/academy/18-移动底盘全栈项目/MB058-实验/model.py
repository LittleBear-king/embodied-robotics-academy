from fractions import Fraction as F
from pathlib import Path
import json


def turn(p,k):
    x,y=map(F,p)
    for _ in range(k):
        x,y=-y,x
    return x,y


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def describe(case):
    n=case['normal']
    if not any(n) or any(case[key] not in range(4) for key in ('heading','mount','ray')):
        return {'state':'invalid_geometry'}
    b=tuple(map(F,case['xy']))
    c=F(case['c'])
    k=case['heading']
    o=tuple(x+y for x,y in zip(b,turn(case['shift'],k)))
    d=turn((1,0),(k+case['mount']+case['ray'])%4)
    face=c-dot(n,o)
    projection=dot(n,d)
    if not projection:
        return {'state':'coincident' if not face else 'parallel'}
    u=face/projection
    if u<0:
        return {'state':'behind'}
    p=tuple(x+u*y for x,y in zip(o,d))
    return {'state':'hit','origin':o,'direction':d,'range':u,'point':p,
            'center_distance2':(c-dot(n,b))**2/dot(n,n)}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    data=load()
    print(json.dumps({k:describe(dict(data['reference'],**v)) for k,v in data['variants'].items()},
                     default=str,sort_keys=True))
