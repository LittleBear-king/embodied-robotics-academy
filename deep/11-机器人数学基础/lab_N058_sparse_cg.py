"""Sparse matrix-vector product, exact textbook CG/PCG and control cases."""
from fractions import Fraction as F

ROWS=([{0:2,1:-1},{0:-1,1:8,2:-1},{1:-1,2:32,3:-1},{2:-1,3:128}])
TRUE=(F(1),F(2),F(-1),F(3))

def mul(rows,x):return tuple(sum(F(a)*x[j] for j,a in row.items()) for row in rows)
def dot(x,y):return sum(a*b for a,b in zip(x,y,strict=True))
def combine(x,y,a):return tuple(u+a*v for u,v in zip(x,y,strict=True))
def ldl_small(rows):
    n=len(rows)
    if any(rows[i].get(j,0)!=rows[j].get(i,0) for i in range(n) for j in range(n)):
        raise ValueError("not symmetric")
    L=[[F(int(i==j)) for j in range(n)] for i in range(n)]
    D=[]
    for i in range(n):
        piv=F(rows[i].get(i,0))-sum(L[i][k]**2*D[k] for k in range(i))
        if piv<=0:raise ValueError("not positive definite")
        D.append(piv)
        for j in range(i+1,n):
            L[j][i]=(F(rows[j].get(i,0))-sum(L[j][k]*L[i][k]*D[k] for k in range(i)))/piv
    return D

def cg(rows,b,diag=None):
    ldl_small(rows) # Deliberate diagnostic only for this tiny synthetic case.
    if diag is not None and (len(diag)!=len(b) or any(v<=0 for v in diag)):
        raise ValueError("preconditioner must be positive diagonal")
    x=tuple(F(0) for _ in b)
    r=tuple(map(F,b))
    solve=lambda v: tuple(a/F(d) for a,d in zip(v,diag,strict=True)) if diag else v
    z=solve(r)
    p=z
    history=[dot(r,r)]
    for _ in b:
        rr=dot(r,z)
        if not rr:break
        ap=mul(rows,p)
        curvature=dot(p,ap)
        if curvature<=0:raise ArithmeticError("invalid curvature")
        alpha=rr/curvature
        x=combine(x,p,alpha)
        r=combine(r,ap,-alpha)
        assert r==combine(b,mul(rows,x),-1)
        history.append(dot(r,r))
        zn=solve(r)
        p=combine(zn,p,dot(r,zn)/rr)
        z=zn
    return x,history

def run():
    b=(F(0),F(16),F(-37),F(385))
    assert mul(ROWS,TRUE)==b
    assert all(x>0 for x in ldl_small(ROWS))
    assert sum(map(len,ROWS))==10
    print("PASS sparse geometry, exact manufactured reference and SPD pivots")
    a,hr=cg(ROWS,b)
    p,hp=cg(ROWS,b,(2,8,32,128))
    assert a==p==TRUE
    assert cg(ROWS,b,(6,24,96,384))==(p,hp)
    assert len(hr)==len(hp)==5 and hr[-1]==hp[-1]==0
    assert hp[1]<hr[1] and hp[2]<hr[2]
    for i,(u,v) in enumerate(zip(hr,hp,strict=True)):
        print(f"k={i} actual_residual_sq_CG={float(u):.9g} PCG={float(v):.9g}")
    print("PASS both end at same solution, with independent true residual replay")
    r=b
    ar=mul(ROWS,r)
    x1=combine((F(0),)*4,r,dot(r,r)/dot(r,ar))
    assert hr[1]==dot(combine(b,mul(ROWS,x1),-1),combine(b,mul(ROWS,x1),-1))
    z=tuple(bi/F(di) for bi,di in zip(b,(2,8,32,128),strict=True))
    assert dot(z,mul(ROWS,z))>0
    print("PASS paper first step and positive search curvature")
    indefinite=[{0:1,1:2},{0:2,1:1}]
    v=(F(1),F(-1))
    assert dot(v,mul(indefinite,v))==-2
    singular=[{0:1,1:-1},{0:-1,1:1}]
    assert mul(singular,(F(1),F(1)))==(0,0)
    for invalid in [indefinite,singular,[{0:1,1:1},{1:2}]]:
        try:cg(invalid,(0,0))
        except ValueError:continue
        raise AssertionError("unsupported matrix accepted")
    print("PASS positive diagonal can hide indefiniteness; reject gauge and asymmetry")
    try:cg(ROWS,b,(2,8,-32,128))
    except ValueError:pass
    else:raise AssertionError("invalid preconditioner accepted")
    residual=combine(b,mul(ROWS,(F(0),)*4),-1)
    assert dot(residual,residual)==hr[0] and hp[0]==hr[0]
    print("PASS stop criterion compares the original system, not preconditioned norm")
    slow=[{0:F(1,1000)},{1:1}]
    delta=(F(1),F(0))
    error=mul(slow,delta)
    assert dot(error,error)==F(1,10**6) and dot(delta,delta)==1
    print("PASS a small residual need not imply a small state error")
if __name__=="__main__":
    run()

