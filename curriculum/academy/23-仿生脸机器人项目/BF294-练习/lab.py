"""Fabricated ratings of a fictitious clip. No raters, video or real data."""
import argparse,csv,itertools
from pathlib import Path
from fractions import Fraction as F

PANELS=(
 ("center",(3,3,3,3,3,3)),
 ("polar",(1,1,1,5,5,5)),
 ("neighbor",(2,2,3,3,4,4)),
 ("gaps",(1,None,3,None,5,None)),
 ("single",(None,3,None,None,None,None)),
 ("empty",(None,)*6),
 ("invalid",(3,3,6,3,None,3)),
)
def result(values):
    picked=[v for v in values if v is not None]
    if any(type(v) is not int or not 1<=v<=5 for v in picked):
        return ("invalid",)+(None,)*11
    pairs=list(itertools.combinations(picked,2))
    return ("descriptive",len(picked),len(values)-len(picked),
            *(picked.count(i) for i in range(1,6)),
            F(sum(picked),len(picked)) if picked else None,
            len(pairs),F(sum(a==b for a,b in pairs),len(pairs)) if pairs else None,
            F(sum(abs(a-b)<=1 for a,b in pairs),len(pairs)) if pairs else None)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
 cases=[]; rows=[]
 for key,values in PANELS:
    cases.extend((key,"fake-clip-A",i,v) for i,v in enumerate(values))
    summary=result(values)
    if summary!=result(values[::-1]): raise RuntimeError(key)
    rows.append((key,*summary))
 if [r[-2] for r in rows]!=[F(1),F(2,5),F(1,5),F(0),None,None,None]: raise RuntimeError(rows)
 if out:
    out.mkdir()
    for name,h,data in (
      ("ratings.csv","panel,clip,slot,synthetic_rating",cases),
      ("summary.csv","panel,status,observed,missing,count1,count2,count3,count4,count5,mean,pairs,exact_pair_share,within_one_share",rows),
    ):
      with (out/name).open("x",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(data)
    with (out/"distribution.txt").open("x",encoding="utf-8") as f:
      print("Paper example only; each # is one synthetic value; - means zero count.",file=f)
      for row in rows:
        key,status,observed,missing,*tail=row
        if status=="invalid":
          print(f"{key}: invalid, no distribution",file=f)
        else:
          bars=" ".join(f"{i}:{'#'*v or '-'}" for i,v in enumerate(tail[:5],1))
          print(f"{key}: {bars} missing:{missing} observed:{observed}",file=f)
 print(f"{len(rows)} synthetic panels; {len(cases)} slots; no human scores")
if __name__=="__main__": main()
