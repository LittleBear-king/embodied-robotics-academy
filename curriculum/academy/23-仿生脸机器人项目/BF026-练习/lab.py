"""Paper-only authority transfer, no application, transport, or motion endpoints."""
import argparse
import csv
from itertools import permutations
from pathlib import Path

ORDER = ("editor", "preview", "player")

def run(arrivals, pattern):
    owner, token, pending = None, 0, None
    rows = []

    def apply(verb, actor, witness=0, to=None):
        nonlocal owner, token, pending
        if verb == "acquire":
            result = "busy" if owner else "granted"
            if owner is None:
                owner, token = actor, token+1
        elif verb == "accept":
            if pending is None:
                result = "no-offer"
            elif actor != pending:
                result = "wrong-recipient"
            elif witness != token:
                result = "stale-token"
            else:
                owner, token, pending = actor, token+1, None
                result = "committed"
        elif actor != owner:
            result = "not-owner"
        elif witness != token:
            result = "stale-token"
        elif verb == "offer":
            if pending is not None or to not in ORDER or to == owner:
                result = "invalid-offer"
            else:
                pending, result = to, "offered"
        elif verb == "cancel":
            pending, result = None, "cancelled"
        elif verb == "target":
            result = "paper-accept"
        else:
            raise ValueError("verb")
        rows.append((len(rows),verb,actor,result,owner,token,pending or "",0))

    for actor in sorted(arrivals,key=ORDER.index):
        apply("acquire",actor)
    apply("target","editor",1)
    if pattern == "wrong-offer":
        apply("offer","preview",1,"player")
        apply("accept","player",1)
    else:
        apply("offer","editor",1,"player")
        apply("target","player",1)
        apply("target","editor",1)
        apply("accept","preview",1)
        if pattern == "cancel":
            apply("cancel","editor",1)
            apply("accept","player",1)
        else:
            apply("accept","player",1)
            apply("target","editor",1)
            apply("target","player",1)
            apply("target","player",2)
            apply("accept","player",1)
    return rows


def export(path):
    path.mkdir(exist_ok=False)
    with (path/"ledger.csv").open("x",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("scenario","arrival","step","verb","actor","result","owner","token","pending","effects"))
        for p in permutations(ORDER):
            for mode in ("transfer","cancel","wrong-offer"):
                w.writerows((mode,":".join(p),*row) for row in run(p,mode))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir:
        export(a.new_dir)
    print("BF026: 18 deterministic synthetic replays; no action endpoints.")
