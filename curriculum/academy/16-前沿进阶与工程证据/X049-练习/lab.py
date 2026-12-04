import argparse
import json
from fractions import Fraction as F
from pathlib import Path

A={"E":(9,10,"eligible"),"H":(20,100,"eligible")}
B={"E":(80,100,"eligible"),"H":(1,10,"eligible")}

def rates(table):
    return {k: F(s,n) for k,(s,n,status) in table.items() if status=="eligible"}

def standard(v,p):
    return p*v["E"]+(1-p)*v["H"]

def bounded(table):
    known=[(s,n) for s,n,ok in table.values() if ok=="eligible"]
    good=sum(s for s,n in known)
    seen=sum(n for s,n in known)
    plan=sum(n for s,n,ok in table.values())
    lo=standard({k:F(s,n) if ok=="eligible" else F(0) for k,(s,n,ok) in table.items()},F(1,2))
    hi=standard({k:F(s,n) if ok=="eligible" else F(1) for k,(s,n,ok) in table.items()},F(1,2))
    return dict(reasons={k:{"status":ok,"numerator":s,"planned":n} for k,(s,n,ok) in table.items()},
                observed_conditional=str(F(good,seen)),equal_band=[str(lo),str(hi)],
                raw_plan_band=[str(F(good,plan)),str(F(good+plan-seen,plan))],
                equal_difference_A_minus_B=[str(F(11,20)-hi),str(F(11,20)-lo)])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    a,b=rates(A),rates(B)
    qa,qb=F(1,11),F(10,11)
    raw_a,raw_b=standard(a,qa),standard(b,qb)
    common={}
    for p0 in (0,F(1,4),F(1,2),F(3,4),1):
        a0,b0=standard(a,p0),standard(b,p0)
        common[str(p0)]=[str(v) for v in (a0,b0,a0-b0)]
    report=dict(raw=[str(raw_a),str(raw_b),str(raw_a-raw_b)],
                layer={k:[str(a[k]),str(b[k]),str(a[k]-b[k])] for k in a},
                common=common,
                decomposition=dict(same_target="1/10",different_mix=str(raw_a-raw_b-F(1,10))),
                partial_missing=bounded(B|{"H":(None,10,"missing")}),
                partial_mismatch=bounded(B|{"H":(1,10,"different_definition")}))
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
