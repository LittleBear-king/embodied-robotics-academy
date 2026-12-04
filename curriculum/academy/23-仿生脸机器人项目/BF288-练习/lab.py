"""Paper endurance ledger and product-limit arithmetic. No devices or actual trials."""
import argparse,csv
from fractions import Fraction as F
from pathlib import Path
CASES=(
 ("mixed",(("A",2,"failure"),("B",4,"censored"),("C",4,"failure"),
           ("D",6,"censored"),("E",5,"failure"),("F",8,"censored"))),
 ("no_failure",(("A",2,"censored"),("B",4,"censored"),("C",5,"censored"))),
 ("all_failure",(("A",2,"failure"),("B",4,"failure"),("C",5,"failure"))),
 ("one_unknown",(("A",2,"failure"),("B",4,"unknown"),("C",5,"censored"))),
 ("duplicate",(("A",2,"failure"),("A",4,"censored"))),
 ("empty",()),
 ("late_tie",(("A",1,"censored"),("B",3,"failure"),("C",3,"censored"))),
)
def compute(data):
    if not data: return "empty",[]
    if len({r[0] for r in data})!=len(data): return "duplicate",[]
    if any(r[2]=="unknown" for r in data): return "incomplete",[]
    product=F(1); at_risk=len(data); out=[]
    for t in sorted({r[1] for r in data}):
        f=sum(x==t and s=="failure" for _,x,s in data)
        c=sum(x==t and s=="censored" for _,x,s in data)
        product*=F(at_risk-f,at_risk)
        out.append((t,at_risk,f,c,product))
        at_risk-=f+c
    return "descriptive",out
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
    summaries,rows,ledger=[],[],[]
    for name,data in CASES:
        status,curve=compute(data)
        summaries.append((name,status,len(data),curve[-1][0] if curve else None,
                          curve[-1][-1] if curve else None))
        rows.extend((name,*r) for r in curve)
        ledger.extend((name,*r) for r in data)
    if [r[-1] for r in summaries]!=[F(4,9),F(1),F(0),None,None,None,F(1,2)]:
        raise RuntimeError(summaries)
    if out:
        out.mkdir()
        for name,h,rs in (
         ("ledger.csv","case,unit,exposure,terminal",ledger),
         ("risk.csv","case,tick,before_risk,failures,censored,estimate",rows),
         ("summary.csv","case,state,units,last_supported_tick,last_estimate",summaries),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(rs)
        with (out/"timeline.txt").open("x",encoding="utf-8") as f:
            f.write("mixed: each position is one tick, 0 to 8. F=failure, C=censored, blank=not observed\n")
            f.write("     012345678\n")
            for unit,t,kind in CASES[0][1]:
                f.write(f"{unit}    " + "-"*t + ("F" if kind=="failure" else "C") + "\n")
    print(f"{len(CASES)} paper cases; {len(ledger)} units; {len(rows)} risk rows")
if __name__=="__main__": main()
