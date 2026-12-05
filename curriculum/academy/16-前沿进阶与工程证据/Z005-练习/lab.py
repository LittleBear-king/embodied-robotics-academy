"""Pure paper statics bookkeeping for a virtual sheet holder."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

BASE = (((2,0),(0,-18)),((2,1),(5,0)))
ZERO = (0,0)
O = (0,0)
P = (1,-2)

def cross(r,f):
    return r[0]*f[1]-r[1]*f[0]

def delta(a,b):
    return tuple(x-y for x,y in zip(a,b))

def sum_loads(points,couple,origin):
    fx=sum(f[0] for _,f in points)
    fy=sum(f[1] for _,f in points)
    m=couple+sum(cross(delta(p,origin),f) for p,f in points)
    return fx,fy,m

def residual(points,couple,reactions,origin,target):
    mapping=tuple((p,r[:2]) for p,r in reactions)
    total=sum_loads(points+mapping,couple+sum(r[2] for _,r in reactions),origin)
    return delta(total,target)

def serial(w):
    return [str(v) for v in w]

def card(name,points,couple,kind,origin=O,rate=(0,0,0)):
    external=sum_loads(points,couple,origin)
    needed=delta(rate,external)
    rows=[]
    state="unique"
    free=None
    witness=[]
    if kind=="fixed":
        # Base measured about O; target only prescribed for O.
        total_at_origin=delta(rate,sum_loads(points,couple,O))
        rows=[(O,total_at_origin)]
    elif kind=="pin":
        if needed[2]!=0:
            state="inconsistent"
            witness=[str(needed[2])]
        else:
            rows=[(O,(needed[0],needed[1],0))]
    elif kind=="pin_and_vertical":
        b=Fraction(needed[2],4)
        rows=[(O,(needed[0],needed[1]-b,0)),((4,0),(0,b,0))]
        if b<0:
            state="inadmissible_unilateral"
            witness=[str(b)]
    elif kind=="two_fixed":
        state="nonunique"
        free=3
        for u,v,w in ((0,0,0),(2,1,-3)):
            candidate=[(O,(needed[0]-u,needed[1]-v,needed[2]-w-4*v)),((4,0),(u,v,w))]
            if residual(points,couple,candidate,O,rate)!=(0,0,0):
                raise ValueError("family witness")
            witness.append([serial(a) for _,a in candidate])
    else:
        raise ValueError("paper kind")
    residual_at_origin=residual(points,couple,rows,origin,rate) if rows else None
    if rows and residual_at_origin!=(0,0,0):
        raise ValueError("closure")
    return dict(id=name,kind=kind,origin=list(origin),external=serial(external),required=serial(needed),
        status=state,free_dimension=free,target=serial(rate),evidence=witness,
        algebraic_reactions=[dict(at=list(p),components=serial(r)) for p,r in rows],
        closure=None if residual_at_origin is None else serial(residual_at_origin))

def build():
    return dict(schema="Z005-paper-support-v1",length_unit="m",force_unit="N",moment_unit="N m",
        cards=[
           card("fixed_main",BASE,7,"fixed"),
           card("fixed_shifted_reference",BASE,7,"fixed",P),
           card("pin_missing_moment",BASE,7,"pin"),
           card("pin_balanced_couple",BASE,41,"pin"),
           card("pin_and_vertical",BASE,7,"pin_and_vertical"),
           card("vertical_requires_pull",BASE,45,"pin_and_vertical"),
           card("two_fixed",BASE,7,"two_fixed"),
           card("pure_couple",(((1,0),(0,4)),((3,0),(0,-4))),0,"fixed"),
           card("prescribed_momentum_rate",BASE,7,"fixed",O,(3,-2,9)),
        ])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    dst=p.parse_args().new_dir
    dst.mkdir()
    (dst/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
