"""Z030 offline model judgment on frozen fictional classroom records."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def decide(r, b):
    if r[1]<b[0] or b[1]<r[0]:
        return "outside"
    if b[0]<=r[0] and r[1]<=b[1]:
        return "inside"
    return "overlap"


def strs(x):
    return list(map(str,x))


def card(x, ref, delay, energy, reason="eligible"):
    out=dict(reason=reason,prediction=None,residual=None,position=None,
             onset=None,energy_balance=None,energy=None)
    if reason!="eligible":
        return out
    # Frozen2: training-only points (1,2) and (2,4), zero intercept.
    y=2*F(x)
    r=tuple(F(v)-y for v in ref)
    out.update(prediction=str(y),residual=strs(r),position=decide(r,(-1,1)))
    if delay is not None:
        out["onset"]=decide(tuple(map(F,delay)),(0,4))
    if energy is not None:
        source,load,before,after,loss=map(F,energy)
        bal=source-load-(after-before)-loss
        out["energy_balance"]=str(bal)
        out["energy"]="consistent" if bal==0 and loss>=0 else "inconsistent"
    return out


def scope(rows, required):
    gaps=[]
    failures=[]
    for name, keys in required.items():
        for key, good, bad in keys:
            result=rows.get(name,{}).get(key)
            label=f"{name}.{key}"
            if result==bad:
                failures.append(label)
            elif result!=good:
                gaps.append(label)
    return dict(decision="not_supported" if failures else "unresolved" if gaps else "synthetic_only_supported",
                failures=failures,gaps=gaps)


def run():
    records=dict(
        steady_pos=card(2,("15/4","17/4"),None,None),
        steady_neg=card(-2,("-9/2","-4"),None,None),
        reversal=card(1,(0,"1/2"),(3,6),(1,"3/2",3,2,"1/2")),
        warmth=card(1,("3/2","13/4"),None,None),
        wrong_clock=card(2,None,None,None,"timing_unqualified"),
        training_alias=card(2,None,None,None,"holdout_unqualified"),
        wrong_axis=card(2,None,None,None,"axis_unqualified"),
        frozen_change=card(2,None,None,None,"version_unqualified"),
        rebound_no_reference=card(1,None,None,None,"reference_unqualified"),
        energy_counterexample=card(0,(0,0),None,(1,"3/2",3,2,"-1/2")))
    pos=("position","inside","outside")
    onset=("onset","inside","outside")
    energy=("energy","consistent","inconsistent")
    steady=dict(steady_pos=[pos],steady_neg=[pos])
    broad=dict(steady,reversal=[pos,onset,energy],warmth=[pos],disturbance=[pos])
    return dict(model="Frozen2-paper-v1",fit_rows=[[1,2],[2,4]],rows=records,
                steady_only=scope(records,steady),broad=scope(records,broad))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    output=p.parse_args().new_dir
    output.mkdir()
    (output/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
