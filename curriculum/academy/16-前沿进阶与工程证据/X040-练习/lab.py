import argparse
from fractions import Fraction as F
import json
from pathlib import Path

ROWS={"P1":1,"P2":1,"P3":0,"P4":1,"H1":1,"H2":0}
LOCK={"assets":"A1","pipeline":"P1","stop":"S1"}
METRIC="5/8"

def assess(lock,rows,claimed):
    checks={k:("unknown" if lock[k] is None else
               ("match" if expect==lock[k] else "different")) for k,expect in LOCK.items()}
    missing=sorted(k for k in ROWS if rows[k] is None)
    changed=sorted(k for k in ROWS if rows[k] is not None and rows[k]!=ROWS[k])
    checks["rows"]="different" if changed else ("unknown" if missing else "match")
    band=[F(),F()]
    for prefix in ("P","H"):
        block=[x for k,x in rows.items() if k.startswith(prefix)]
        s=sum(x==1 for x in block)
        n=len(block)
        band[0]+=F(s,2*n)
        band[1]+=F(s+sum(x is None for x in block),2*n)
    checks["metric"]="unknown" if claimed is None else (
        "match" if claimed==METRIC else "different")
    first=next((k for k,m in checks.items() if m!="match"),None)
    return dict(checks=checks,first=first,accepted=first is None,claimed=claimed,
                unknown_rows=missing,changed_rows=changed,plan_band=list(map(str,band)))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    report={
      "A":assess(LOCK,ROWS,METRIC),
      "B":assess(LOCK,dict(reversed(list(ROWS.items()))),METRIC),
      "C":assess(LOCK|{"assets":"A2"},ROWS,METRIC),
      "D":assess(LOCK|{"pipeline":None},ROWS,METRIC),
      "E":assess(LOCK,ROWS|{"P2":0,"P3":1},METRIC),
      "F":assess(LOCK,ROWS,"2/3"),
      "G":assess(LOCK,ROWS|{"H2":None},None),
      "H":assess(LOCK|{"stop":"S2"},ROWS|{"H2":None},"7/8"),
    }
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
