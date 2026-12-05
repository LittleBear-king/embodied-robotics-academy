"""Z031: paper-only point-support wrench and coordinate translation."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def minus(a,b):
    return tuple(x-y for x,y in zip(a,b))


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def forces(f,p,c,w,couple,moment_requirement,reason="eligible"):
    z=dict(reason=reason,contact_c=None,contact_p=None,total_c=None,total_p=None,total_o=None,
           total_force=None,friction=None,moment_residual=None)
    if reason!="eligible":
        return z
    if not f or f[2]<=0:
        z["reason"]="normal_contact_unqualified"
        return z
    if couple!=(0,0,0):
        z["reason"]="not_a_point_force"
        return z
    def as_text(xs):
        return list(map(str,xs))
    o=(0,0,0)
    mc=cross(minus(p,c),f)
    mp=cross(minus(c,p),w)
    mo=add(cross(p,f),cross(c,w))
    fc=add(f,w)
    ft2=f[0]**2+f[1]**2
    max2=F(f[2],2)**2
    friction="inside" if ft2<max2 else "boundary" if ft2==max2 else "outside"
    z.update(contact_c=as_text(mc),contact_p=["0","0","0"],total_c=as_text(mc),
             total_p=as_text(mp),total_o=as_text(mo),total_force=as_text(fc),friction=friction,
             moment_residual=as_text(minus(mc,moment_requirement)))
    return z


def run():
    p=(1,-2,0); c=(0,0,3); w=(0,0,-6); m=(-15,-12,3)
    cards={
        "normal":((2,-1,6),(0,0,0),m,"eligible"),
        "boundary":((3,0,6),(0,0,0),(0,0,0),"eligible"),
        "outside":((4,0,6),(0,0,0),(0,0,0),"eligible"),
        "zero_sum_force":((0,0,6),(0,0,0),(0,0,0),"eligible"),
        "offset_requirement":((2,-1,6),(0,0,0),(-13,-13,9),"eligible"),
        "negative_normal":((0,0,-1),(0,0,0),m,"eligible"),
        "uncertain_contact":((0,0,0),(0,0,0),m,"eligible"),
        "local_couple":((2,-1,6),(0,0,1),m,"eligible"),
        "wrong_frame":((2,-1,6),(0,0,0),m,"frame_unqualified"),
        "wrong_time":((2,-1,6),(0,0,0),m,"time_unqualified"),
        "lost_point":((2,-1,6),(0,0,0),m,"point_unqualified"),
    }
    return dict(rows={n:forces(f,p,c,w,d,e,r) for n,(f,d,e,r) in cards.items()},
                physical_context="paper_only")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--new-dir",type=Path,required=True)
    d=parser.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
