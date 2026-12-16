"""Synthetic line intervals with mode labels. No connected systems."""
from collections import deque
from itertools import product
import json
import numpy as np

EDGES=((0,1),(1,2),(0,2))

def earliest(windows, edges, start, target):
    if not windows[0][0]<=start<=windows[0][1]: return False
    labels=[start]+[None]*(len(windows)-1)
    for _ in windows:
        for i,j in edges:
            if labels[i] is None: continue
            lo,hi=windows[j]
            v=max(labels[i],lo)
            if v<=min(windows[i][1],hi) and (labels[j] is None or v<labels[j]):
                labels[j]=v
    return labels[-1] is not None and labels[-1]<=target<=windows[-1][1]

def numeric(windows, edges, start, target):
    if not windows[0][0]<=start<=windows[0][1]: return False
    coordinates=np.arange(min(x[0] for x in windows),max(x[1] for x in windows)+1)
    allowed=[set(coordinates[(coordinates>=lo)&(coordinates<=hi)]) for lo,hi in windows]
    pending=deque([(0,start)]); seen={(0,start)}
    while pending:
        m,x=pending.popleft()
        if (m,x)==(len(windows)-1,target): return True
        nexts=[(m,x+1)] + [(j,x) for i,j in edges if i==m]
        for j,y in nexts:
            if y in allowed[j] and (j,y) not in seen:
                seen.add((j,y)); pending.append((j,y))
    return False

def check(x,label):
    if not x: raise RuntimeError(label)

def main():
    n=0
    ints=tuple((a,b) for a in range(4) for b in range(a,4))
    for w, mask in product(product(ints,repeat=3), product((False,True),repeat=3)):
        e=tuple(x for x,k in zip(EDGES,mask,strict=True) if k)
        check(earliest(w,e,0,3)==numeric(w,e,0,3),'scalar/grid')
        n+=1
    chain=((0,1),(1,2))
    check(earliest(((0,1),(1,2),(2,3)),chain,0,3),'boundary switches')
    check(not earliest(((0,0),(1,1),(2,3)),chain,0,3),'gap')
    check(not earliest(((0,3),(1,3),(0,3)),chain,2,1),'no backward')
    check(not earliest(((0,3),(3,4),(1,4)),chain,0,2),'unordered guards')
    check(earliest(((0,3),(1,3),(0,3)),((0,2),),0,3),'mode shortcut')
    check(not earliest(((0,1),(1,2),(2,3)),chain,1,4),'target outside')
    print(json.dumps({'cases':n,'controls':6},sort_keys=True))

if __name__=='__main__': main()
