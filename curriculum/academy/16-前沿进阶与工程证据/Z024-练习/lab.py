"""Paper-only Coulomb friction cards and a split-at-stop example."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def classify(N, force, velocity, paired=True, contact=True, mass=2):
    cols=dict(friction=None,a=None,friction_power=None,max_static=None)
    if not paired:
        return dict(reason="unpaired",**cols)
    if not contact or N is None or N<=0:
        return dict(reason="contact_unqualified",**cols)
    if velocity is None:
        return dict(reason="velocity_unknown",**cols)
    low,high=velocity
    A=F(3,5)*N
    B=F(2,5)*N
    if low<0<high or low==0<high or low<0==high:
        return dict(reason="velocity_branch_unresolved",**cols)
    if low==high==0:
        if abs(force)<=A:
            return dict(reason="stick_admissible",friction=str(-force),a="0",
                        friction_power=["0","0"],max_static=str(A))
        sign=1 if force>0 else -1
        reaction=-sign*B
        return dict(reason="launch_one_sided_branch",friction=str(reaction),
                    a=str((force+reaction)/mass),friction_power=["0","0"],max_static=str(A))
    sign=1 if low>0 else -1
    reaction=-sign*B
    p=sorted([reaction*low,reaction*high])
    return dict(reason="slip",friction=str(reaction),a=str((force+reaction)/mass),
                friction_power=list(map(str,p)),max_static=str(A))


def split_stop(v,m,f,dt):
    t0=m*v/f
    t=min(dt,t0)
    dv=f*t/m
    distance=(v-dv/2)*t
    return dict(stop=str(t0),distance=str(distance),velocity=str(v-dv),friction_work=str(-f*distance))


def cone(force, radius):
    return sum(F(x)**2 for x in force)<=F(radius)**2


def run():
    d=dict(bare=dict(N=10,force=0,velocity=(0,0)),
        mid=dict(force=5),edge=dict(force=6),launch=dict(force=7),mirror_launch=dict(force=-7),
        slip_positive=dict(force=5,velocity=(1,2)),slip_negative=dict(force=0,velocity=(-2,-1)),
        low_normal=dict(N=5,force=5),zero_friction_power=dict(force=-5,velocity=(0,0)),
        ambiguous=dict(force=5,velocity=(0,1)),crosses_zero=dict(force=5,velocity=(-1,1)),
        no_v=dict(force=5,velocity=None),wrong_pair=dict(force=5,paired=False),
        missing_normal=dict(N=None,force=5),not_contact=dict(N=0,contact=False))
    base=dict(N=10,force=0,velocity=(0,0))
    return dict(rows={k:classify(**dict(base,**v)) for k,v in d.items()},
                stop=split_stop(F(2),F(2),F(4),F(2)),
                vector=dict(diagonal=cone((4,5),6),edge=cone((0,6),6),inside=cone((3,4),6)))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
