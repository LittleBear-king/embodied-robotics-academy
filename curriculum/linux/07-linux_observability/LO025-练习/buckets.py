"""Paper event-window and value-bucket accounting; no external inputs."""
from bisect import bisect_right
from itertools import product
from sys import argv
import json

def section(value,borders):
    index=bisect_right(borders,value)-1
    return index if 0<=index<len(borders)-1 else None

def collect(rows):
    seen={}
    event=[0,0]; arriving=[0,0]; delay=[0,0,0]
    out_arr=0
    rejected={"replay":0,"collision":0,"unknown":0,"outside":0}
    for key,scope,t,a,d in rows:
        if scope!="paper-clock@1" or not key or any(type(v) is not int for v in (t,a,d)) or a<t or d<0:
            rejected["unknown"]+=1
            continue
        stamp=(scope,t,a,d)
        if key in seen:
            rejected["replay" if seen[key]==stamp else "collision"]+=1
            continue
        seen[key]=stamp
        ix=section(t,(0,10,20))
        ix_d=section(d,(0,2,5,10))
        if ix is None or ix_d is None:
            rejected["outside"]+=1
            continue
        event[ix]+=1
        delay[ix_d]+=1
        aix=section(a,(0,10,20))
        if aix is None:
            out_arr+=1
        else:
            arriving[aix]+=1
    return {"event":event,"arrival":arriving,"arrived_outside":out_arr,"delay":delay,
            "rejected":rejected}

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    p="paper-clock@1"
    rows=[("A",p,8,9,1),("B",p,9,10,4),("C",p,10,10,2),("D",p,19,20,8)]
    mixed=rows+[rows[0],("A",p,8,9,2),("E",p,20,20,1),("F","other",9,11,1),
                ("G",p,8,7,0),("H",p,8,9,10)]
    sample=collect(mixed)
    need(sample=={"event":[2,2],"arrival":[1,2],"arrived_outside":1,"delay":[1,2,1],
                  "rejected":{"replay":1,"collision":1,"unknown":2,"outside":2}},"manual")
    grid=0
    for t,delta,d,scope in product((-1,0,9,10,19,20),(0,1,2),(-1,0,1,2,4,5,9,10),(p,"other")):
        v=collect([("X",scope,t,t+delta,d)])
        if scope!=p or d<0:
            need(v["rejected"]["unknown"]==1,"unknown")
        elif t<0 or t>=20 or d>=10:
            need(v["rejected"]["outside"]==1,"outside")
        else:
            need(v["event"]==([1,0] if t<10 else [0,1]),"event")
            need(v["delay"]==([1,0,0] if d<2 else [0,1,0] if d<5 else [0,0,1]),"delay")
            need(sum(v["arrival"])+v["arrived_outside"]==1 and
                 v["arrived_outside"]==int(t+delta>=20),"arrival")
        grid+=1
    return {"sample":sample,"grids":grid,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
