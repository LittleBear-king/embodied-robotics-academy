"""Exact paper tabletop point-mass geometry; no external input or physical interfaces."""
import argparse
import json
from pathlib import Path

POINTS = ((1,(1,0,0)),(1,(-1,0,0)),(2,(0,2,0)),(2,(0,-2,0)),
          (3,(0,0,1)),(3,(0,0,-1)))
I = ((1,0,0),(0,1,0),(0,0,1))
X = ((1,0,0),(0,0,-1),(0,1,0))
Z = ((0,-1,0),(1,0,0),(0,0,1))
R = range(3)

def mv(a,v):
    return tuple(sum(a[i][k]*v[k] for k in R) for i in R)

def mm(a,b):
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in R) for j in R) for i in R)

def transpose(a):
    return tuple(zip(*a))

def add(a,b):
    return tuple(tuple(a[i][j]+b[i][j] for j in R) for i in R)

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def square(v,m=1):
    return tuple(tuple(m*(dot(v,v)*(i==j)-v[i]*v[j]) for j in R) for i in R)

def moment(points):
    out = ((0,0,0),)*3
    for m,p in points:
        out = add(out,square(p,m))
    return out

def shifted(points,r,d):
    return tuple((m,tuple(a+b for a,b in zip(mv(r,p),d))) for m,p in points)

def orient(t,r):
    return mm(mm(r,t),transpose(r))

def scalar(t,u):
    return dot(u,mv(t,u))

def run_case(name, r, d, d_in_local):
    t = moment(POINTS)
    m = sum(m for m,_ in POINTS)
    local,world = (d,mv(r,d)) if d_in_local else (mv(transpose(r),d),d)
    c = orient(t,r)
    a = add(c,square(world,m))
    b = orient(add(t,square(local,m)),r)
    direct = moment(shifted(POINTS,r,world))
    if a != b or a != direct:
        raise ValueError("placement equality failed")
    return dict(name=name,mass=m,local_offset=local,world_offset=world,
                centered=c,at_reference=a,trace=sum(a[i][i] for i in R),
                witness_unscaled=scalar(a,(1,1,0)))

def build():
    d=(1,2,3); xz=mm(Z,X); zx=mm(X,Z)
    cases=[run_case("center",I,(0,0,0),True),run_case("xz_local",xz,d,True),
           run_case("zx_local",zx,d,True),run_case("xz_world",xz,d,False),
           run_case("xz_reverse_offset",xz,tuple(-q for q in d),True),
           run_case("xz_zero_offset",xz,(0,0,0),True)]
    mistaken=add(orient(moment(POINTS),xz),square(d,12))
    return dict(schema="Z004-paper-placement-v1",length_unit="mm",mass_unit="g",
                tensor_unit="g mm^2",cases=cases,
                mutant_untransformed_offset=dict(matches_local=mistaken==cases[1]["at_reference"],
                   matches_world=mistaken==cases[3]["at_reference"],
                   witness_unscaled=scalar(mistaken,(1,1,0))))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--new-dir",required=True,type=Path)
    out=ap.parse_args().new_dir
    out.mkdir()
    (out/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__ == "__main__":
    main()
