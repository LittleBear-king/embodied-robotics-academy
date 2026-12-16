"""Synthetic graph differences for a paper image, no physical sensor model."""
from itertools import product
import json
import numpy as np

EDGES=((0,1),(0,2),(1,3),(2,3))

def render(z,b=7):
    return tuple((b+z[j]-z[i],b-z[j]+z[i]) for i,j in EDGES)

def margins(img):
    return tuple((p-m)//2 for p,m in img)

def recover(d):
    e,n,w,s=d
    if e+w!=n+s:
        raise ValueError('cycle')
    return (0,e,n,e+w)

def check(ok,label):
    if not ok: raise RuntimeError(label)

def main():
    a=np.zeros((5,4))
    for k,(i,j) in enumerate(EDGES):
        a[k,i]=-1; a[k,j]=1
    a[-1,0]=1
    for z in product(range(-2,3),repeat=4):
        d=margins(render(z))
        exact=recover(d)
        fit, _, rank, _=np.linalg.lstsq(a,[*d,0],rcond=None)
        check(exact==tuple(j-z[0] for j in z),'integer recovery')
        check(rank==4 and np.allclose(fit,exact,rtol=0,atol=1e-12),'library recovery')
        check(render(z,b=8)==tuple((x+1,y+1) for x,y in render(z)),'background offset')
    z=(0,1,2,4)
    check(render(z)==render((8,9,10,12)),'gauge')
    check(margins(render(z))==(1,2,3,2),'opposed channels')
    bad=(1,2,3,3)
    try:
        recover(bad)
    except ValueError:
        pass
    else:
        raise RuntimeError('cycle falsifier')
    fit=np.linalg.lstsq(a,[*bad,0],rcond=None)[0]
    check(np.allclose(np.linalg.norm(a@fit-[*bad,0]),0.5,rtol=0,atol=1e-12),'numeric inconsistency')
    keep=(0,3,4)
    check(np.linalg.matrix_rank(a[list(keep)])==3,'disconnected gauge')
    check(margins(tuple((y,x) for x,y in render(z)))==(-1,-2,-3,-2),'swap witness')
    print(json.dumps({'grids':625,'controls':6,'cycle_residual':0.5},sort_keys=True))

if __name__=='__main__':
    main()
