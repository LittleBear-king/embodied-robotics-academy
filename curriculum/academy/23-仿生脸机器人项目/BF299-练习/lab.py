"""Independent executable interpretations of a synthetic ambiguous protocol."""
import argparse,csv
from fractions import Fraction
from pathlib import Path
CASES=(
 ("minus_out",-3,"ref"),("minus_edge",-2,"ref"),("minus_in",-1,"ref"),
 ("center",0,"ref"),("plus_in",1,"ref"),("plus_edge",2,"ref"),
 ("plus_out",3,"ref"),("missing",None,"ref"),("other_clock",2,"other"),
)
def author(delta,clock):
 if delta is None or clock!="ref": return "unknown"
 return "pass" if -2<=delta<=2 else "fail"
def reviewer(delta,clock,revision):
 if clock!="ref" or delta is None: return "unknown"
 allowed={0,1} if revision==1 else {0,1,2}
 return "pass" if abs(delta) in allowed else "fail"
def counts(values):
 n=len(values); yes=values.count("pass"); no=values.count("fail")
 return n,yes,no,n-yes-no,Fraction(yes,yes+no)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
 results=[(name,d,c,author(d,c),reviewer(d,c,1),author(d,c),reviewer(d,c,2)) for name,d,c in CASES]
 diffs=[name for name,d,c,a,r,b,e in results if a!=r]
 if diffs!=["minus_edge","plus_edge"] or any(b!=e for name,d,c,a,r,b,e in results): raise RuntimeError(results)
 rollup=[(name,*counts([row[i] for row in results])) for i,name in enumerate(("before_author","before_reviewer","after_author","after_reviewer"),3)]
 if [r[-1] for r in rollup]!=[Fraction(5,7),Fraction(3,7),Fraction(5,7),Fraction(5,7)]: raise RuntimeError(rollup)
 if out:
  out.mkdir()
  for name,h,rows in (
   ("cases.csv","case,delta,clock,before_author,before_reviewer,after_author,after_reviewer",results),
   ("rollup.csv","reading,planned,pass,fail,unknown,known_pass_fraction",rollup)):
   with (out/name).open("x",encoding="utf-8",newline="") as f:
    w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(rows)
 print(f"{len(results)} paper cases; {len(diffs)} ambiguous before; none after")
if __name__=="__main__": main()
