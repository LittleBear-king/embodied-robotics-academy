import argparse
import json
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

CASES = (
 ("甲",{1:"",2:"G"},None),
 ("乙",{1:"",2:"",3:"",4:"G"},None),
 ("丙",{1:"",2:"",3:"S",4:"G"},None),
 ("丁",{1:"",2:"",3:"",4:"",5:"G"},None),
 ("戊",{1:"",2:""},2),
 ("己",{1:"",3:"G"},None),
 ("庚",{1:"",2:"GS"},None),
 ("辛",{1:"",2:"",3:"",4:""},None),
)

def evaluate(frames, cut, horizon, deadline_first):
    for step in range(1,horizon+1):
        if step not in frames:
            reason="missing"
        elif step == horizon and deadline_first:
            reason="deadline"
        elif "S" in frames[step]:
            reason="failure"
        elif "G" in frames[step]:
            reason="success"
        elif step == horizon:
            reason="deadline"
        elif cut == step:
            reason="external"
        else:
            continue
        success=None if reason in ("missing","external") else reason=="success"
        return dict(status=reason,at=step,success=success,unused=sum(i>step for i in frames))
    raise RuntimeError("invalid horizon")

def grade(h,early):
    rows={key:evaluate(frames,cut,h,early) for key,frames,cut in CASES}
    c=Counter(row["status"] for row in rows.values())
    k=sum(row["success"] is not None for row in rows.values())
    n=len(rows)
    s=c["success"]
    return dict(horizon=h,deadline_first=early,rows=rows,counts=dict(c),known=k,planned=n,
                known_rate=str(F(s,k)) if k else None,bounds=[str(F(s,n)),str(F(s+n-k,n))])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    report=dict(reference=grade(4,False),wrong_priority=grade(4,True),different_scope=grade(5,False))
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
