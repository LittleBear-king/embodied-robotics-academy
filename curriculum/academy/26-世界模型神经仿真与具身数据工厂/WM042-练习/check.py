"""WM042 fictional paper affine maps, exact arithmetic and held-out witnesses."""
from fractions import Fraction as Q
from itertools import product

def bary(x,p,q,r):
    dx,dy=x[0]-p[0],x[1]-p[1]
    ux,uy=q[0]-p[0],q[1]-p[1]
    vx,vy=r[0]-p[0],r[1]-p[1]
    det=ux*vy-uy*vx
    if det==0:
        raise ValueError("anchors collinear")
    s,t=Q(dx*vy-dy*vx,det),Q(ux*dy-uy*dx,det)
    return 1-s-t,s,t

def bary_apply(x, anchors, outputs):
    w=bary(x,*anchors)
    return tuple(sum(k*p[j] for k,p in zip(w,outputs)) for j in range(2))

def solve(anchors, outputs):
    rows=[[Q(a),Q(b),Q(1),Q(c),Q(d)] for (a,b),(c,d) in zip(anchors,outputs)]
    for j in range(3):
        k=next((k for k in range(j,3) if rows[k][j]),None)
        if k is None:
            raise ValueError("anchors collinear")
        rows[j],rows[k]=rows[k],rows[j]
        s=rows[j][j]
        rows[j]=[a/s for a in rows[j]]
        for k in range(3):
            if k!=j:
                s=rows[k][j]
                rows[k]=[u-s*v for u,v in zip(rows[k],rows[j])]
    return tuple(tuple(r[j] for r in rows) for j in (3,4))

def apply(x,map_):
    return tuple(a*x[0]+b*x[1]+c for a,b,c in map_)

def require(ok):
    if not ok:
        raise RuntimeError("WM042 check failed")

def main():
    checks=0
    anchors=((1,1),(3,1),(2,3))
    for a,b,c,d,e,f in product((-1,0,1),repeat=6):
        m=((a,b,c),(d,e,f))
        out=tuple(apply(x,m) for x in anchors)
        recovered=solve(anchors,out)
        require(recovered==m)
        for x in product(range(-1,3),repeat=2):
            require(bary_apply(x,anchors,out)==apply(x,recovered))
            checks+=1
    xline=((0,0),(1,0),(2,0))
    left=((1,0,0),(0,1,0))
    right=((1,1,0),(0,2,0))
    require(all(apply(p,left)==apply(p,right) for p in xline))
    require(apply((0,1),left)!=apply((0,1),right))
    for method in (lambda: solve(xline,xline),lambda:bary_apply((0,1),xline,xline)):
        try:
            method()
        except ValueError:
            continue
        raise RuntimeError("degenerate anchors accepted")
    print("barycentric / exact solve checks:",checks)
    print("collinear anchors: two fits; held-out:",apply((0,1),left),apply((0,1),right))

if __name__=="__main__":
    main()
