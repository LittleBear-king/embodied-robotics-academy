"""Z021: dimensionless synthetic two-side teaching cards, exact arithmetic."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def run_card(r):
    fields=("x","vx","delta","torque","p_into_element","p_to_load","stored_rate","loss_rate")
    out=dict.fromkeys(fields)
    if r["mod"]!="classroom-v1" or r["direction"] not in (-1,1) or r["ratio"]<=0:
        return dict(reason="wrong_transform",**out)
    f=F(r["direction"],r["ratio"])
    x=f*(r["motor"]-r["motor_zero"])
    vx=f*r["vm"]
    out.update(x=str(x),vx=str(vx))
    if r["load"] is None or r["vl"] is None:
        return dict(reason="load_unobserved",**out)
    if r["epoch"]!="clock-A" or r["tm"]!=r["tl"]:
        return dict(reason="pair_unbound",**out)
    if not r["engaged"]:
        return dict(reason="elastic_model_unqualified",**out)
    d=x-r["load"]
    dv=vx-r["vl"]
    t=6*d+2*dv
    out.update(delta=str(d),torque=str(t),p_into_element=str(t*vx),
               p_to_load=str(t*r["vl"]),stored_rate=str(6*d*dv),loss_rate=str(2*dv*dv))
    return dict(reason="eligible",**out)


def run():
    b=dict(mod="classroom-v1",direction=1,ratio=4,motor=9,motor_zero=1,vm=4,
           load=F(3,2),vl=F(1,2),tm=3,tl=3,epoch="clock-A",engaged=True)
    changes=dict(loaded={},mirrored=dict(direction=-1,motor=-7,vm=-4),
                 equal_speed=dict(vl=F(1)),wrong_model=dict(mod="other"),
                 missing_output=dict(load=None,vl=None),same_motor_other_load=dict(load=F(5,2),vl=F(1)),
                 blocked=dict(vl=F(0)),release=dict(vl=F(2)),
                 asynchronous=dict(tl=4),other_epoch=dict(epoch="clock-B"),
                 no_engagement=dict(engaged=False),invalid_ratio=dict(ratio=0))
    return dict(rows={name:run_card(dict(b,**chg)) for name,chg in changes.items()},
                inertia=dict(rotor="1/2",motor_referred="11/16",rotor_at_load="8",locked_load_referred="11"))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
