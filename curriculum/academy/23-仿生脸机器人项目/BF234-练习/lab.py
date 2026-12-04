from argparse import ArgumentParser
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path
import csv
import sys


@dataclass(frozen=True)
class Frame:
    frame: str
    tick: int | None
    length: int | None
    done: int | None
    arrival: int | None
    mode: str = "global"
    source: str = "exposure-start"
    epoch: str = "camera-1"
    row_offset: int | None = None
    anchor_bound: Q | None = Q(1,2)


TAKES=(
    Frame("f0",0,8,1075,1085),
    Frame("f1",80,12,1064,1090),
    Frame("f2",160,4,1128,1130),
)


def center(f):
    if f.source!="exposure-start":
        return "unknown-source",None,None
    if f.epoch!="camera-1" or f.anchor_bound is None:
        return "unknown-clock-map",None,None
    if f.anchor_bound<0 or f.tick is None or f.tick<0 or f.length is None or f.length<=0:
        return "missing-window",None,None
    if f.mode not in ("global","rolling"):
        return "unknown-readout",None,None
    if f.mode=="rolling" and (f.row_offset is None or f.row_offset<0):
        return "unknown-row",None,None
    row=f.row_offset if f.mode=="rolling" else 0
    ticks=Q(f.tick+row)+Q(f.length,2)
    return "frame-center" if f.mode=="global" else "row-center",1000+ticks/2,f.anchor_bound


def assess(f):
    state,t,e=center(f)
    # done and arrival are already declared on the reference clock.
    if t is None:
        return state,None,None,None,None
    if f.done is None:
        return "no-encode-event",t,e,None,None
    end=t+Q(f.length,4)  # half the exposure duration converted to ms
    if f.done<end-e:
        return "causal-conflict",t,e,None,None
    if f.done<end+e:
        return "end-order-uncertain",t,e,None,None
    if f.arrival is not None and f.arrival<f.done:
        return "event-conflict",t,e,None,None
    gap=f.done-t
    return state,t,e,gap-e,gap+e


f0,f1,f2=TAKES
CASES=(
    ("base-f0",f0,"frame-center"),
    ("base-f1",f1,"frame-center"),
    ("base-f2",f2,"frame-center"),
    ("encoding-later",replace(f1,done=1090,arrival=1100),"frame-center"),
    ("no-encoding",replace(f1,done=None),"no-encode-event"),
    ("unknown-duration",replace(f1,length=None),"missing-window"),
    ("unknown-start",replace(f1,tick=None),"missing-window"),
    ("end-of-frame-not-start",replace(f1,source="end-of-frame"),"unknown-source"),
    ("copied-pts-not-start",replace(f1,source="copied-presentation"),"unknown-source"),
    ("old-clock-epoch",replace(f1,epoch="camera-0"),"unknown-clock-map"),
    ("missing-anchor",replace(f1,anchor_bound=None),"unknown-clock-map"),
    ("rolling-top",replace(f1,mode="rolling",row_offset=0),"row-center"),
    ("rolling-mouth",replace(f1,mode="rolling",row_offset=10),"row-center"),
    ("rolling-row-unknown",replace(f1,mode="rolling"),"unknown-row"),
    ("unknown-readout",replace(f1,mode="undocumented"),"unknown-readout"),
    ("impossible-finish",replace(f1,done=1040),"causal-conflict"),
    ("finish-during-exposure",replace(f1,done=1044),"causal-conflict"),
    ("uncertain-end-order",replace(f1,done=1046),"end-order-uncertain"),
    ("impossible-arrival",replace(f1,arrival=1060),"event-conflict"),
)


def picture():
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="730" height="240" viewBox="0 0 730 240">',
           '<rect width="730" height="240" fill="white"/>']
    def x(t): return float(67+4*(t-1000))
    for i,f in enumerate(TAKES):
        y=46+58*i
        t1=1000+Q(f.tick,2)
        t2=t1+Q(f.length,2)
        _,t,_=center(f)
        lines.append(f'<text x="20" y="{y+4}">{f.frame}</text>')
        lines.append(f'<path d="M67 {y} H602" stroke="#aaa"/>')
        lines.append(f'<path d="M{x(t1):g} {y} H{x(t2):g}" stroke="#16639c" stroke-width="7"/>')
        for event,col in ((t,"#276a34"),(f.done,"#be451c"),(f.arrival,"#6f548a")):
            lines.append(f'<circle cx="{x(event):g}" cy="{y}" r="4" fill="{col}"/>')
    lines.append('<text x="20" y="217">Blue: exposure; green: center; orange: encode done; purple: arrival. Shared ms.</text>')
    return "\n".join(lines+['</svg>',''])


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    dest=p.parse_args().new_dir
    rows,src=[],[]
    by={}
    for case,f,expected in CASES:
        a=assess(f)
        if a[0]!=expected:
            raise RuntimeError((case,a,expected))
        by[case]=a
        rows.append((case,f.frame,*a))
        src.append((case,f.frame,f.tick,f.length,f.done,f.arrival,f.mode,
                    f.source,f.epoch,f.row_offset,f.anchor_bound))
    if [by[f"base-f{i}"][1] for i in range(3)]!=[1002,1043,1081]:
        raise RuntimeError("exposure centers")
    if [f.frame for f in sorted(TAKES,key=lambda f:f.done)]!=["f1","f0","f2"]:
        raise RuntimeError("missing completion inversion")
    if by["rolling-mouth"][1]-by["rolling-top"][1]!=5:
        raise RuntimeError("row timing")
    if by["encoding-later"][1]!=by["base-f1"][1] or by["encoding-later"][3]-by["base-f1"][3]!=26:
        raise RuntimeError("encode and exposure not separated")
    a=("case","frame_id","status","center_ms","anchor_bound_ms","encode_gap_low_ms","encode_gap_high_ms")
    raw=("case","frame_id","start_field_ticks","duration_ticks","encode_done_reference_ms",
         "arrival_reference_ms","shutter","source","clock_epoch","row_offset_ticks","anchor_bound_ms")
    enc=lambda rows: [tuple("unknown" if v is None else v for v in r) for r in rows]
    if dest is not None:
        dest.mkdir()
        for name,h,body in (("checks.csv",a,rows),("events.csv",raw,src)):
            with (dest/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*enc(body)])
        with (dest/"timeline.svg").open("x",encoding="utf-8") as f:
            f.write(picture())
    csv.writer(sys.stdout,lineterminator="\n").writerows([a,*enc(rows)])


if __name__=="__main__":
    main()
