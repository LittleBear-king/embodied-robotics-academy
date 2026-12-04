"""Fixed symbolic events only. No device, frames, or control action."""
import argparse
import csv
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path

DOMAINS = ("CAN-neck", "serial-face")
DEADLINE = 9


@dataclass(frozen=True)
class Event:
    domain: str
    run: str
    request: str
    epoch: int
    at: int
    kind: str
    source: str


def fixture(dom, mode):
    witness = Event(dom, "paper-1", "q", 2, 9, "done", dom + "/observer")
    ack = replace(witness, at=3, kind="ack", source=dom + "/receipt")
    down = replace(witness, at=6, kind="down", source=dom + "/health")
    return {
        "done": [ack, witness],
        "ack": [ack],
        "down": [ack, down, witness],
        "old": [ack, replace(witness, epoch=1)],
        "late": [ack, replace(witness, at=10)],
        "foreign": [ack, replace(witness, source=DOMAINS[dom == DOMAINS[0]] + "/observer")],
    }[mode]


def judge(events, domain):
    applicable = [(e.kind, e.at) for e in events
                  if e.domain == domain and (e.run, e.request, e.epoch) == ("paper-1", "q", 2)
                  and 0 <= e.at <= DEADLINE
                  and e.source == domain + "/" + {"done":"observer", "down":"health", "ack":"receipt"}[e.kind]]
    if any(k == "down" for k,t in applicable):
        return "link-down"
    if any(k == "done" for k,t in applicable):
        return "done"
    return "unverified"


def join(states):
    if all(x == "done" for x in states):
        return "done"
    return "incomplete" if "link-down" in states else "unverified"


def case_rows():
    modes = ("done", "ack", "down", "old", "late", "foreign")
    ledger, summary = [], []
    for m,n in product(modes, repeat=2):
        case = m + "__" + n
        events = fixture(DOMAINS[0],m) + fixture(DOMAINS[1],n)
        ledger.extend((case,e.domain,e.run,e.request,e.epoch,e.at,e.kind,e.source) for e in events)
        states = tuple(judge(events,d) for d in DOMAINS)
        summary.append((case,*states,join(states)))
    return ledger,summary


def export(path):
    path.mkdir(exist_ok=False)
    ledger, summary = case_rows()
    for name,h,r in (
        ("events.csv",("case","domain","run","request","epoch","tick","kind","source"),ledger),
        ("status.csv",("case","neck","face","both"),summary),
    ):
        with (path/name).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow(h)
            w.writerows(r)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir:
        export(a.new_dir)
    print("BF024: 36 synthetic paired cases; no hardware or real frames.")
