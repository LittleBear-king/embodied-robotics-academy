import argparse
from fractions import Fraction as F
import json
from pathlib import Path

A=((0,0,"1/5"),(2,3,"2/5"),(4,6,"3/5"),(6,10,"4/5"))
B=((0,0,"1/5"),(2,2,"3/10"),(4,4,"1/2"),(6,6,"7/10"),(8,8,"3/4"),(10,10,"3/4"))
RECORDS={"A":(A,True),"B":(B,True),"B_cut":(B[:-1],False)}
QUERIES={"step4":(4,None),"step5":(5,None),"step6":(6,None),
         "wall5":(None,5),"wall6":(None,6),"joint":(4,5)}

def latest(seq,s,t):
    valid=[r for r in seq if (s is None or r[0]<=s) and (t is None or r[1]<=t)]
    return valid[-1] if valid else None

def reached(seq,complete,floor):
    first=next((p for p in seq if p[1]<=10 and F(p[2])>=floor),None)
    status="reached" if first else ("covered_no_seen_hit" if complete else "incomplete")
    return dict(status=status,point=first)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    budget={q:{k:latest(v,*bounds) for k,(v,_) in RECORDS.items() if k!="B_cut"}
            for q,bounds in QUERIES.items()}
    quality={str(floor):{k:reached(v,complete,floor) for k,(v,complete) in RECORDS.items()}
             for floor in (F(7,10),F(4,5))}
    dest.mkdir()
    report=dict(budget=budget,target_by_ten=quality)
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
