"""Z025: a fictional scalar signal ledger and exact projected integrator counterexample."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def clip(u,b):
    return min(b,max(-b,u))


def card(u,c,i_limit,i_observed,paired=True,tripped=False,valid=True):
    if not valid or c<=0 or (i_limit is not None and i_limit<=0):
        return dict(status="schema_unqualified",accepted=None,target=None,observed=None,changed=[])
    first=clip(u,c)
    flags=["outer_clamp"] if first!=u else []
    if tripped:
        return dict(status="fault_path",accepted=str(first),target=None,observed=None,changed=flags)
    if i_limit is None:
        return dict(status="downstream_limit_unknown",accepted=str(first),target=None,observed=None,changed=flags)
    tgt=clip(first,i_limit)
    if tgt!=first:
        flags.append("current_target_clamp")
    if not paired:
        return dict(status="unpaired_observation",accepted=str(first),target=str(tgt),observed=None,changed=flags)
    return dict(status="reported" if i_observed is not None else "missing_observation",
                accepted=str(first),target=str(tgt),observed=None if i_observed is None else str(i_observed),changed=flags)


def replay(errors,bound):
    state=0
    states=[]
    outputs=[]
    for err in errors:
        states.append(str(state))
        outputs.append(str(clip(clip(state,3),2)))
        proposed=state+err
        state=proposed if bound is None else clip(proposed,bound)
    return dict(state=states, output=outputs,end=str(state))


def run():
    rows=dict(outer=(8,3,4,F(11,4)),inner=(3,4,2,F(7,4)),both=(8,3,2,F(7,4)),
              neither=(2,3,4,1),mirrored=(-8,3,2,F(-7,4)),equal_bound=(2,2,2,2),
              measured_above_target=(4,3,2,F(9,4)),no_status=(3,3,None,2),
              asynchronous=(3,3,2,4,False),tripped=(3,3,2,0,True,True),
              no_measurement=(3,3,2,None),wrong_unit=(3,3,2,2,True,False,False))
    E=[2]*4+[-1]*5
    return dict(rows={k:card(*v) for k,v in rows.items()},errors=list(map(str,E)),
                plain=replay(E,None),local_projection=replay(E,3),downstream_projection=replay(E,2),
                vector=dict(scales=str(F(3,5)),projected=[str(F(3,5)*k) for k in (3,4)]))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
