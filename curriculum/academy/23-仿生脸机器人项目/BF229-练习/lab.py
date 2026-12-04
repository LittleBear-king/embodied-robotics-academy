from argparse import ArgumentParser
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
import csv
import sys

# Stable fixture: each phase has two replays of the same synthetic observation.
@dataclass(frozen=True)
class Entry:
    day: int
    zero: tuple | None
    peak: tuple | None
    refs: tuple | None
    assembly: str = "A"
    card: str = "fixed-v1"


def row(day, z=0, a=12, offset=0, assembly="A"):
    return Entry(day,(z+offset,)*2,(z+a+offset,)*2,(offset,)*2,assembly)


BASE = row(0)
CASES = {
    "slow": (BASE,row(1,a=11),row(2,a=10),row(3,a=8),row(4,a=7)),
    "view": (BASE,row(1,offset=4),row(2,offset=-3)),
    "offset-only": (BASE,row(1,z=4),row(2,z=5)),
    "assembly": (BASE,row(1,a=12),row(2,a=8,assembly="B"),row(3,a=7,assembly="B")),
    "assembly-return": (BASE,row(1,a=8,assembly="B"),row(2,a=7),row(3,a=7)),
    "jitter": (BASE,replace(row(1),zero=(0,1),peak=(11,12)),
               replace(row(2),zero=(0,-1),peak=(12,13))),
    "boundary": (BASE,row(1,a=9),row(2,a=9)),
    "spike": (BASE,row(1,a=7),row(2,a=12),row(3,a=7)),
    "missing": (BASE,row(1,a=7),replace(row(2,a=7),peak=None),row(3,a=7),row(4,a=7)),
    "date-gap": (BASE,row(1,a=7),row(3,a=7),row(4,a=7)),
    "no-reference": (BASE,row(1,a=7),replace(row(2,a=7),refs=None)),
    "mixed-replay": (BASE,row(1,a=7),replace(row(2,a=7),peak=(5,9))),
    "reference-conflict": (BASE,row(1,a=7),replace(row(2,a=7),refs=(0,2))),
    "wrong-card": (BASE,row(1,a=7),replace(row(2,a=7),card="fixed-v2")),
    "opposite": (BASE,row(1,a=7),row(2,a=17),row(3,a=17)),
    "no-baseline": (replace(BASE,peak=None),row(1,a=7),row(2,a=7)),
}

EXPECTED = {
    "slow": "baseline ok ok pending review",
    "view": "baseline ok ok",
    "offset-only": "baseline ok ok",
    "assembly": "baseline ok new-segment new-segment",
    "assembly-return": "baseline new-segment new-segment new-segment",
    "jitter": "baseline ok ok",
    "boundary": "baseline ok ok",
    "spike": "baseline pending ok pending",
    "missing": "baseline pending unknown pending review",
    "date-gap": "baseline pending pending review",
    "no-reference": "baseline pending unknown",
    "mixed-replay": "baseline pending inconsistent-replay",
    "reference-conflict": "baseline pending inconsistent-reference",
    "wrong-card": "baseline pending wrong-card",
    "opposite": "baseline pending pending review",
    "no-baseline": "unknown baseline-unavailable baseline-unavailable",
}
WIDTH = 2   # ±1 reference-action amplitude error per dated record
ALLOW = 1   # nominal allowed change, arbitrary synthetic length units


def measure(e):
    if e.card!="fixed-v1":
        return "wrong-card",None,None
    if any(v is None for v in (e.zero,e.peak,e.refs)):
        return "unknown",None,None
    if e.refs[0]!=e.refs[1]:
        return "inconsistent-reference",None,None
    if abs(e.zero[0]-e.zero[1])>1 or abs(e.peak[0]-e.peak[1])>1:
        return "inconsistent-replay",None,None
    # Fractions are unnecessary for the designed even-sum valid records.
    zero=sum(e.zero)/2-e.refs[0]
    amp=(sum(e.peak)-sum(e.zero))/2
    return "measured",zero,amp


def evaluate(rows):
    if any(e.day<0 for e in rows) or any(b.day<=a.day for a,b in zip(rows,rows[1:])):
        raise ValueError("time keys must increase uniquely")
    baseline = prev = None
    segment_changed = False
    for e in rows:
        if e.assembly!="A":
            segment_changed = True
        status,zero,amp=measure(e)
        dz=da=lo=hi=None
        if status=="measured":
            if e.day==0 and e.assembly=="A":
                baseline=(zero,amp)
                status="baseline"
            elif segment_changed:
                status="new-segment"
            elif baseline is None:
                status="baseline-unavailable"
            else:
                dz,da=zero-baseline[0],amp-baseline[1]
                lo,hi=da-WIDTH,da+WIDTH
                if lo>ALLOW or hi < -ALLOW:
                    sign=1 if lo>ALLOW else -1
                    status="review" if prev==(e.day-1,sign) else "pending"
                    prev=(e.day,sign)
                    yield status,zero,amp,dz,da,lo,hi
                    continue
                status="ok"
        prev=None
        yield status,zero,amp,dz,da,lo,hi


def encode(x):
    if x is None:
        return "unknown"
    if isinstance(x,float):
        return f"{x:g}"
    return x


def main():
    arg=ArgumentParser()
    arg.add_argument("--new-dir",type=Path)
    out=arg.parse_args().new_dir
    reports,records=[],[]
    for name,entries in CASES.items():
        result=list(evaluate(entries))
        if [r[0] for r in result]!=EXPECTED[name].split():
            raise RuntimeError((name,result))
        for e,r in zip(entries,result):
            day=date(2035,1,e.day+1).isoformat()
            reports.append((name,day,e.assembly,*map(encode,r)))
            records.append((name,day,e.assembly,e.card,*(
                encode(x) for v in (e.zero,e.peak,e.refs) for x in
                (v if v is not None else (None,None)))))
    try:
        list(evaluate((BASE,row(0))))
    except ValueError:
        pass
    else:
        raise RuntimeError("duplicate date accepted")
    header=("case","date","assembly","state","corrected_rest","amplitude","rest_delta",
            "amplitude_delta","delta_low","delta_high")
    if out is not None:
        out.mkdir()
        for name,h,rows in (
            ("decisions.csv",header,reports),
            ("observations.csv",("case","date","assembly","card","rest1","rest2","peak1","peak2",
                                "reference1","reference2"),records),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*rows])
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*reports])


if __name__=="__main__":
    main()
