"""Z029 interval timing of fixed paper-only cards."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def difference(later, earlier):
    return later[0]-earlier[1],later[1]-earlier[0]


def times(xs):
    return list(map(str,xs))


def onset(samples, hold):
    last_no=None
    first=None
    yes=0
    for t,flag in samples:
        if flag=="yes":
            if first is None:
                first=t
            yes+=1
            if last_no is not None and yes>=hold:
                return last_no,first
        else:
            yes=0
            first=None
            if flag=="no":
                last_no=t
    return None


def assess(samples, send, effective, load, arrival, reason="eligible"):
    out=dict(reason=reason,onset=None,send_to_motor=None,effective_to_motor=None,
             motor_to_load=None,motor_to_arrival=None)
    if reason!="eligible":
        return out
    w=onset(samples,2)
    if w is None:
        out["reason"]="bracket_or_hold_missing"
        return out
    out["onset"]=times(w)
    for name,a,b in (("send_to_motor",w,send),("effective_to_motor",w,effective),
                     ("motor_to_load",load,w),("motor_to_arrival",arrival,w)):
        if a is not None and b is not None:
            out[name]=times(difference(a,b))
    return out


def run():
    seq=((5,"no"),(7,"no"),(9,"yes"),(10,"yes"))
    s=(0,1); e=(3,4); l=(10,11); ar=(13,14)
    cards=dict(good=assess(seq,s,e,l,ar),
               uncertain_sample=assess(((5,"no"),(7,"unsure"),(9,"yes"),(10,"yes")),s,e,l,ar),
               early_glitch=assess(((5,"no"),(6,"yes"),(7,"no"),(9,"yes"),(10,"yes")),s,e,l,ar),
               overlap=assess(seq,s,(8,10),l,ar),
               no_load=assess(seq,s,e,None,ar),
               right_censored=assess(seq[:-1],s,e,l,ar),
               left_censored=assess(((9,"yes"),(10,"yes")),s,e,l,ar),
               wrong_event=assess(seq,s,e,l,ar,"command_unbound"),
               wrong_clock=assess(seq,s,e,l,ar,"timebase_unbound"),
               processed_republication=assess(seq,s,e,l,ar,"witness_not_independent"))
    # Ticks in two event reports: common translation cancels in their difference.
    m=(F(7),F(9)); a=(F(3),F(4))
    shared=difference(m,a)
    marg=difference((m[0]-2,m[1]+2),(a[0]-2,a[1]+2))
    return dict(rows=cards,shared_offset=times(shared),separate_offset=times(marg),
                same_screen_delta_witness=dict(apparent="6",offset="2",conditional_actual="4"))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
