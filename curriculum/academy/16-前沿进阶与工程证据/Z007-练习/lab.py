"""Paper ideal pendulum: algebraic snapshots only, no trajectory or hardware."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

M,L,G=2,3,10
I=M*L*L

def exact(seq):
    return [str(v) for v in seq]

def card(name, s, c, w, damping=0, member="rod"):
    s,c,w=map(Q,(s,c,w))
    if s*s+c*c!=1:
        return dict(id=name,status="invalid_geometry",s=str(s),c=str(c),omega=str(w),
                    evidence=str(s*s+c*c-1))
    alpha=Q(-M*G*L*s-damping*w,I)
    normal=M*L*w*w+M*G*c
    k=I*w*w/2
    u=M*G*L*(1-c)
    rate=I*w*alpha+M*G*L*w*s
    x,y=L*s,-L*c
    vx,vy=L*c*w,L*s*w
    ax,ay=L*(c*alpha-s*w*w),L*(s*alpha+c*w*w)
    force_residual=(M*ax+normal*s+Q(damping*w,L)*c,
                    M*ay+normal*(-c)+M*G+Q(damping*w,L)*s)
    geometry_v=x*vx+y*vy
    geometry_a=x*ax+y*ay+vx*vx+vy*vy
    if any(force_residual) or geometry_v or geometry_a or rate!=-damping*w*w:
        raise ValueError("paper balance")
    return dict(id=name,status="incompatible_taut_string" if member=="string" and normal<0 else "compatible",
       member=member,s=str(s),c=str(c),omega=str(w),damping=str(damping),alpha=str(alpha),
       inward=str(normal),energy=exact((k,u,k+u,rate)),r=exact((x,y)),v=exact((vx,vy)),
       a=exact((ax,ay)),force_residual=exact(force_residual),
       constraint_residual=exact((x*x+y*y-L*L,geometry_v,geometry_a)))

def build():
    s,c=Q(3,5),Q(4,5)
    cards=[card("right_moving",s,c,2),card("left_mirror",-s,c,-2),
           card("right_released",s,c,0),card("bottom_moving",0,1,2),
           card("top_rod",0,-1,0),card("top_string",0,-1,0,member="string"),
           card("right_damped",s,c,2,3),card("invalid_pair",s,s,2)]
    return dict(schema="Z007-paper-pendulum-v1",units="m kg s rad",model=[M,L,G],cards=cards,
                conservation=[dict(from_id=nm,at_bottom_omega_squared=str(Q(2*E,I)))
                              for nm,E in (("right_released",12),("right_moving",48))])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--new-dir",type=Path,required=True)
    dst=ap.parse_args().new_dir
    dst.mkdir()
    (dst/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
