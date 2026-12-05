from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import json

def planes(bounds, basis):
    out=[]
    for (x,y),(lo,hi) in zip(basis,bounds,strict=True):
        lo,hi=map(F,(lo,hi))
        if lo>hi:raise ValueError('bound ordering')
        out.extend(((x,y,hi),(-x,-y,-lo)))
    return out

def allowed(x,C):
    return all(a*x[0]+b*x[1]<=c for a,b,c in C)

def project(target,C,weights=(1,1)):
    x,y=map(F,target); wx,wy=map(F,weights)
    C=[tuple(map(F,row)) for row in C]
    if min(wx,wy)<=0 or any(a==b==0 for a,b,c in C):raise ValueError('positive norm and nonzero normal')
    candidates={(x,y)}
    for a,b,c in C:
        scale=(a*x+b*y-c)/(a*a/wx+b*b/wy)
        candidates.add((x-a*scale/wx,y-b*scale/wy))
    for (a,b,c),(d,e,f) in combinations(C,2):
        det=a*e-b*d
        if det:
            candidates.add(((c*e-b*f)/det,(a*f-c*d)/det))
    good=[p for p in candidates if allowed(p,C)]
    return min(good,key=lambda p:wx*(p[0]-x)**2+wy*(p[1]-y)**2) if good else None

def compare(goal,body,wheels,weights=(1,1)):
    V=planes(body,((1,0),(0,1)))
    W=planes(wheels,((1,-1),(1,1)))
    joint=project(goal,V+W,weights)
    vw=project(project(goal,V,weights),W,weights)
    wv=project(project(goal,W,weights),V,weights)
    return joint,vw,wv,allowed(vw,V+W),allowed(wv,V+W)

if __name__=='__main__':
    cards=json.loads(Path(__file__).with_name('cases.json').read_text())
    for name,goal,body,wheels,w in cards:
        print(name,compare(goal,body,wheels,w))
