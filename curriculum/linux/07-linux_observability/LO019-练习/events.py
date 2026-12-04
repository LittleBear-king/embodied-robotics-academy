"""Offline bookkeeping, no process controls, no real monitoring."""
from itertools import product
import json
from sys import argv

def differences(first,last):
    if first is None or last is None:
        return None
    key,t,vec=first
    key1,t1,vec1=last
    if not key or key!=key1 or type(t) is not int or type(t1) is not int or t1<=t:
        return None
    if len(vec)!=3 or len(vec1)!=3 or any(type(n) is not int or n<0 for n in (*vec,*vec1)):
        return None
    out=[v-u for u,v in zip(vec,vec1)]
    return out if min(out)>=0 else None

def assess(first,last,target,exit_seen,receipts):
    counts=differences(first,last)
    result={"delta":counts,"exit_attributed":False}
    if counts is None:
        return result|{"evidence":"unknown"}
    m,o,k=counts
    result["evidence"]="kill_count" if k else "oom_count" if o else "max_count" if m else "counter_zero"
    scope,start,_=first
    _,end,_=last
    matches=[(t,peer) for sc,t,peer,kind in receipts
             if sc==scope and start<t<=end and peer==target and kind=="oom-victim"]
    result["exit_attributed"]=bool(k and exit_seen is True and len(matches)==1)
    return result

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    s="local/group-A@1"; p="inclusive/root@1"; v="visual@7"
    a=(s,1,(10,2,1))
    b=(s,5,(12,2,1)); c=(s,5,(12,3,1)); d=(s,5,(12,3,2))
    witness=(s,4,v,"oom-victim")
    examples={
        "reclaimed_or_unresolved":assess(a,b,v,True,[]),
        "oom_without_kill":assess(a,c,v,True,[]),
        "count_only":assess(a,d,v,True,[]),
        "matched":assess(a,d,v,True,[witness]),
        "wrong_epoch":assess(a,(s,5,(12,3,2)),v,True,[(s,4,"visual@8","oom-victim")]),
        "different_view":assess(a,(p,5,(12,3,2)),v,True,[witness]),
        "observed_zero":assess(a,(s,5,(10,2,1)),v,True,[]),
    }
    need([x["evidence"] for x in examples.values()]==
         ["max_count","oom_count","kill_count","kill_count","kill_count","unknown","counter_zero"],"oracle")
    need([k for k,x in examples.items() if x["exit_attributed"]]==["matched"],"causal oracle")
    invalid=[None,(s,1,(10,2,1)),(s,5,(9,2,1)),(s,5,(True,2,1)),(s,5,(12,2)),(p,5,(12,3,2))]
    for data in invalid:
        need(differences(a,data) is None,"bad endpoint")
    grid=0
    for m,o,k,exit_seen,w in product(range(3),range(3),range(3),range(2),range(5)):
        sets=[[],[witness],[(s,1,v,"oom-victim")],
              [(p,4,v,"oom-victim")],[witness,witness]]
        res=assess(a,(s,5,(10+m,2+o,1+k)),v,bool(exit_seen),sets[w])
        need(res["delta"]==[m,o,k],"vector")
        need(res["exit_attributed"]==(k!=0 and exit_seen!=0 and w==1),"grid cause")
        grid+=1
    return {"examples":examples,"invalid":len(invalid),"grids":grid,"mode":"synthetic-only"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
