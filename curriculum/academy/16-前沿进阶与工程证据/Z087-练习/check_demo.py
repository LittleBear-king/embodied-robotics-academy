import json
import sys
from fractions import Fraction as Q
from pathlib import Path

def need(cond, why):
    if not cond:
        raise SystemExit(why)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_demo.py REPORT")
    d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(d)=={"version","counts","anchors","rows"} and d["version"]=="Z087.paper.1", "root")
    need(len(d["rows"])==576,"length")
    need(d["counts"]==dict(not_fresh=384,no_offset=96,no_model=48,recover=48),"hand counts")
    need(d["anchors"]==dict(cancel=["3","2","3"],frequency2=[2,3],interval=["2","3"],
                           equivalent_load=[["0","0"],["1","1"],["2","2"]],free_at_6=["6","3"]),
         "hand anchors")
    i=0
    cancels=[]
    for f in [0,6]:
        for k in [1,2]:
            for h in [0,1,2]:
                for s in [0,3]:
                    x0=Q(f,k)
                    xa=(1-Q(h,k+h))*x0+Q(h,k+h)*s
                    need(k*xa+h*(xa-s)==f,"balance")
                    need(min(x0,s)<=xa<=max(x0,s),"convex bound")
                    for b in [0,1]:
                        for flag in ["fresh","missing","stale"]:
                            for ob in [False,True]:
                                for mb in [False,True]:
                                    row=d["rows"][i]
                                    need(type(row) is list and len(row)==14, f"row {i} shape")
                                    need(all(type(v) is int for v in row[:5]) and
                                         all(type(v) is bool for v in row[6:8]),f"row {i} type")
                                    # Necessity masks rather than reusing the forward-release routine.
                                    tags=["not_fresh","no_offset","no_model","recover"]
                                    mask=[flag!="fresh",not ob,not mb,True]
                                    status=tags[mask.index(True)]
                                    rec_loaded=flag=="fresh" and ob
                                    rec_free=rec_loaded and mb
                                    raw=(str(xa+b) if flag=="fresh" else {"missing":None,"stale":"3"}[flag])
                                    want=[f,k,h,s,b,flag,ob,mb,str(x0),str(xa),raw,status,
                                          str(xa) if rec_loaded else None,str(x0) if rec_free else None]
                                    need(row==want,f"row {i} differs")
                                    witness = b*(k+h)==h*(x0-s) and b!=0
                                    if rec_free and witness:
                                        need(raw==str(x0) and xa!=x0,"cancel arithmetic")
                                        cancels.append([f,k,h,s,b])
                                    if rec_free:
                                        need(witness==(raw==str(x0) and xa!=x0),"cancel completeness")
                                    i+=1
    need(cancels==[[6,2,1,0,1]],"cancel anchor")
    print(f"Z087: {i} independently verified; one cancellation; hand anchors match")

if __name__=="__main__":
    main()
