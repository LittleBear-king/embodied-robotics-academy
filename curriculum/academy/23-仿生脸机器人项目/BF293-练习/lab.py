"""Separate reachability coverage and quality proxy on synthetic cases."""
import argparse,csv
from pathlib import Path
from fractions import Fraction as F

IDS=("a","b","c","d","e","f")
CASES=(
 ("sparse", (("Y",9),("Y",9),("N",None),("N",None),("N",None),("N",None))),
 ("wide", (("Y",7),("Y",7),("Y",7),("Y",7),("Y",7),("N",None))),
 ("gap", (("Y",8),("Y",None),("N",None),("U",None),("U",None),("N",None))),
 ("none", (("N",None),)*6),
 ("unknown", (("U",None),)*6),
 ("boundary", (("Y",0),("Y",10),("N",None),("N",None),("N",None),("N",None))),
 ("invalid_score", (("Y",11),("N",None),("N",None),("N",None),("N",None),("N",None))),
 ("outside_has_score", (("N",9),("N",None),("N",None),("N",None),("N",None),("N",None))),
)
def audit(data):
    if len(data)!=len(IDS): return ("invalid",)+(None,)*8
    if any(s not in ("Y","N","U") or (v is not None and (s!="Y" or type(v) is not int or not 0<=v<=10)) for s,v in data):
        return ("invalid",)+(None,)*8
    yes=sum(s=="Y" for s,v in data)
    no=sum(s=="N" for s,v in data)
    unk=len(data)-yes-no
    measured=[v for s,v in data if s=="Y" and v is not None]
    return ("valid",yes,no,unk,F(yes,len(data)),F(yes+unk,len(data)),len(measured),
            F(sum(measured),len(measured)) if measured else None,F(sum(measured),len(data)))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
    summary,raw=[],[]
    for label,data in CASES:
        summary.append((label,*audit(data)))
        raw.extend((label,key,*x) for key,x in zip(IDS,data))
    if [r[-2] for r in summary]!=[F(9),F(7),F(8),None,None,F(5),None,None]:
        raise RuntimeError(summary)
    if [r[5:7] for r in summary]!=[(F(1,3),F(1,3)),(F(5,6),F(5,6)),
                                  (F(1,3),F(2,3)),(F(0),F(0)),(F(0),F(1)),
                                  (F(1,3),F(1,3)),(None,None),(None,None)]:
        raise RuntimeError(summary)
    if out:
        out.mkdir()
        for name,h,rows in (
          ("cases.csv","policy,case,reachability,quality_proxy",raw),
          ("summary.csv","policy,status,reachable,unreachable,unknown,coverage_low,coverage_high,scored,conditional_quality,blind_zero_fill",summary),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(rows)
    print(f"{len(CASES)} synthetic groups; {len(raw)} planned rows; no human ratings")
if __name__=="__main__": main()
