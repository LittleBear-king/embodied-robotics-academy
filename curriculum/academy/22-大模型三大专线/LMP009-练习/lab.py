"""Synthetic paired cold/warm trials; no server involved."""
from dataclasses import dataclass
from collections import defaultdict
from fractions import Fraction as F
import json

@dataclass(frozen=True)
class Trial:
    cycle:str
    workload:str
    seen:tuple  # (accepted, ready, first_visible, complete)

DEMO=[Trial("a","short",(0,80,100,140)),Trial("a","short",(200,200,220,260)),
      Trial("a","short",(300,300,325,365)),
      Trial("b","long",(0,100,130,200)),Trial("b","long",(250,250,280,350)),
      Trial("b","long",(400,400,435,505))]

def summarize(trials):
    groups=defaultdict(list)
    for row in trials:
        a,r,f,e=row.seen
        if not a<=r<=f<=e:raise ValueError("invalid timeline")
        groups[row.cycle].append(row)
    first=[]; warm=[]; pairs=[]
    average=lambda v:sum(v,F(0))/len(v) if v else None
    for key,rows in sorted(groups.items()):
        rows=sorted(rows,key=lambda r:r.seen[0])
        if len({r.seen[0] for r in rows})!=len(rows): raise ValueError("ambiguous first")
        if len({r.workload for r in rows})!=1:raise ValueError("unmatched workload")
        def parts(row):
            a,r,f,e=row.seen
            return dict(ready_wait=r-a,ready_to_first=f-r,ttfv=f-a,total=e-a)
        cold=parts(rows[0]); more=list(map(parts,rows[1:]))
        first.append(cold["ttfv"]); warm +=[x["ttfv"] for x in more]
        baseline=average([x["ttfv"] for x in more])
        pairs.append(dict(cycle=key,workload=rows[0].workload,first=cold,
                         warm=more,ttfv_delta=cold["ttfv"]-baseline if baseline is not None else None))
    return dict(pairs=pairs,first_count=len(first),warm_count=len(warm),
                first_mean=average(first),warm_mean=average(warm),
                paired_delta=average([x["ttfv_delta"] for x in pairs if x["ttfv_delta"] is not None]))

if __name__=="__main__":print(json.dumps(summarize(DEMO),default=str,indent=2))
