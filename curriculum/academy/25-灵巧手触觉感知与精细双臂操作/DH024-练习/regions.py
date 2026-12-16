"""Pure paper masks; no physical contact or actual sensor input."""
from itertools import product
from collections import deque
import json
import numpy as np

def neighbors(p,h,w,k):
    r,c=p
    offsets=((0,1),(0,-1),(1,0),(-1,0))
    if k==8: offsets+=((1,1),(1,-1),(-1,1),(-1,-1))
    return [(r+dr,c+dc) for dr,dc in offsets if 0<=r+dr<h and 0<=c+dc<w]

def reachable(mask,start,end,k):
    h,w=len(mask),len(mask[0])
    if not mask[start[0]][start[1]] or not mask[end[0]][end[1]]: return False
    work,seen=deque([start]),{start}
    while work:
        p=work.popleft()
        if p==end: return True
        for q in neighbors(p,h,w,k):
            if mask[q[0]][q[1]] and q not in seen: seen.add(q); work.append(q)
    return False

def numeric(mask,start,end,k):
    x=np.asarray(mask,dtype=bool)
    start,end=np.ravel_multi_index(np.array([start,end]).T,x.shape)
    if not (x.flat[start] and x.flat[end]): return False
    coords=np.indices(x.shape).reshape(2,-1).T
    diff=np.abs(coords[:,None,:]-coords[None,:,:])
    a=(diff.sum(axis=-1)<=1) if k==4 else (diff.max(axis=-1)<=1)
    a &= x.ravel()[:,None]&x.ravel()[None,:]
    for j in range(len(a)):
        a |= a[:,j,None]&a[None,j,:]
    return bool(a[start,end])

def matrix(s,w):
    return tuple(s[i:i+w] for i in range(0,len(s),w))

def completions(s):
    for bits in product((False,True),repeat=s.count(-1)):
        it=iter(bits)
        yield tuple(next(it) if x==-1 else bool(x) for x in s)

def check(ok,label):
    if not ok: raise RuntimeError(label)

def main():
    start,end=(0,0),(1,2)
    profiles=worlds=0
    for s in product((-1,0,1),repeat=6):
        profiles+=1
        low=matrix(tuple(x==1 for x in s),3)
        high=matrix(tuple(x!=0 for x in s),3)
        for k in (4,8):
            a,b=(reachable(v,start,end,k) for v in (low,high))
            out=[numeric(matrix(m,3),start,end,k) for m in completions(s)]
            check((a,b)==(all(out),any(out)),'sharp graph envelope')
            worlds+=len(out)
    connect=lambda s,k: reachable(matrix(s,3),(0,0),(2,2),k)
    check(not connect((1,0,0,0,1,0,0,0,1),4),'diagonal negative')
    check(connect((1,0,0,0,1,0,0,0,1),8),'diagonal positive')
    check(connect((1,1,1,0,0,1,0,0,1),4),'orthogonal route')
    check(not connect((1,1,1,0,0,1,0,0,0),4),'missing seed')
    check(not connect((1,0,1,0,0,0,1,0,1),8),'cut')
    check(connect((1,1,0,0,1,1,0,0,1),4),'zigzag')
    print(json.dumps({'profiles':profiles,'completion_checks':worlds,'controls':6},sort_keys=True))

if __name__=='__main__': main()
