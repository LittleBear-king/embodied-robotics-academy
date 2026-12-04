"""Synthetic stress matrix, no media, clocks, devices or live perturbations."""
import argparse,csv
from fractions import Fraction as F
from pathlib import Path

# Tick groups: reference(0..1), graded stress(2..4), removal(5..8).
NORMAL=(0,0,1,2,3,0,0,0,0)
CASES=(
 ("noise_quick","noise",NORMAL,(0,)*9,(0,0,1,3,6,4,1,1,0)),
 ("noise_slow","noise",NORMAL,(0,)*9,(0,0,1,2,4,3,2,2,2)),
 ("occlusion","occlusion",(0,)*9,NORMAL,(0,0,1,2,5,3,1,1,1)),
 ("same_average_fast","noise",NORMAL,(0,)*9,(0,0,2,4,7,1,0,0,2)),
 ("same_average_slow","noise",NORMAL,(0,)*9,(0,0,1,2,5,2,2,2,2)),
 ("missing_recovery","noise",NORMAL,(0,)*9,(0,0,1,3,6,4,1,None,0)),
 ("mixed_bad","noise",NORMAL,(0,0,0,1,0,0,0,0,0),(0,0,1,2,4,2,0,0,0)),
 ("bad_schedule","occlusion",(0,)*9,(0,0,1,3,2,0,0,0,0),(0,0,1,2,4,2,0,0,0)),
)
def assess(axis,noise,occlusion,value):
    target,other=(noise,occlusion) if axis=="noise" else (occlusion,noise)
    if any(other): return "mixed",None,None,None,None,None
    if target!=NORMAL: return "wrong_schedule",None,None,None,None,None
    at=None
    for i in range(5,8):
        if all(v is not None and v<=1 for v in value[i:i+2]):
            at=i
            break
    status="recovered" if at is not None else ("unknown_tail" if None in value[5:] else "not_recovered")
    worst=max(value[2:5])
    return status,worst,at,None if at is None else at+1,value[-1],F(sum(value),len(value)) if None not in value else None
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
 detail,summary=[],[]
 for case,axis,n,o,v in CASES:
    summary.append((case,axis,*assess(axis,n,o,v)))
    detail.extend((case,i,"reference" if i<2 else "stress" if i<5 else "recovery",*row) for i,row in enumerate(zip(n,o,v)))
 if [r[2] for r in summary]!=["recovered","not_recovered","recovered","recovered","not_recovered","unknown_tail","mixed","wrong_schedule"]: raise RuntimeError(summary)
 if summary[3][-1]!=summary[4][-1]: raise RuntimeError(summary)
 if out:
    out.mkdir()
    for name,h,data in (
     ("timeline.csv","case,tick,phase,noise,occlusion,error",detail),
     ("summary.csv","case,varied,status,peak_stress,first_good_in_pair,confirmation,last_error,blind_mean",summary),
    ):
      with (out/name).open("x",encoding="utf-8",newline="") as f:
       w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(data)
 print(f"{len(summary)} paper traces; {len(detail)} ticks; no live perturbations")
if __name__=="__main__": main()
