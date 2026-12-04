"""Closed paper replay: no frames, devices, network, or control endpoints."""
import argparse
import csv
from pathlib import Path

PLAN={1:4,2:8,3:12,4:16}
SCENES={
 "normal":((3,"sample",1,1),(7,"sample",2,1),(11,"sample",3,1),(15,"sample",4,1)),
 "delay":((4,"sample",1,1),(9,"sample",2,1),(11,"sample",3,1),(15,"sample",4,1)),
 "loss":((3,"sample",1,1),(11,"sample",3,1),(15,"sample",4,1)),
 "duplicate":((3,"sample",1,1),(4,"sample",1,1),(7,"sample",2,1),(9,"sample",2,1),(11,"sample",3,1),(15,"sample",4,1)),
 "disconnect":((3,"sample",1,1),(6,"down",0,1),(7,"sample",2,1),(11,"sample",3,1)),
 "reconnect":((3,"sample",1,1),(6,"down",0,1),(7,"sample",2,1),(10,"up",0,2),(11,"sample",3,1),(12,"sample",3,2),(15,"sample",4,2)),
 "mixed":((3,"sample",1,1),(4,"sample",1,1),(6,"down",0,1),(10,"up",0,2),(11,"sample",3,1),(13,"sample",3,2),(15,"sample",4,2)),
}
TIE={"down":0,"up":1,"sample":2}

def replay(events):
    epoch,online=1,True
    accepted=set()
    states={}
    marks=[]
    staged={t:[] for t in range(17)}
    for e in events:
        staged[e[0]].append(e)
    for tick in range(17):
        for _,kind,slot,generation in sorted(staged[tick],key=lambda e:(TIE[e[1]],e[2],e[3])):
            if kind=="down":
                if generation==epoch and online:
                    online=False
                    result="link-down"
                else:
                    result="health-ignored"
            elif kind=="up":
                if generation==epoch+1 and not online:
                    online,epoch=True,generation
                    result="epoch-opened"
                else:
                    result="health-ignored"
            elif generation!=epoch:
                result="old-epoch"
            elif not online:
                result="offline"
            elif slot in accepted:
                result="duplicate"
            elif tick>PLAN[slot]:
                result="late"
            else:
                accepted.add(slot)
                result="adopted"
            marks.append((tick,kind,slot,generation,result))
        for slot,deadline in PLAN.items():
            if tick==deadline:
                states[slot]="adopted" if slot in accepted else ("missing" if online else "disconnected")
    return marks,states

def export(path):
    path.mkdir(exist_ok=False)
    raw=[]; evidence=[]; summaries=[]
    for scenario,events in SCENES.items():
        raw.extend((scenario,*event) for event in events)
        marks,states=replay(events)
        evidence.extend((scenario,*r) for r in marks)
        summaries.extend((scenario,s,PLAN[s],v,0) for s,v in states.items())
    for name,head,rows in (
        ("raw.csv",("case","tick","kind","slot","epoch"),raw),
        ("events.csv",("case","tick","kind","slot","epoch","disposition"),evidence),
        ("slots.csv",("case","slot","deadline","state","actions"),summaries),
    ):
        with (path/name).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(head);w.writerows(rows)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    args=p.parse_args()
    if args.new_dir:
        export(args.new_dir)
    print("BF030: seven synthetic trials, 28 planned slots; no device or frames.")
