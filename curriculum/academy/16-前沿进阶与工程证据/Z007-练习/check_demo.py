"""Independent Newton world-component oracle and exact paper hand witnesses."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

def require(flag,id):
    if not flag:
        raise ValueError(id)

def txt(row):
    return [str(v) for v in row]

T=(
 ("right_moving","3/5","4/5",2,0,"rod",-2,40,(36,12,48,0),"compatible"),
 ("left_mirror","-3/5","4/5",-2,0,"rod",2,40,(36,12,48,0),"compatible"),
 ("right_released","3/5","4/5",0,0,"rod",-2,16,(0,12,12,0),"compatible"),
 ("bottom_moving",0,1,2,0,"rod",0,44,(36,0,36,0),"compatible"),
 ("top_rod",0,-1,0,0,"rod",0,-20,(0,120,120,0),"compatible"),
 ("top_string",0,-1,0,0,"string",0,-20,(0,120,120,0),"incompatible_taut_string"),
 ("right_damped","3/5","4/5",2,3,"rod","-7/3",40,(36,12,48,-12),"compatible"),
)

def expected():
    cards=[]
    for ident,s,c,w,b,member,arg,n,e,state in T:
        x,y=3*Q(s),-3*Q(c)
        # Tangent from 90-degree rotation of the radius, not angular acceleration.
        vx,vy=-y*w,x*w
        # Newton force balance with hand-derived inward value and damping per velocity.
        ax,ay=(-Q(n,6)*x-Q(b,18)*vx,-Q(n,6)*y-10-Q(b,18)*vy)
        require(x*vx+y*vy==0 and x*ax+y*ay+vx*vx+vy*vy==0,ident)
        require((x*ay-y*ax)/9==Q(arg),ident)
        energy=(vx*vx+vy*vy,20*(y+3))
        require(energy==e[:2] and sum(energy)==e[2],ident)
        rate=2*(vx*ax+vy*ay)+20*vy
        require(rate==e[3],ident)
        cards.append(dict(id=ident,status=state,member=member,s=str(s),c=str(c),omega=str(w),damping=str(b),
                   alpha=str(arg),inward=str(n),energy=txt(e),r=txt((x,y)),v=txt((vx,vy)),a=txt((ax,ay)),
                   constraint_residual=["0","0","0"],force_residual=["0","0"]))
    cards.append(dict(id="invalid_pair",status="invalid_geometry",s="3/5",c="3/5",omega="2",evidence="-7/25"))
    return dict(schema="Z007-paper-pendulum-v1",units="m kg s rad",model=[2,3,10],cards=cards,
         conservation=[dict(from_id="right_released",at_bottom_omega_squared="4/3"),
                       dict(from_id="right_moving",at_bottom_omega_squared="16/3")])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    want=(json.dumps(expected(),sort_keys=True,indent=2)+"\n").encode("utf-8")
    require(p.parse_args().report.read_bytes()==want,"paper Newton oracle mismatch")
    print("Z007: eight paper cards match independent Newton coordinates and hand energy values")

if __name__=="__main__":
    main()
