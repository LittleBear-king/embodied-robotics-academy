import argparse
from fractions import Fraction as F
import json
from pathlib import Path

POINTS={"Q":(1,2),"M":(1,4),"F":(-1,8)}

def row(x,z,d):
    if z<=0:
        return dict(status="outside_domain",reference=None,perturbed=None,residual=None,passed=None)
    u=F(60*x,z)
    v=60*(x+d)/z
    err=v-u
    return dict(status="observed",reference=str(u),perturbed=str(v),residual=str(err),
                passed=abs(err)<=F(3,2))

def analyze(d,points):
    cases={key:row(x,z,F(d)) for key,(x,z) in points.items()}
    usable=[cell for cell in cases.values() if cell["passed"] is not None]
    magnitudes=[abs(F(c["residual"])) for c in usable]
    s=sum(c["passed"] for c in usable)
    return dict(delta=d,rows=cases,passed=s,known=len(usable),
                mean_abs=str(sum(magnitudes)/len(usable)),
                max_abs=str(max(magnitudes)),
                planned_pass_band=[str(F(s,len(cases))),str(F(s+len(cases)-len(usable),len(cases)))])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    report={d:analyze(d,POINTS) for d in ("0","1/20","1/10","1/5","-1/10")}
    report["outside"]=analyze("1/10",POINTS|{"Q":(1,0)})
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
