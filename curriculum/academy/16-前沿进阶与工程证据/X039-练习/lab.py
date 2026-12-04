import argparse
from fractions import Fraction as F
import json
from pathlib import Path

REF=dict(data="D1",preprocess="P1",budget=8,
         labels=[1,1,0,1,1,0,1,1],aggregate="3/4")
KEYS="甲乙丙丁戊己庚辛"

def inspect(row):
    checks={}
    for layer,v in REF.items():
        checks[layer]="unwitnessed" if row[layer] is None else (
            "matched" if row[layer]==v else "different")
    first=next((k for k,v in checks.items() if v!="matched"),None)
    labels=row["labels"]
    return dict(input=row,checks=checks,first_layer=first,
                state="matched" if first is None else checks[first],
                recomputed=str(F(sum(labels),len(labels))) if labels else None,
                overlap_changed=[k for k,x,y in zip(KEYS,REF["labels"],labels) if x!=y]
                if labels is not None else None)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    swap=[1,0,1,1,1,0,1,1]
    cases={
      "甲":{},
      "乙":{"data":"D2"},
      "丙":{"preprocess":"P2","labels":[0,0,0,1,1,0,1,1],"aggregate":"1/2"},
      "丁":{"budget":6,"labels":REF["labels"][:6],"aggregate":"2/3"},
      "戊":{"labels":swap},
      "己":{"aggregate":"3/5"},
      "庚":{"preprocess":None,"labels":swap},
      "辛":{"aggregate":None},
    }
    report={k:inspect(REF|v) for k,v in cases.items()}
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+"\n",
                                           encoding="utf-8")

if __name__=="__main__":
    main()
