"""Z027 exact two-node teaching thermal network, fictional records only."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def advance(nodes, source, ambient):
    x,s=map(F,nodes)
    exchange=x-s
    expelled=s-ambient
    x1=x+(source-exchange)/2
    s1=s+(exchange-expelled)/4
    return x1,s1,expelled


def report(initial, inputs, reason="eligible"):
    if reason!="eligible":
        return dict(reason=reason,history=None)
    x,s=map(F,initial)
    states=[dict(core=str(x),shell=str(s),energy=str(2*x+4*s),
                 transfer_out=None,mechanical_proxy=str(1+3*x))]
    for source,ambient in inputs:
        x,s,out=advance((x,s),F(source),F(ambient))
        states.append(dict(core=str(x),shell=str(s),energy=str(2*x+4*s),
                           transfer_out=str(out),mechanical_proxy=str(1+3*x)))
    return dict(reason=reason,history=states)


def run():
    rows={
      "early":report((0,0),[(4,0),(0,0),(0,0)]),
      "late":report((0,0),[(0,0),(4,0),(0,0)]),
      "equilibrium":report((4,2),[(2,0)]),
      "shell_only_ambiguous":report((0,0),[],"core_initial_unknown"),
      "ambient_unpaired":report((0,0),[],"ambient_unpaired"),
      "invalid_heat_source":report((0,0),[],"heat_boundary_unqualified"),
      "late_measurement":report((0,0),[],"measurement_unpaired"),
      "wrong_role":report((0,0),[],"holdout_role_unqualified"),
      "ambient_step":report((0,0),[(0,4),(0,4)]),
      "cold_twin":report((0,0),[(0,0)]),
      "warm_twin":report((2,0),[(0,0)])
    }
    lo,hi=(F(0),F(0)),(F(2),F(0))
    path=[]
    for _ in range(3):
        path.append([[str(lo[i]),str(hi[i])] for i in range(2)])
        lo=advance(lo,F(0),F(0))[:2]
        hi=advance(hi,F(0),F(0))[:2]
    return dict(rows=rows,interval_model=path)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
