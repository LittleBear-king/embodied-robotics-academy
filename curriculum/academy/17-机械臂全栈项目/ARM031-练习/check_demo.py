import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path


def check(ok,why):
    if not ok: raise SystemExit(why)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    normal_arm=["COMPLETE_SYNTHETIC","3",["2/3","1/3","0"],["8/3","11/3","16/3","2/3","0","0"]]
    normal_wrist=["COMPLETE_SYNTHETIC","1",["0","0","0"],["2","2","2","0","0","0"]]
    ref={
     "normal":(normal_arm,normal_wrist),
     "wrong_owner":(["COMPLETE_SYNTHETIC","2",["1","0","0"],["1","2","3","0","0","0"]],
                    ["COMPLETE_SYNTHETIC","2",["0","1/2","0"],["7/2","3","7/2","0","0","0"]]),
     "missing_mass":(["MASS_UNKNOWN",None,None,None],normal_wrist),
     "missing_center":(["CENTER_UNKNOWN","3",None,None],normal_wrist),
     "missing_tensor":(["TENSOR_UNKNOWN","3",["2/3","1/3","0"],None],normal_wrist),
     "wrist_no_record":(normal_arm,["NO_RECORD",None,None,None]),
    }
    expected={k:{"gate":"LEDGER_READY","bodies":{"arm":a,"wrist":w}} for k,(a,w) in ref.items()}
    expected["duplicate"]={"gate":"DUPLICATE_ID","bodies":{}}
    expected["unassigned"]={"gate":"UNKNOWN_OWNER","bodies":{}}
    check(r["cards"]==expected,"manual cards")
    rows={(m,n,x,y,z):result for m,n,x,y,z,result in r["grid"]}
    keys=set(itertools.product((1,2,3),(1,2),(-1,0,1),(-1,0,1),(-1,0,1)))
    check(len(r["grid"])==len(keys)==162 and set(rows)==keys,"grid")
    for (m,n,x,y,z),out in rows.items():
        total=m+n
        c=(F(m*x,total),F(m*y,total),F(n*z,total))
        # Reduced pair mass times tensor of separating vector (x,y,-z).
        k=F(m*n,total)
        vals=(k*(y*y+z*z),k*(x*x+z*z),k*(x*x+y*y),-k*x*y,k*x*z,k*y*z)
        check(out==["COMPLETE_SYNTHETIC",str(total),list(map(str,c)),list(map(str,vals))],"pair formula")
    check(r["evidence"]=="SYNTHETIC_ONLY" and r["hardware"]=="NOT_RUN" and
          r["units"]=="PAPER_UNITS" and r["actual_fit"]=="NOT_CHECKED","scope")
    print("ARM031: 8 synthetic cards, 162 pair inertia cells, paper units")
