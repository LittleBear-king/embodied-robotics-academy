import json
import sys
from itertools import product
from pathlib import Path

def need(ok,why):
    if not ok:
        raise SystemExit(why)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_demo.py REPORT")
    d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(d)=={"version","counts","technical","anchors","rows"} and d["version"]=="Z090.paper.1","root")
    need(len(d["rows"])==384,"row count")
    need(d["counts"]==dict(outside_scope=192,missing_materials=96,wrong_version=48,
                           technical_fail=16,technical_unknown=16,await_action=12,
                           await_authority=2,approve_offline=2),"hand decisions")
    need(d["technical"]=={"pass":16,"unknown":16,"fail":16},"hand technical")
    need(d["anchors"]==dict(edge=["pass","pass","unknown","fail"],
                           base=dict(technical="pass",action="closed",nonblocking="open",
                                     decision="approve_offline"),
                           altered=["await_authority","await_action","outside_scope"]),"hand anchors")
    action_names={"open":"open","submitted":"needs_check","confirmed":"closed","old_epoch":"stale_evidence"}
    ranges=[(0,0),(3,4),(3,5),(5,6),(-1,0),(-2,-1)]
    accept=set(range(9))
    classes=[]
    n=0
    for (lo,hi),s,m,v,a,h in product(ranges,(False,True),(False,True),(False,True),(False,True),action_names):
        row=d["rows"][n]
        need(type(row) is list and len(row)==7 and all(type(x) is bool for x in row[1:5]),f"row {n} types")
        need(row[:6]==[[lo,hi],s,m,v,a,h],f"row {n} fields")
        pts=set(range(lo*2,hi*2+1))
        inside=pts&accept
        cat="pass" if inside==pts else ("unknown" if inside else "fail")
        masks=(not s,not m,not v,cat=="fail",cat=="unknown",h!="confirmed",not a,True)
        reasons=("outside_scope","missing_materials","wrong_version","technical_fail",
                 "technical_unknown","await_action","await_authority","approve_offline")
        decision=reasons[masks.index(True)]
        technical=None if not (s and m and v) else cat
        want=dict(technical=technical,action=action_names[h],nonblocking="open",decision=decision)
        need(row[6]==want,f"row {n} result")
        if decision=="approve_offline":
            classes.append(tuple(row[0]))
        n+=1
    need(classes==[(0,0),(3,4)],"two approvals")
    print("Z090: independent 384 rows, two scoped approvals, set/mask and hand anchors verified")

if __name__=="__main__":
    main()
