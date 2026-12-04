"""Paper-only, read-only as to real systems: no paths or host observations."""
from itertools import product
from fractions import Fraction as F
import json
from sys import argv

PLAN={"vision":"v@1","control":"c@4","log":"l@2"}
def project(rows,left=10,right=20):
    found={}
    for role, ident, begin,end,u0,u1 in rows:
        if role not in PLAN or role in found:
            return {"stage":"rejected","reason":"cohort"}
        if ident!=PLAN[role]:
            found[role]=None
        elif any(type(x) is not int or x<0 for x in (begin,end,u0,u1)) or (begin,end)!=(left,right) or u1<u0:
            found[role]=None
        else:
            found[role]=u1-u0
    missing=sorted(k for k in PLAN if found.get(k) is None)
    return {"stage":"partial" if missing else "complete","ticks":found,"unknown":missing,
            "group_ticks":None if missing else sum(found.values())}

def propose(rows, pressure, victim):
    p=project(rows)
    if pressure is None:
        ratio=None
    else:
        identity, start,end, start_total,end_total=pressure
        ratio=(str(F(end_total-start_total,10)) if identity=="fiction-root@1" and
               (start,end)==(10,20) and 0<=end_total-start_total<=10 else None)
    p["paper_stall_fraction"]=ratio
    p["independent_victim_attribution"]=bool(victim==("vision","v@1",16,"paper-independent-witness"))
    return p

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    good=[("vision","v@1",10,20,5,9),("control","c@4",10,20,11,13),("log","l@2",10,20,10,10)]
    pressure=("fiction-root@1",10,20,13,17)
    bad=[("vision","v@2",10,20,5,9)]+good[1:]
    wrong_window=[("vision","v@1",10,21,5,9)]+good[1:]
    match=("vision","v@1",16,"paper-independent-witness")
    cards={
      "complete":propose(good,pressure,None),
      "reused_identity":propose(bad,pressure,None),
      "wrong_window":propose(wrong_window,pressure,None),
      "missing_log":propose(good[:2],pressure,None),
      "duplicate":propose(good+[good[0]],pressure,None),
      "wrong_pressure_scope":propose(good,("fiction-leaf@1",10,20,13,17),None),
      "wrong_victim":propose(good,pressure,("vision","v@2",16,match[3])),
      "independent_victim":propose(good,pressure,match)}
    need(cards["complete"]["group_ticks"]==6 and cards["complete"]["ticks"]["log"]==0,"baseline")
    need(all(cards[k]["group_ticks"] is None for k in ("reused_identity","wrong_window","missing_log")),"unknown")
    need(cards["duplicate"]["stage"]=="rejected","duplicate")
    need(cards["wrong_pressure_scope"]["paper_stall_fraction"] is None,"scope")
    need([k for k,v in cards.items() if v["independent_victim_attribution"]]==["independent_victim"],"victim")
    grid=0
    for opts in product(range(4), repeat=3):
        rows=[]
        for row,op in zip(good,opts):
            role,who,left,right,x,y=row
            if op==1:
                rows.append((role,who+"changed",left,right,x,y))
            if op==2:
                rows.append((role,who,left,right+1,x,y))
            if op==3:
                rows.append(row)
        answer=project(rows)
        lacking=sorted(row[0] for row,i in zip(good,opts) if i!=3)
        need(answer["unknown"]==lacking,"identities and coverage")
        need(answer["group_ticks"]==(None if lacking else 6),"classification")
        grid+=1
    return {"cards":cards,"grids":grid,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
