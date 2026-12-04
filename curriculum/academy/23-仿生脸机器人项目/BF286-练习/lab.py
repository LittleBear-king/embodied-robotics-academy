"""Fabricated temperature/duty ledger; no sensors, timings, or device testing."""
import argparse,csv
from pathlib import Path
from fractions import Fraction
# Each profile has the same 8-tick opportunity count.
PROFILES={
 "split":(1,0,1,0,1,0,1,0),
 "cluster":(1,1,1,1,0,0,0,0),
 "whole":(1,1,1,1,1,1,1,1),
 "gap":(1,1,None,1,0,0,0,0),
}
DATA=(
 ("cool_split",20,"split","loaded",6,7),
 ("warm_split",30,"split","loaded",9,10),
 ("cool_cluster",20,"cluster","loaded",6,10),
 ("warm_cluster",30,"cluster","loaded",9,13),
 ("cool_empty",20,"cluster","unloaded",4,5),
 ("warm_empty",30,"cluster","unloaded",7,8),
 ("cool_whole",20,"whole","loaded",6,14),
 ("unknown_activity",20,"gap","loaded",6,10),
 ("unknown_env",None,"split","loaded",6,7),
 ("unknown_last",30,"cluster","loaded",9,None),
)
def metrics(profile):
    if None in profile: return None,None,None
    high=span=0
    for s in profile:
        span=span+1 if s else 0
        high=max(high,span)
    return sum(profile),Fraction(sum(profile),len(profile)),high
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
    slots,summ=[],[]
    for case,temp,key,load,first,last in DATA:
        profile=PROFILES[key]; active,duty,high=metrics(profile)
        delta=last-first if first is not None and last is not None else None
        missing=";".join(k for k,val in (("environment",temp),("activity",duty),("endpoint",delta)) if val is None)
        summ.append((case,temp,key,load,len(profile),active,duty,high,first,last,delta,missing))
        slots.extend((case,i,v) for i,v in enumerate(profile))
    if [r[7] for r in summ]!=[1,1,4,4,4,4,8,None,1,4]: raise RuntimeError("segment durations")
    if [r[10] for r in summ]!=[1,1,4,4,1,1,8,4,1,None]: raise RuntimeError("drifts")
    if out:
        out.mkdir()
        for name,h,rows in (
          ("plans.csv","case,ambient_fiction,activity,load,total_ticks,active_ticks,duty,max_consecutive,before,after,drift,missing",summ),
          ("activity.csv","case,index,active",slots)):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(rows)
    print(f"{len(summ)} paper scenarios; {len(slots)} activity slots; split/cluster both duty 1/2")
if __name__=="__main__": main()
