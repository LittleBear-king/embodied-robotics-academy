"""Z034 exact fictional normal-contact cards; no external I/O except reports."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def hard(g, need, qualified=True):
    if not qualified:
        return dict(status="unqualified",normal=None,product=None)
    if g<0:
        return dict(status="invalid_geometry",normal=None,product=None)
    if g>0:
        return dict(status="separated",normal="0",product="0")
    if need<0:
        return dict(status="would_require_pull",normal=None,product=None)
    return dict(status="compatible_static",normal=str(need),product="0")


def soft(g,v,k,c,qualified=True):
    out=dict(status="unqualified",delta=None,raw=None,normal=None,stored=None,store_rate=None,
             power=None,loss=None)
    if not qualified:
        return out
    g,v,k,c=map(F,(g,v,k,c))
    d=max(F(0),-g)
    if g>=0:
        return dict(status="inactive_demo_branch",delta="0",raw=None,normal="0",stored="0",store_rate="0",power="0",loss="0")
    raw=k*d-c*v
    N=max(F(0),raw)
    udot=-k*d*v
    p=N*v
    return dict(status="penalty",delta=str(d),raw=str(raw),normal=str(N),stored=str(k*d*d/2),
                store_rate=str(udot),power=str(p),loss=str(-p-udot))


def step(g,vfree,m,h):
    g,vfree,m,h=map(F,(g,vfree,m,h))
    corrected=max(vfree,-g/h)
    impulse=m*(corrected-vfree)
    return dict(end_gap=str(g+h*corrected),end_velocity=str(corrected),impulse=str(impulse),
                step_average=str(impulse/h))


def run():
    half=F(1,2)
    return dict(hard=dict(touch_unloaded=hard(0,0),touch_supported=hard(0,5),
                          separated=hard(half,5),overlap=hard(-half,5),
                          tensile=hard(0,-2),unqualified=hard(0,5,False)),
                soft=dict(closing=soft(-half,-1,6,2),stationary=soft(-half,0,6,2),
                          separating=soft(-half,1,6,2),clamped=soft(-half,2,6,2),
                          same_depth_stiffer=soft(-half,0,10,2),zero=soft(0,-1,6,2),
                          gap=soft(half,-1,6,2),unknown=soft(-half,-1,6,2,False)),
                steps=dict(free=step(2,-1,2,1),arrival=step(2,-3,2,1),touch=step(0,-3,2,1),half_step=step(0,-3,2,half)))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    output=p.parse_args().new_dir
    output.mkdir()
    (output/"report.json").write_text(json.dumps(run(),indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
