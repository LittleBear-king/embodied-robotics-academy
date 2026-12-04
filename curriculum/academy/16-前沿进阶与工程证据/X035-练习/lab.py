import argparse
import json
from fractions import Fraction as F
from pathlib import Path

WINDOWS=((0,10,"A"),(10,20,"B"),(20,30,"C"))
RECORDS=((108,1,14,1),(120,0,15,1),(119,1,18,1),(121,1,19,1),
         (140,0,24,1),(160,0,35,1),(98,3,4,1),(120,0,12,2),(161,0,32,1))

def state(l,u):
    for s,e,tag in WINDOWS:
        if s<=l and u<e:
            return tag
    return None

def observe(data):
    d,r,arrival,era=data
    bounds=None
    tag=None
    if era != 1:
        why="era_mismatch"
    elif d-r<90 or d+r>160:
        why="outside_calibration"
    else:
        lo=F(d-r-100,2)
        hi=F(d+r-100,2)
        bounds=[str(lo),str(hi)]
        tag=state(lo,hi)
        why="mapped" if tag else ("outside_window" if hi<0 or lo>=30 else "uncertain_boundary")
    return dict(bounds=bounds,tag=tag,why=why,arrival_proxy=state(arrival,arrival))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    ticks=range(0,31,5)
    seq=[1,-1]*3
    report=dict(rows={k:observe(r) for k,r in zip("甲乙丙丁戊己庚辛壬",RECORDS)},
                grid=[dict(time=t,tag=state(t,t),measured=False) for t in ticks],
                continuous=dict(linear_at_6=str(F(2)+F(6-2)*(6-4)/(8-4)), past_at_6="2"),
                downsample=dict(even=seq[::2],odd=seq[1::2],
                                pair_means=[str(F(a+b,2)) for a,b in zip(seq[::2],seq[1::2])]))
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
