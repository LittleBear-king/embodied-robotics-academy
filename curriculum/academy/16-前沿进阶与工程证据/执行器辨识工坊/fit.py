#!/usr/bin/env python3
"""Only a paper actuator model; deterministic exact arithmetic, no hardware."""
from dataclasses import dataclass
from fractions import Fraction as F
import json

@dataclass(frozen=True)
class Sample:
    velocity: F
    accel: F
    torque: F

def features(v, a):
    if not v:
        raise ValueError("static/stiction point outside this model")
    return (F(a), F(v), F(1 if v>0 else -1), F(1))

def dot(xs,ys):
    return sum(x*y for x,y in zip(xs,ys,strict=True))

def fit(samples):
    if not samples: return None
    xs=[features(s.velocity,s.accel) for s in samples]
    ys=[F(s.torque) for s in samples]
    cols=list(zip(*xs,strict=True))
    m=[[dot(a,b) for b in cols]+[dot(a,ys)] for a in cols]
    for k in range(len(m)):
        pivot=next((i for i in range(k,len(m)) if m[i][k]),None)
        if pivot is None:return None
        m[k],m[pivot]=m[pivot],m[k]
        div=m[k][k]
        m[k]=[v/div for v in m[k]]
        for i,row in enumerate(m):
            if i==k:continue
            fac=row[k]
            m[i]=[a-fac*b for a,b in zip(row,m[k],strict=True)]
    return tuple(x[-1] for x in m)

def sample(v,a,params):
    return Sample(F(v),F(a),dot(params,features(v,a)))

def check(params, rows, tol):
    if params is None or not rows:return 'unknown'
    if tol<0:raise ValueError("nonnegative tolerance required")
    return "contradicted" if any(abs(dot(params,features(s.velocity,s.accel))-s.torque)>tol for s in rows) else "compatible"

def fixture():
    theta=(F(1,500),F(3,100),F(1,20),F(1,100))
    training=[sample(v,a,theta) for v,a in [(1,0),(-1,0),(2,0),(-2,0),(1,2),(-1,-2)]]
    constant_speed=[sample(v,a,theta) for v,a in [(1,0),(-1,0),(1,3),(-1,-3)]]
    holdout=[sample(v,a,theta) for v,a in [(3,1),(-3,2)]]
    altered=(theta[0],theta[1]+F(1,100),theta[2],theta[3])
    heated=[sample(v,a,altered) for v,a in [(3,1),(-3,2)]]
    return theta, training, constant_speed, holdout, heated

if __name__=='__main__':
    th,train,under,valid,other=fixture()
    x=fit(train)
    print(json.dumps({'fit':list(map(str,x)),'single_magnitude':fit(under),
                      'heldout':check(x,valid,F(1,1000)),'drifted':check(x,other,F(1,1000)),
                      'empty':check(x,[],F(1,1000))},indent=2))
