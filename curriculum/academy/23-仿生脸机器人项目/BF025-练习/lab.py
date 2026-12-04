"""Synthetic startup evidence assessment. There is no read/write I/O or actuator endpoint."""
import argparse
import csv
from dataclasses import dataclass, replace
from pathlib import Path

CHECKS = (3,5,7,9)
MAX_AGE = 3
ROSTER = ("chalk-neck", "chalk-face")


@dataclass(frozen=True)
class Claim:
    axis: str
    epoch: int
    seq: int
    sample: int
    visible: int
    role: str
    mapping: str
    position: int


a = Claim(ROSTER[0], 2, 1, 2, 3, "observation", "fixture-v1", 1)
b = replace(a, axis=ROSTER[1], position=0)
later = (replace(a,seq=2,sample=6,visible=7), replace(b,seq=2,sample=6,visible=7))
SCENES = {
    "normal": (a,b,*later),
    "silent": (),
    "after-timeout": tuple(replace(c,sample=8,visible=9) for c in later),
    "partial": (a,*later[:1]),
    "echo": (a,replace(b,role="echo")),
    "old": (a,replace(b,epoch=1)),
    "wrong-mapping": (a,replace(b,mapping="obsolete")),
    "duplicate": (a,b,b),
    "conflict": (a,b,replace(b,visible=5,position=1)),
    "future-dated": (a,replace(b,sample=4)),
    "reordered": (*later,a,b,replace(b,seq=0,visible=7)),
    "late-old": (a,b,replace(b,seq=2,epoch=1,sample=6,visible=7)),
    "out-of-band": (a,replace(b,position=4)),
    "update-old": (a,b,replace(b,seq=2,sample=1,visible=7)),
}


def classify_axis(axis, now, claims):
    same = [c for c in claims if c.axis == axis and c.epoch == 2 and c.visible <= now
            and c.role == "observation" and c.mapping == "fixture-v1" and 0 <= c.sample <= c.visible]
    if not same:
        return "missing"
    selected = [c for c in same if c.seq == max(x.seq for x in same)]
    payloads = {(c.sample,c.position) for c in selected}
    if len(payloads) != 1:
        return "conflict"
    sample, pos = next(iter(payloads))
    if any(c.seq < selected[0].seq and c.sample > sample for c in same):
        return "regressed"
    if not -2 <= pos <= 2:
        return "outside"
    return "fresh" if now - sample <= MAX_AGE else "stale"


def replay(claims):
    exhausted = False
    for now in CHECKS:
        states = tuple(classify_axis(axis,now,claims) for axis in ROSTER)
        if exhausted:
            status = "timeout-latched"
        elif states == ("fresh","fresh"):
            status = "evidence-ready"
        elif now >= 7:
            exhausted = True
            status = "timeout-latched"
        else:
            status = "read-only-wait"
        yield now,*states,status,0


def export(path):
    path.mkdir(exist_ok=False)
    for name,header,rows in (
        ("claims.csv",("case","axis","epoch","sequence","sample","visible","role","mapping","position"),
         ((case,c.axis,c.epoch,c.seq,c.sample,c.visible,c.role,c.mapping,c.position)
          for case, seq in SCENES.items() for c in seq)),
        ("status.csv",("case","tick","neck","face","state","emitted_actions"),
         ((case,*row) for case,seq in SCENES.items() for row in replay(seq))),
    ):
        with (path/name).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow(header)
            w.writerows(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    args=p.parse_args()
    if args.new_dir:
        export(args.new_dir)
    print("BF025: 14 synthetic scenarios, 56 verdicts; zero action endpoints.")
