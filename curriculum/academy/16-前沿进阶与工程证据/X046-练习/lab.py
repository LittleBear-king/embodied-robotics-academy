import argparse
from fractions import Fraction as F
import json
from pathlib import Path

def assess(a_text,b_text,missing=False):
    a,b=F(a_text),F(b_text)
    state=[F(0)]
    for _ in range(4):
        state.append(a*state[-1]+b)
    score=None if missing else state[3]
    return dict(a=a_text,b=b_text,
                role="input_changed" if b!=1 else ("baseline" if a==F(1,2) else "retention_only"),
                trace=[None if missing and i==3 else str(x) for i,x in enumerate(state)],
                at_three=None if score is None else str(score),
                delta_vs_baseline=None if score is None else str(score-F(7,4)),
                passed=None if score is None else score>=F(9,5))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    cases={
      "base":assess("1/2","1"),"lower":assess("2/5","1"),
      "upper":assess("3/5","1"),"extended":assess("7/10","1"),
      "input_changed":assess("1/2","11/10"),"missing_at_three":assess("1/2","1",True),
    }
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(cases,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
