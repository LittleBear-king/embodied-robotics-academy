"""Z032 exact fictional static support certificates, no external inputs."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def det(a,b):
    return a[0]*b[1]-a[1]*b[0]


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def weights(points,c):
    if len(points)==1:
        return [F(1)] if points[0]==c else None
    if len(points)==2:
        a,b=points
        d=sub(b,a)
        e=sub(c,a)
        j=0 if d[0] else 1
        t=F(e[j],d[j])
        return [1-t,t] if all(e[i]==t*d[i] for i in (0,1)) else None
    a,b,c0=points
    d=sub(b,a); e=sub(c0,a); w=sub(c,a)
    D=det(d,e)
    b1=F(det(w,e),D)
    c1=F(det(d,w),D)
    return [1-b1-c1,b1,c1]


def assess(points,c,cap=None,reason="eligible"):
    report=dict(reason=reason,loads=None,geometry=None,capacity=None)
    if reason!="eligible":
        return report
    alpha=weights(points,c)
    if alpha is None or min(alpha)<0:
        report["geometry"]="outside"
        return report
    N=[12*a for a in alpha]
    status="lower_dimension" if len(points)<3 else "boundary" if min(alpha)==0 else "interior"
    report.update(loads=list(map(str,N)),geometry=status,
                  capacity="unlimited_paper_model" if cap is None else "exceeded" if any(n>d for n,d in zip(N,cap)) else "within")
    return report


def run():
    abc=((0,0),(4,0),(0,3))
    rows=dict(inside=assess(abc,(1,1)),edge=assess(abc,(2,F(3,2))),
              vertex=assess(abc,(0,0)),outside=assess(abc,(3,2)),
              a_inactive=assess(abc[1:],(1,1)),segment=assess(abc[1:],(2,F(3,2))),
              one=assess(abc[:1],(0,0)),off_one=assess(abc[:1],(1,1)),
              capped=assess(abc,(1,1),[4,20,20]),
              wrong_time=assess(abc,(1,1),reason="contact_time_unqualified"),
              tilted=assess(abc,(1,1),reason="common_plane_unqualified"),
              external=assess(abc,(1,1),reason="gravity_only_unqualified"),
              dynamic=assess(abc,(1,1),reason="static_contract_unqualified"))
    return dict(rows=rows,extra_witness=dict(tangential_demand="7",triangle_total_bound="6",
                                          square_loads_a=["3","3","3","3"],square_loads_b=["6","0","6","0"]))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
