"""Paper CPU-local counters. No kernel interfaces, real data, or network."""
import json
from itertools import product
from sys import argv

EXPECTED={"P","Q","R"}
SCHEMA="paper-schema@3"
CLOCK="paper-clock@4"

def project(rows):
    seen={}
    for cpu,version,clock,era0,era1,t0,t1,a0,a1,s0,s1,lost in rows:
        if cpu not in EXPECTED or cpu in seen:
            return {"state":"rejected","reason":"cohort"}
        d=None
        if (version,clock,t0,t1)==(SCHEMA,CLOCK,10,20) and era0==era1 and era0:
            nums=(a0,a1,s0,s1,lost)
            if all(type(i) is int and i>=0 for i in nums):
                a,s=a1-a0,s1-s0
                if 0<=s<=a and 0<=lost<=a-s:
                    d=[a,s,lost,a-s-lost]
        seen[cpu]=d
    unknown=sorted(k for k in EXPECTED if seen.get(k) is None)
    return {"state":"partial" if unknown else "complete","unknown":unknown,
            "pieces":seen,"total":None if unknown else [sum(v[i] for v in seen.values()) for i in range(4)]}

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    p=("P",SCHEMA,CLOCK,"p1","p1",10,20,90,95,81,85,1)
    q=("Q",SCHEMA,CLOCK,"q4","q4",10,20,2,6,2,4,0)
    r=("R",SCHEMA,CLOCK,"r9","r9",10,20,7,7,6,6,0)
    def mod(row,index,v):
        x=list(row); x[index]=v; return tuple(x)
    cards={
        "base":project([p,q,r]),
        "missing_zero":project([p,q]),
        "switched_epoch":project([p,mod(q,4,"q5"),r]),
        "skew":project([p,mod(q,6,21),r]),
        "wrong_unit_schema":project([p,mod(q,1,"paper-schema@5"),r]),
        "overstated_loss":project([p,mod(q,11,3),r]),
        "duplicate":project([p,q,r,p]),
        "unsigned_subtraction":project([p,mod(q,8,1),r]),
    }
    need(cards["base"]["total"]==[9,6,1,2],"all known")
    need(cards["missing_zero"]["unknown"]==["R"] and cards["missing_zero"]["total"] is None,"zero versus missing")
    need(cards["duplicate"]["state"]=="rejected","roster")
    n=0
    kinds=(0,1,2,3)
    for s in product(kinds,repeat=3):
        rows=[]
        for choice,row in zip(s,(p,q,r)):
            if choice==1:
                rows.append(mod(row,4,"new"))
            elif choice==2:
                rows.append(mod(row,6,21))
            elif choice==3:
                rows.append(row)
        value=project(rows)
        missing=sorted(row[0] for group,row in zip(s,(p,q,r)) if group!=3)
        need(value["unknown"]==missing and value["total"]==(None if missing else [9,6,1,2]),"grid")
        n+=1
    return {"cards":cards,"grids":n,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
