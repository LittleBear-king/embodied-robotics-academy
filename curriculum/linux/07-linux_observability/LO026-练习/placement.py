"""Paper intervals only. No process, scheduler or device access."""
import json
from itertools import product
from sys import argv

WHO="paper-thread@4"
DOMAIN="paper-clock@2"
COLORS=("cpu-A","cpu-B","confirmed-off")
def map_slots(rows,seen_last):
    slots=[set() for _ in range(10)]
    rejected=0
    for who,clock,begin,end,cpu,checked in rows:
        if (who,clock)!=(WHO,DOMAIN) or checked is not True or cpu not in COLORS or any(
                type(v) is not int for v in (begin,end)) or not 0<=begin<end<=10:
            rejected+=1
            continue
        for pos in range(begin,end):
            slots[pos].add(cpu)
    labels=[next(iter(cell)) if len(cell)==1 else "conflict" if cell else "unknown" for cell in slots]
    return {"time":{name:labels.count(name) for name in (*COLORS,"unknown","conflict")},
            "slots":labels,"slots_rejected":rejected,"separate_last_hint":seen_last}

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    def row(b,e,cpu,who=WHO,clock=DOMAIN,checked=True):
        return who,clock,b,e,cpu,checked
    base=[row(0,3,"cpu-A"),row(3,6,"confirmed-off"),row(6,8,"cpu-B")]
    a=map_slots(base,"cpu-B")
    b=map_slots(base+[row(2,4,"cpu-B")],"cpu-B")
    c=map_slots(base+[row(8,10,"cpu-B",who="paper-thread@5"),
                      row(8,10,"cpu-B",clock="second-clock"),
                      row(8,10,"cpu-B",checked=False)],"cpu-A")
    expected={"cpu-A":3,"cpu-B":2,"confirmed-off":3,"unknown":2,"conflict":0}
    need(a["time"]==c["time"]==expected and c["slots_rejected"]==3,"base")
    need(b["time"]=={"cpu-A":2,"cpu-B":2,"confirmed-off":2,"unknown":2,"conflict":2},"conflict")
    grid=0
    opts=[None,"cpu-A","cpu-B","confirmed-off"]
    for x,y,z in product(range(4),repeat=3):
        rows=[row(i,i+1,opts[k]) for i,k in enumerate((x,y,z)) if k]
        d=map_slots(rows,"cpu-B")
        need(d["slots"][:3]==[opts[k] or "unknown" for k in (x,y,z)],"labels")
        need(d["slots"][3:]==["unknown"]*7 and sum(d["time"].values())==10,"coverage")
        grid+=1
    return {"base":a,"overlap":b,"other_identity_or_clock":c,"grids":grid,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
