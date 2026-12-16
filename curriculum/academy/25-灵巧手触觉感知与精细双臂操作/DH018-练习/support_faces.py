"""Fictional planar paper vertices, not physical supports."""
from itertools import product
import json
import numpy as np

PTS=((-2,0),(0,2),(2,0),(0,-1))

def face(points,d):
    scores=[x*d[0]+y*d[1] for x,y in points]
    value=max(scores)
    return value,tuple(i for i,v in enumerate(scores) if v==value)

def numeric(points,d):
    scores=np.asarray(points,dtype=np.int64)@np.asarray(d,dtype=np.int64)
    value=int(scores.max())
    return value,tuple(np.flatnonzero(scores==value).tolist())

def check(cond,label):
    if not cond: raise RuntimeError(label)

def main():
    checks=0
    for d in product(range(-3,4),repeat=2):
        if d==(0,0): continue
        h,i=face(PTS,d)
        check((h,i)==numeric(PTS,d),'base')
        for k,delta in product(range(4),product((-1,0,1),repeat=2)):
            q=list(PTS)
            q[k]=tuple(a+b for a,b in zip(q[k],delta,strict=True))
            j,ids=face(q,d)
            check((j,ids)==numeric(q,d),'edit')
            e=abs(d[0])+abs(d[1])
            check(abs(j-h)<=e,'value limit')
            if len(i)==1:
                scores=[p[0]*d[0]+p[1]*d[1] for l,p in enumerate(PTS) if l not in i]
                if h-max(scores)>2*e:
                    check(ids==i,'gap')
            checks+=1
    check(face(PTS,(0,1))==(2,(1,)),'strict top')
    check(face(PTS,(1,1))==(2,(1,2)),'tied face')
    check(face((PTS[0],(1,2),*PTS[2:]),(1,1))==(3,(1,)),'tie resolves left')
    check(face((PTS[0],PTS[1],(2,1),PTS[3]),(1,1))==(3,(2,)),'tie resolves right')
    check(face((*PTS,(0,0)),(1,1))==face(PTS,(1,1)),'hidden interior')
    check(face(tuple((x+1,y-2) for x,y in PTS),(1,1))==(1,(1,2)),'move whole card')
    print(json.dumps({'edits':checks,'controls':6},sort_keys=True))

if __name__=='__main__': main()
