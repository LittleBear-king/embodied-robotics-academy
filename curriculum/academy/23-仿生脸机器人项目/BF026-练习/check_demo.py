"""Independently enumerated expectations; does not import the replay generator."""
import csv
import sys
from collections import defaultdict
from itertools import permutations, product
from pathlib import Path

prefix=("acquire editor granted editor 1 -", "acquire preview busy editor 1 -",
        "acquire player busy editor 1 -", "target editor paper-accept editor 1 -")
offer=("offer editor offered editor 1 player","target player not-owner editor 1 player",
       "target editor paper-accept editor 1 player","accept preview wrong-recipient editor 1 player")
SPEC={
    "wrong-offer":prefix+("offer preview not-owner editor 1 -","accept player no-offer editor 1 -"),
    "cancel":prefix+offer+("cancel editor cancelled editor 1 -","accept player no-offer editor 1 -"),
    "transfer":prefix+offer+("accept player committed player 2 -","target editor not-owner player 2 -",
                             "target player stale-token player 2 -","target player paper-accept player 2 -",
                             "accept player no-offer player 2 -"),
}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def check(path):
    observed=defaultdict(list)
    with (path/"ledger.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            require(r["effects"]=="0","action boundary")
            key=r["scenario"],r["arrival"]
            observed[key].append((r["step"]," ".join((r["verb"],r["actor"],r["result"],
                                  r["owner"],r["token"],r["pending"] or "-"))))
    planned=set(product(SPEC, (":".join(p) for p in permutations(("editor","preview","player")))))
    require(set(observed)==planned,"roster")
    for (name,_arrivals),rows in observed.items():
        require(rows == [(str(i),r) for i,r in enumerate(SPEC[name])],"authority trace")
    return sum(map(len,observed.values()))

if __name__=="__main__":
    print("Verified 18 cases and",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "symbolic events; no effects.")
