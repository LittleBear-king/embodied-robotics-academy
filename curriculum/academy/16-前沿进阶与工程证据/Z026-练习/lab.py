"""Z026 exact quarter-phase evidence for a fictional rotating diagram."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def qfit(x):
    a,b,c,d=map(F,x)
    if a+c!=b+d:
        raise ValueError("not exact single-harmonic plus offset on this grid")
    return [(a+c)/2,(a-c)/2,(b-d)/2]


def evidence(rows, status):
    result=dict(status=status,fit=None,phase_step=None,period_steps=None,time_law_8_absolute=None)
    if status!="eligible":
        return result
    turns=[r[1] for r in rows]
    values=[r[2] for r in rows]
    t=rows[1][0]-rows[0][0]
    if any(b-a!=F(1,4) for a,b in zip(turns,turns[1:])) or any(b[0]-a[0]!=t for a,b in zip(rows,rows[1:])):
        raise ValueError("quarter/constant speed assumption failed")
    if turns[0] != 0 or rows[0][0]!=0:
        raise ValueError("unbound phase anchor")
    result.update(fit=list(map(str,qfit(values))),phase_step="1/4",period_steps=4*t)
    # Period-eight time hypothesis, sampled only at exact quarter-time phases.
    reference=[4,-1,-2,3]
    results=[]
    for ticks,_,y in rows:
        period_code=F(ticks,2)
        if period_code.denominator!=1:
            results.append(None)
        else:
            results.append(abs(y-reference[period_code.numerator%4]))
    result["time_law_8_absolute"]=results
    return result


def run():
    values=[4,-1,-2,3]
    slow=[(2*i,F(i,4),y) for i,y in enumerate(values)]
    fast=[(i,F(i,4),y) for i,y in enumerate(values)]
    names=dict(slow=evidence(slow,"eligible"),fast=evidence(fast,"eligible"),
               wrong_anchor=evidence(fast,"anchor_unbound"),epoch_change=evidence(fast,"epoch_unbound"),
               unpaired_reference=evidence(fast,"reference_unbound"),
               missing_bin=evidence(fast[:3],"coverage_unqualified"))
    alias=dict(sampled_quarter=dict(k1=[i%4 for i in range(4)],k5=[(5*i)%4 for i in range(4)]),
               eighth_grid_witness=dict(index=1,k1=1%8,k5=5%8))
    return dict(rows=names,alias=alias,
                rotate_report=list(map(str,qfit([-1,-2,3,4]))),
                stagnant=dict(all_phase_zero=[0,0,0,0],identifiable=["offset_plus_cosine"],unavailable=["sine","separate_offset","separate_cosine"]))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
