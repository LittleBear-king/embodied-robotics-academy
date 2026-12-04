from argparse import ArgumentParser
import csv
from pathlib import Path
import sys

TIMES=(0,20,40,60,80,100,120)
BASE=tuple((t,0,t//10) for t in TIMES)
CASES=(
    ("complete",(),BASE,"timeline"),
    ("paused-resumed",((40,"pause"),(80,"resume")),
     ((0,0,0),(20,0,2),(80,1,12),(100,1,14),(120,1,16)),"timeline"),
    ("aborted",((60,"abort"),),BASE[:3],"timeline"),
    ("pause-then-abort",((40,"pause"),(100,"abort")),BASE[:2],"timeline"),
    ("missing-active-slot",(),tuple(r for r in BASE if r[0]!=60),"timeline"),
    ("unclosed-pause",((40,"pause"),),BASE[:2],"timeline"),
    ("observed-in-pause",((40,"pause"),(80,"resume")),
     ((0,0,0),(20,0,2),(40,0,4),(80,1,12)),"pause-sample-conflict"),
    ("stale-after-resume",((40,"pause"),(80,"resume")),
     ((0,0,0),(20,0,2),(80,0,12),(100,1,14)),"epoch-conflict"),
    ("observed-after-abort",((60,"abort"),),BASE[:4],"abort-sample-conflict"),
    ("resume-after-abort",((40,"abort"),(80,"resume")),BASE[:2],"event-transition-conflict"),
    ("resume-without-pause",((40,"resume"),),BASE[:2],"event-transition-conflict"),
    ("duplicate-event",((40,"pause"),(40,"resume")),BASE[:2],"event-order-conflict"),
    ("duplicate-sample",(),BASE+(BASE[-1],),"sample-key-conflict"),
    ("off-grid-sample",(),BASE+((90,0,9),),"sample-key-conflict"),
    ("null-as-observation",(),BASE[:3]+((60,0,None),)+BASE[4:],"invalid-sample-value"),
    ("unordered-samples",(),BASE[::-1],"timeline"),
)


def reconcile(events,samples):
    times=[t for t,_ in events]
    if times!=sorted(set(times)) or any(t not in TIMES for t in times):
        return "event-order-conflict",[]
    by_sample={t:(e,v) for t,e,v in samples}
    if len(by_sample)!=len(samples) or any(t not in TIMES for t in by_sample):
        return "sample-key-conflict",[]
    if any(type(v) is not int for _,_,v in samples):
        return "invalid-sample-value",[]
    active="active"
    epoch=0
    by_event=dict(events)
    output=[]
    for t in TIMES:
        event=by_event.get(t)
        if event is not None:
            if event=="pause" and active=="active":
                active="paused"
            elif event=="resume" and active=="paused":
                active="active"
                epoch+=1
            elif event=="abort" and active!="aborted":
                active="aborted"
            else:
                return "event-transition-conflict",[]
        observed=by_sample.get(t)
        if active!="active":
            if observed is not None:
                return ("pause-sample-conflict" if active=="paused" else "abort-sample-conflict"),[]
            output.append((t,None,active,None))
        elif observed is None:
            output.append((t,epoch,"missing-active",None))
        else:
            e,v=observed
            if e!=epoch:
                return "epoch-conflict",[]
            output.append((t,epoch,"observed",v))
    return "timeline",output


def edges(rows):
    return [(a[0],a[3],b[0],b[3]) for a,b in zip(rows,rows[1:])
            if a[2]==b[2]=="observed" and a[1]==b[1]]


def svg(m):
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="710" height="360" viewBox="0 0 710 360">',
         '<rect width="710" height="360" fill="white"/>']
    for i,case in enumerate(("paused-resumed","aborted","missing-active-slot")):
        y=88+110*i
        def x(t):return 180+4*t
        def v(a):return y-2*a
        out.append(f'<text x="18" y="{y-15}">{case}</text>')
        out.append(f'<path d="M180 {y} H660" stroke="#aaa"/>')
        for t,_,state,a in m[case]:
            if state=="observed":
                out.append(f'<circle cx="{x(t)}" cy="{v(a)}" r="4" fill="#165baa"/>')
            else:
                color={"paused":"#b36519","aborted":"#a03731","missing-active":"#665288"}[state]
                out.append(f'<rect x="{x(t)-5}" y="{y-5}" width="10" height="10" fill="{color}"/>')
        for t,a,u,b in edges(m[case]):
            out.append(f'<line x1="{x(t)}" y1="{v(a)}" x2="{x(u)}" y2="{v(b)}" stroke="#165baa"/>')
    return "\n".join(out+['<text x="18" y="342">Blue: observed. Amber: pause. Red: abort. Purple: active missing.</text>',"</svg>",""])


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    out=p.parse_args().new_dir
    final,src,log,spans,display=[],[],[],[],{}
    for name,events,obs,expected in CASES:
        state,rows=reconcile(events,obs)
        if state!=expected:
            raise RuntimeError((name,state,expected))
        display[name]=rows
        final.append((name,state,len(rows),sum(r[2]=="observed" for r in rows),len(edges(rows))))
        src.extend((name,"event",t,"unknown",e) for t,e in events)
        src.extend((name,"sample",t,e,v) for t,e,v in obs)
        log.extend((name,*r) for r in rows)
        spans.extend((name,*s) for s in edges(rows))
    if display["paused-resumed"]!=[(0,0,"observed",0),(20,0,"observed",2),
        (40,None,"paused",None),(60,None,"paused",None),(80,1,"observed",12),
        (100,1,"observed",14),(120,1,"observed",16)]:
        raise RuntimeError("pause gold")
    if edges(display["missing-active-slot"])!=[(0,0,20,2),(20,2,40,4),
        (80,8,100,10),(100,10,120,12)] or display["complete"]!=display["unordered-samples"]:
        raise RuntimeError("gap/order gold")
    head=("case","outcome","exported_slots","observed_slots","drawn_edges")
    if out is not None:
        out.mkdir()
        for name,h,data in (
          ("checks.csv",head,final),
          ("sources.csv",("case","record_type","time_ms","epoch","value_or_event"),src),
          ("timeline.csv",("case","time_ms","epoch","state","observed_value"),log),
          ("edges.csv",("case","from_ms","from_value","to_ms","to_value"),spans)):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*[tuple(
                    "unknown" if v is None else v for v in r) for r in data]])
        with (out/"gaps.svg").open("x",encoding="utf-8") as f:
            f.write(svg(display))
    csv.writer(sys.stdout,lineterminator="\n").writerows([head,*final])


if __name__=="__main__":
    main()
