"""Independent paper answer key for raw and published slots."""
import csv,sys
from collections import Counter
from pathlib import Path

SPEC={
 "normal":("3a1 7a2 11a3 15a4","AAAA"),
 "delay":("4a1 9l2 11a3 15a4","AMAA"),
 "loss":("3a1 11a3 15a4","AMAA"),
 "duplicate":("3a1 4d1 7a2 9d2 11a3 15a4","AAAA"),
 "disconnect":("3a1 6h0 7f2 11f3","AXXX"),
 "reconnect":("3a1 6h0 7f2 10u0 11o3 12a3 15a4","AXAA"),
 "mixed":("3a1 4d1 6h0 10u0 11o3 13l3 15a4","AXMA"),
}
D=dict(a="adopted",l="late",d="duplicate",h="link-down",f="offline",
       u="epoch-opened",o="old-epoch")
S=dict(A="adopted",M="missing",X="disconnected")

def require(ok,label):
    if not ok: raise ValueError(label)

def check(p):
    def read(name,keys):
        with (p/(name+".csv")).open(newline="") as f:
            return [tuple(r[k] for k in keys) for r in csv.DictReader(f)]
    events=[]; slots=[]
    for case,(tags,run) in SPEC.items():
        epoch=1
        for bit in tags.split():
            t,status,slot=bit[:-2],bit[-2],bit[-1]
            if status=="u": epoch=2
            event="down" if status=="h" else ("up" if status=="u" else "sample")
            events.append((case,t,event,slot,str(1 if status=="o" else epoch),D[status]))
        slots.extend((case,str(i),str(i*4),S[v],"0") for i,v in enumerate(run,1))
    keys=("case","tick","kind","slot","epoch")
    x=read("slots",("case","slot","deadline","state","actions"))
    require(all(row[-1]=="0" for row in x),"effects")
    require(Counter(x)==Counter(slots),"slot evidence")
    require(Counter(read("raw",keys))==Counter(r[:-1] for r in events),"raw identity")
    require(Counter(read("events",(*keys,"disposition")))==Counter(events),"event diagnosis")
    return len(events)

if __name__=="__main__":
    print("Verified 28 planned slots and",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic events")
