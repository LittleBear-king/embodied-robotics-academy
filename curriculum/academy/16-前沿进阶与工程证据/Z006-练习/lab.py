"""Exact offline paper configurations; no files accepted as inputs."""
import argparse
from fractions import Fraction as Q
from pathlib import Path
import json

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def rank(m):
    rows = [list(map(Q,r)) for r in m]
    if not rows:
        return 0
    i=0
    for j in range(len(rows[0])):
        p=next((k for k in range(i,len(rows)) if rows[k][j]),None)
        if p is None:
            continue
        rows[i],rows[p]=rows[p],rows[i]
        z=rows[i][j]
        rows[i]=[a/z for a in rows[i]]
        for k in range(i+1,len(rows)):
            z=rows[k][j]
            rows[k]=[a-z*b for a,b in zip(rows[k],rows[i])]
        i+=1
        if i==len(rows):
            break
    return i

def show(a):
    return [str(x) for x in a]

def affine(name,A,b,q,v):
    r=rank(A)
    augmented=rank([a+(z,) for a,z in zip(A,b)])
    p=[dot(a,q)-z for a,z in zip(A,b)]
    t=[dot(a,v) for a in A]
    status=("inconsistent_system" if r!=augmented else
            "off_manifold" if any(p) else
            "not_tangent" if any(t) else "regular")
    return dict(id=name,system="affine",q=show(q),v=show(v),position=show(p),tangent=show(t),
            rank=r,augmented=augmented,dimension=3-r if r==augmented else None,status=status)

def circle(name,q,v,a,step=None):
    x,y,z=q; u,w,s=v; ax,ay,az=a
    jac=((2*x,2*y,0),(0,0,1))
    r=rank(jac)
    p=(x*x+y*y-25,z)
    t=tuple(dot(row,v) for row in jac)
    ar=(2*(x*ax+y*ay+u*u+w*w),az)
    trial=None
    if step is not None:
        xx=x+step*u; yy=y+step*w; zz=z+step*s
        trial=show((xx*xx+yy*yy-25,zz))
    return dict(id=name,system="circle",q=show(q),v=show(v),a=show(a),position=show(p),
            tangent=show(t),acceleration=show(ar),rank=r,dimension=3-r if not any(p) else None,
            trial=trial,status=("off_manifold" if any(p) else "not_tangent" if any(t)
                           else "curvature_residual" if any(ar) else "regular"))

def singular(name,q,v,kind):
    x,y,z=q; a,b,c=v
    if kind=="square":
        raw=x*x; jac=(2*x,0,0)
        ray_ok=a==0
        degree=2
        local_dimension=2
        ray_term=a*a
    else:
        raw=x*y; jac=(y,x,0)
        ray_ok=a*b==0
        degree=2
        local_dimension=None
        ray_term=a*b
    if q!=(0,0,0) or raw:
        raise ValueError("singular center must be origin")
    return dict(id=name,system=kind,q=show(q),v=show(v),position=show((raw,)),
                tangent=show((dot(jac,v),)),rank=rank([jac]),dimension=local_dimension,
                linear_nullity=3-rank([jac]),ray_degree=degree,ray_coefficient=str(ray_term),
                status="ray_feasible" if ray_ok else "ray_conflict")

def build():
    A=((1,1,0),(0,-1,1)); b=(3,1)
    q=(1,2,3); v=(-1,1,1); R=((2,2,0),)
    return dict(schema="Z006-paper-constraints-v1",units="normalized_paper_coordinates",
        cards=[affine("two_rows",A,b,q,v),affine("duplicate",A+R,b+(6,),q,v),
            affine("conflict",A+R,b+(7,),q,v),
            affine("off_manifold",A,b,(1,2,4),v),affine("bad_velocity",A,b,q,(0,1,1)),
            affine("anchored",A+((1,0,0),),b+(1,),q,(0,0,0)),
            circle("circle_correct",(3,4,0),(4,-3,0),(-3,-4,0),Q(1,10)),
            circle("circle_bad_accel",(3,4,0),(4,-3,0),(0,0,0)),
            singular("square_conflict",(0,0,0),(1,0,0),"square"),
            singular("cross_ray_x",(0,0,0),(1,0,0),"cross"),
            singular("cross_ray_y",(0,0,0),(0,1,0),"cross"),
            singular("cross_ray_sum",(0,0,0),(1,1,0),"cross")])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    dst=p.parse_args().new_dir
    dst.mkdir()
    (dst/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
