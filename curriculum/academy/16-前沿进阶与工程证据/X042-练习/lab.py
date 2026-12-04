import argparse
from fractions import Fraction as F
import json
from pathlib import Path

DATA={"K":(8,4,6,5),"L":(7,5,5,5),"M":(6,5,3,4),"N":(7,6,4,5)}
CELL_NAMES=("a0c0","a1c0","a0c1","a1c1")

def mean(xs):
    return str(F(sum(xs),len(xs)))

def analyze(missing=None, altered_light=None):
    output={}
    baseline_lows=[]
    baseline_highs=[]
    ok=[]
    for name,(p,q,r,s) in DATA.items():
        status="missing_score" if name==missing else (
            "different_light" if name==altered_light else "eligible")
        a0=None if status!="eligible" else q-p
        a1=s-r
        output[name]=dict(status=status,appearance_c0=a0,appearance_c1=a1,
                          interaction=None if a0 is None else a1-a0)
        baseline_lows.append(-p if a0 is None else a0)
        baseline_highs.append(10-p if a0 is None else a0)
        if a0 is not None:
            ok.append(a0)
    return dict(rows=output,observed_c0=mean(ok),
                planned_c0_band=[mean(baseline_lows),mean(baseline_highs)],
                observed_pairs=len(ok))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    vals=list(DATA.values())
    by_column=[mean(c) for c in zip(*vals)]
    report=dict(cells=dict(zip(CELL_NAMES,by_column)),
                complete=analyze(),missing_m=analyze(missing="M"),
                confounded_m=analyze(altered_light="M"),
                summary=dict(appearance_c0=mean([q-p for p,q,r,s in vals]),
                             appearance_c1=mean([s-r for p,q,r,s in vals]),
                             contact_a0=mean([r-p for p,q,r,s in vals]),
                             contact_a1=mean([s-q for p,q,r,s in vals]),
                             both_vs_base=mean([s-p for p,q,r,s in vals]),
                             interaction=mean([(s-r)-(q-p) for p,q,r,s in vals])))
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
