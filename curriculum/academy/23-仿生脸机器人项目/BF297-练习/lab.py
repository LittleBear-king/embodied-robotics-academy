"""Exact bootstrap toy distribution for synthetic speaker/session/frame units."""
import argparse,csv
from collections import Counter,defaultdict
from fractions import Fraction as F
from pathlib import Path

BASE=tuple((f"S{s}",f"S{s}-T{t}",f"F{i}",value)
           for s,value in enumerate((0,2,8,10)) for t in range(2) for i in range(2))
def unit_values(rows,unit):
    groups=defaultdict(list)
    for s,t,i,v in rows:
        key=s if unit=="speaker" else t if unit=="session" else (s,t,i)
        groups[key].append(v)
    return tuple(F(sum(v),len(v)) for v in groups.values())
def distribution(values):
    counts=Counter({F(0):1})
    choices=Counter(values)
    for _ in values:
        updated=Counter()
        for a,n in counts.items():
            for b,m in choices.items(): updated[a+b]+=n*m
        counts=updated
    return sorted((k/len(values),v) for k,v in counts.items())
def q(dist,num,den):
    total=sum(v for _,v in dist); acc=0
    for x,v in dist:
        acc+=v
        if den*acc>=num*total: return x
    raise RuntimeError("quantile")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
    raw,summ,dist=[],[],[]
    replicated=tuple((s,t,i+suffix,v) for s,t,i,v in BASE for suffix in ("a","b"))
    for name,rows in (("base",BASE),("copied_frames",replicated)):
        raw.extend((name,*r) for r in rows)
        for unit in ("speaker","session","frame"):
            values=unit_values(rows,unit); d=distribution(values)
            if sum(n for _,n in d)!=len(values)**len(values): raise RuntimeError(unit)
            summ.append((name,unit,len(values),sum(values)/len(values),q(d,1,40),q(d,39,40)))
            dist.extend((name,unit,*r) for r in d)
    if summ[0][2:]!=summ[3][2:] or summ[1][2:]!=summ[4][2:]: raise RuntimeError(summ)
    if out:
        out.mkdir()
        for name,h,rows in (
          ("frames.csv","case,speaker,session,frame,value",raw),
          ("intervals.csv","case,unit,n,point,low_025,high_975",summ),
          ("distribution.csv","case,unit,estimate,ordered_count",dist)):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(rows)
    print(f"{len(raw)} synthetic rows; {len(summ)} unit/replication combinations")
if __name__=="__main__": main()
