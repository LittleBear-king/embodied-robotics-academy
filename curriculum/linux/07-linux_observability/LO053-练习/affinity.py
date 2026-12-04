"""Fictional affinity and service interval audit. No live placement."""
import argparse
import json
from collections import Counter
from itertools import product

# Duration, role, requested set, abstract allocation envelope, online set,
# confirmed busy peers, confirmed placement only while running.
ROWS = (
    (2, "ready", "AB", "A", "ABC", "A", None),
    (2, "running", "AB", "A", "ABC", None, "A"),
    (2, "blocked", "AB", "AB", "ABC", None, None),
    (1, "ready", "ABC", "BC", "AB", "B", None),
    (1, "ready", "ABC", "BC", "ABC", "B", None),
    (1, "running", "ABC", "BC", "ABC", None, "C"),
    (1, "unknown", "ABC", None, "ABC", None, None),
)


def eligible(request, envelope, online):
    if any(x is None for x in (request,envelope,online)):
        return None
    if any(any(c not in "ABC" for c in x) for x in (request,envelope,online)):
        raise ValueError("unknown synthetic label")
    return "".join(sorted(set(request) & set(envelope) & set(online)))


def classify(row):
    width,state,p,g,o,busy,placed = row
    if width <= 0 or state not in {"ready","running","blocked","unknown"}:
        raise ValueError("invalid interval")
    e = eligible(p,g,o)
    if state == "unknown":
        return e,"state-unknown"
    if state == "blocked":
        return e,"blocked"
    if state == "running":
        if e is None or placed is None:
            return e,"placement-unverified"
        return e, "running" if placed in tuple(e) else "placement-conflict"
    if e is None:
        return e,"mask-unverified"
    if not e:
        return e,"empty-candidate"
    if busy is None:
        return e,"occupancy-unverified"
    return e,"ready-busy" if set(e) <= set(busy) else "ready-idle-witness"


def report():
    rows = [classify(row) for row in ROWS]
    if rows != [("A","ready-busy"),("A","running"),("AB","blocked"),
                ("B","ready-busy"),("BC","ready-idle-witness"),("BC","running"),
                (None,"state-unknown")]:
        raise SystemExit("golden cells")
    totals = Counter()
    for row, (_, tag) in zip(ROWS, rows):
        totals[tag] += row[0]
    if totals != {"ready-busy":3,"running":3,"blocked":2,"ready-idle-witness":1,
                  "state-unknown":1}:
        raise SystemExit("wrong duration")
    negatives = (
        ((1,"ready","A","B","ABC","",None), ("","empty-candidate")),
        ((1,"ready","A",None,"ABC","",None), (None,"mask-unverified")),
        ((1,"running","A","A","ABC",None,"B"), ("A","placement-conflict")),
        ((1,"ready","A","A","ABC",None,None), ("A","occupancy-unverified")),
    )
    for scenario, answer in negatives:
        if classify(scenario) != answer:
            raise SystemExit("negative")
    subsets = ["".join(c for c,b in zip("ABC",f"{n:03b}") if b=="1") for n in range(8)]
    grid=0
    for p,g,o in product(subsets,repeat=3):
        votes=Counter(p+g+o)
        if eligible(p,g,o) != "".join(k for k in "ABC" if votes[k]==3):
            raise SystemExit("intersection oracle")
        grid+=1
    if grid != 512:
        raise SystemExit("grid size")
    return {"rows":rows,"totals":dict(totals),"window":sum(row[0] for row in ROWS),
            "grid":grid,"negative_cases":len(negatives)}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
