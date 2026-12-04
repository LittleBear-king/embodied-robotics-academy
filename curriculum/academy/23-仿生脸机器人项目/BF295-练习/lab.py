"""Fixed synthetic paired-control comparison; not hardware or a compute benchmark."""
import argparse,csv
from dataclasses import dataclass,replace
from fractions import Fraction as F
from pathlib import Path
FIELDS=("capture","compute","calibration","post")
@dataclass(frozen=True)
class Budget:
    capture:str="synthetic-v1"
    compute:str="8-virtual-tokens"
    calibration:str="3-paper-slots"
    post:str="identity-v1"
BASE=Budget()
# Identical case oracles. None means no valid response by the specified cutoff.
TARGET=(0,2,4,2,1,3)
A=(0,1,4,2,None,3)
B=(0,2,4,3,1,3)
BAD=(0,2,4,2,1,3)
CASES=(
 ("matched",BASE,A,B),
 ("capture_shift",replace(BASE,capture="synthetic-v2"),A,BAD),
 ("compute_shift",replace(BASE,compute="16-virtual-tokens"),A,BAD),
 ("calibration_shift",replace(BASE,calibration="6-paper-slots"),A,BAD),
 ("post_shift",replace(BASE,post="presentation-fix-v2"),A,BAD),
 ("unknown_post",replace(BASE,post=""),A,BAD),
 ("two_shifts",replace(BASE,compute="16-virtual-tokens",post="presentation-fix-v2"),A,BAD),
 ("equal_missing",BASE,A,(None,2,4,3,1,3)),
 ("none",BASE,(None,)*6,(None,)*6),
)
def summarize(b,x,y):
    mismatches=tuple(k for k in FIELDS if getattr(b,k)!=getattr(BASE,k))
    if mismatches:
        return "missing_condition" if any(not getattr(b,k) for k in mismatches) else "condition_different", ";".join(mismatches), None,None,None,None,None
    ab=[(abs(a-t),abs(c-t)) for t,a,c in zip(TARGET,x,y) if a is not None and c is not None]
    return ("comparable" if ab else "no_shared_outcome","",sum(a is not None for a in x),
            sum(b is not None for b in y),len(ab),
            F(sum(a for a,b in ab),len(ab)) if ab else None,
            F(sum(b for a,b in ab),len(ab)) if ab else None)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
 conditions,records,summary=[],[],[]
 for name,b,x,y in CASES:
    summary.append((name,*summarize(b,x,y)))
    conditions.extend((name,side,*(getattr(conf,k) for k in FIELDS)) for side,conf in (("A",BASE),("B",b)))
    records.extend((name,i,t,a,c) for i,(t,a,c) in enumerate(zip(TARGET,x,y)))
 if [r[1] for r in summary]!=["comparable",*["condition_different"]*4,"missing_condition","condition_different","comparable","no_shared_outcome"]: raise RuntimeError(summary)
 if summary[0][-5:]!=(5,6,5,F(1,5),F(1,5)) or summary[-2][-5:]!=(5,5,4,F(1,4),F(1,4)): raise RuntimeError(summary)
 if out:
    out.mkdir()
    for name,h,data in (
       ("conditions.csv","trial,side,capture,compute,calibration,post",conditions),
       ("attempts.csv","trial,case,target,output_a,output_b",records),
       ("summary.csv","trial,status,differences,valid_a,valid_b,shared,mae_a_shared,mae_b_shared",summary)):
       with (out/name).open("x",encoding="utf-8",newline="") as f:
         w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(data)
 print(f"{len(summary)} synthetic trials; {len(records)} planned pairs; 2 paired-quality comparisons")
if __name__=="__main__": main()
