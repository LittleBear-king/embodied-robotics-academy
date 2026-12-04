"""Paper-only invocation pairing; no process, device or external data access."""
from itertools import product
from sys import argv
import json

def pair(rows, ceiling=20, limit=5):
    start=[(clock,tick) for edge,clock,tick in rows if edge=="begin"]
    end=[(clock,tick) for edge,clock,tick in rows if edge=="finish"]
    if any(edge not in ("begin","finish") or type(tick) is not int or
           not 0<=tick<=ceiling or not clock for edge,clock,tick in rows):
        return ["unknown","bad_input"]
    if len(start)>1 or len(end)>1:
        return ["unknown","ambiguous"]
    if not start:
        return ["unknown","begin_missing"]
    if not end:
        return ["open",ceiling-start[0][1]]
    b,x=start[0]; e,y=end[0]
    if b!=e:
        return ["unknown","clock"]
    if y<x:
        return ["unknown","order"]
    return ["paired",y-x,"within" if y-x<=limit else "late"]

def cohort(rows):
    grouped={}
    for key,edge,clock,tick in rows:
        grouped.setdefault(key,[]).append((edge,clock,tick))
    return {f"{k[0]}/{k[1]}/{k[2]}":pair(v) for k,v in sorted(grouped.items())}

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    x="paper-clock@4"; y="other-clock"
    data=[
      (("A",7,1),"begin",x,2),(("A",7,1),"finish",x,7),
      (("A",7,2),"begin",x,10),(("A",7,2),"finish",x,18),
      (("A",7,3),"begin",x,16),
      (("A",7,4),"finish",x,17),
      (("A",8,1),"begin",x,10),(("A",8,1),"finish",y,13),
      (("A",8,2),"begin",x,12),(("A",8,2),"finish",x,11),
      (("A",8,3),"begin",x,3),(("A",8,3),"begin",x,4),(("A",8,3),"finish",x,9),
      (("B",7,1),"finish",x,7),
    ]
    cases=cohort(data)
    need(cases=={
        "A/7/1":["paired",5,"within"],"A/7/2":["paired",8,"late"],
        "A/7/3":["open",4],"A/7/4":["unknown","begin_missing"],
        "A/8/1":["unknown","clock"],"A/8/2":["unknown","order"],
        "A/8/3":["unknown","ambiguous"],"B/7/1":["unknown","begin_missing"]},"manual")
    need(cases==cohort(data[::-1]),"reverse")
    grid=0
    for begin,end,diff in product((None,0,5,10,15,20),(None,0,5,10,15,20),(False,True)):
        rows=([("begin",x,begin)] if begin is not None else []) + ([("finish",y if diff else x,end)] if end is not None else [])
        r=pair(rows)
        if begin is None:
            want=["unknown","begin_missing"]
        elif end is None:
            want=["open",20-begin]
        elif diff:
            want=["unknown","clock"]
        elif end<begin:
            want=["unknown","order"]
        else:
            want=["paired",end-begin,"within" if end<=begin+5 else "late"]
        need(r==want,"grid")
        grid+=1
    return {"cases":cases,"grids":grid,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
