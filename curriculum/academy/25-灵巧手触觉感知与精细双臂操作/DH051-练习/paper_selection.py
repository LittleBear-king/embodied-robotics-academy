from itertools import product
import numpy as np


def index_route(v,ix):
    n=len(v)
    y=tuple(v[j] for j in ix)
    c=tuple(ix.count(j) for j in range(n))
    back=tuple(v[j]*c[j] for j in range(n))
    same=tuple(tuple(int(a==b) for b in ix) for a in ix)
    return y,c,back,same


def matrix_route(v,ix):
    S=np.eye(len(v),dtype=int)[list(ix),:]
    y=S@np.array(v)
    c=np.diag(S.T@S)
    return tuple(y.tolist()),tuple(c.tolist()),tuple((S.T@y).tolist()),tuple(map(tuple,(S@S.T).tolist()))


def restore(ix,y,n):
    out=[None]*n
    for i,value in zip(ix,y,strict=True):
        if out[i] is not None and out[i]!=value:
            return None
        out[i]=value
    return tuple(out)


def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)


def main():
    count=0
    for v in product((-1,0,2),repeat=4):
        for n in range(4):
            for ix in product(range(4),repeat=n):
                a,b=index_route(v,ix),matrix_route(v,ix)
                need(a==b,(v,ix))
                fill=restore(ix,a[0],4)
                need(fill==tuple(v[j] if j in ix else None for j in range(4)),"mask")
                count+=1
    v=(4,6,9,11)
    a=matrix_route(v,(0,2))
    b=matrix_route(v,(2,0))
    need(a[0]==(4,9) and a[2]==(4,0,9,0),"take")
    need(a[0]!=b[0] and a[2]==b[2],"reorder")
    need(matrix_route(v,(2,2))[2]==(0,0,18,0),"copy scatter")
    need(restore((2,2),(9,10),4) is None,"conflict")
    need(restore((2,2),(9,9),4)==(None,None,9,None),"unique observed")
    need(matrix_route((4,-2,9,42),(0,2))[0]==a[0],"unobserved change")
    need(matrix_route(v,())[2]==(0,0,0,0),"empty mask")
    print(f"paper only: {count} finite cases and 7 fixed controls")
    print("index route and NumPy selection/Gram matrices agree")


if __name__ == "__main__":
    main()
