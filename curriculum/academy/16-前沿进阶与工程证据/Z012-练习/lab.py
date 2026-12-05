"""Offline synthetic difference and interval arithmetic for paper angles in turns."""
import argparse
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def angle(t,degree): return t**degree
def support(t,degree): return degree*t**(degree-1)
def ts(seq): return [str(x) for x in seq]

def stencil(name,times,degree,center,kind,error=None):
    y=[angle(t,degree) for t in times] if error is None else [a+b for a,b in zip([angle(t,degree) for t in times],error)]
    a,b=times[0],times[-1]
    secant=(y[-1]-y[0])/(b-a)
    if kind=="quadratic_at_center":
        L=center-a; R=b-center
        value=R/(L+R)*(y[1]-y[0])/L+L/(L+R)*(y[2]-y[1])/R
    else:
        value=secant
    expected=support(center,degree)
    return dict(id=name,method=kind,times=ts(times),angles=ts(y),label_time=str(center),
                estimate=str(value),point_reference=str(expected),signed_error=str(value-expected))

def velocity(name,adv,dt,E=Q(0),J=Q(0),epoch=True):
    lo,hi=dt-J,dt+J
    if not epoch: status="different_epoch"
    elif adv is None or len(adv)!=1: status="increment_not_unique"
    elif lo<=0: status="time_unordered"
    else: status="ready"
    band=None
    nominal=None
    if status=="ready":
        d=adv[0]
        v=[a/b for a,b in product((d-E,d+E),(lo,hi))]
        band=ts((min(v),max(v)))
        nominal=str(d/dt)
    return dict(id=name,same_epoch=epoch,increment=ts(adv) if adv is not None else None,time_band=ts((lo,hi)),
                phase_error_bound=str(E),nominal=nominal,band=band,status=status)

def build():
    return dict(schema="Z012-paper-differences-v1",unit_angle="turn",unit_time="s",
       stencils=[
          stencil("quadratic_left",(Q(0),Q(1)),2,Q(0),"secant"),
          stencil("quadratic_mid",(Q(0),Q(1)),2,Q(1,2),"secant"),
          stencil("cubic_center_h1",(Q(-1),Q(1)),3,Q(0),"secant"),
          stencil("cubic_center_hhalf",(Q(-1,2),Q(1,2)),3,Q(0),"secant"),
          stencil("nonuniform_naive",(Q(-1),Q(2)),2,Q(0),"secant"),
          stencil("nonuniform_weighted",(Q(-1),Q(0),Q(2)),2,Q(0),"quadratic_at_center"),
          stencil("nonuniform_cubic",(Q(-1),Q(0),Q(2)),3,Q(0),"quadratic_at_center"),
          stencil("short_quantized",(Q(0),Q(1,10)),1,Q(0),"secant",(Q(-1,100),Q(1,100))),
          stencil("long_quantized",(Q(0),Q(1)),1,Q(0),"secant",(Q(-1,100),Q(1,100))),
       ], intervals=[
          velocity("wrap_qualified",(Q(12,4096),),Q(1,100)),
          velocity("positive_bound",(Q(1,10),),Q(1,10),Q(1,50),Q(1,100)),
          velocity("negative_bound",(Q(-1,10),),Q(1,10),Q(1,50),Q(1,100)),
          velocity("sign_unresolved",(Q(0),),Q(1,10),Q(1,50),Q(1,100)),
          velocity("time_unordered",(Q(1,10),),Q(1,10),Q(1,50),Q(1,10)),
          velocity("increment_ambiguous",(Q(-1,2),Q(1,2)),Q(1,10)),
          velocity("different_epoch",(Q(1,10),),Q(1,10),epoch=False),
       ])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    d=p.parse_args().new_dir; d.mkdir()
    (d/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()

