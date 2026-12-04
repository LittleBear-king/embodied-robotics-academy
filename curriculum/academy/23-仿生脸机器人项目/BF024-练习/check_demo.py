"""Independent witness/identity checks from exported rows, not the generator."""
import csv
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

DOMS = ("CAN-neck","serial-face")
RULE = dict(done="done",down="link-down",ack="unverified",
            old="unverified",late="unverified",foreign="unverified")


def require(cond, why):
    if not cond:
        raise ValueError(why)


def validate(path):
    def rows(name):
        with (path/name).open(newline="") as f:
            return list(csv.DictReader(f))
    report=rows("status.csv")
    pairs={m+"__"+n:(m,n) for m,n in product(RULE,repeat=2)}
    require(len(report)==36 and {r["case"] for r in report}==set(pairs),"case roster")
    bucket=defaultdict(list)
    for r in rows("events.csv"):
        require(r["case"] in pairs and r["domain"] in DOMS,"event scope")
        require((r["run"],r["request"])==("paper-1","q"),"event identity")
        bucket[r["case"],r["domain"]].append((r["kind"], r["epoch"], r["tick"],r["source"]))
    tally=Counter()
    for r in report:
        expected=[]
        for d,mode in zip(DOMS,pairs[r["case"]]):
            other=next(x for x in DOMS if x!=d)
            witness=("done","2","9",d+"/observer")
            known={"done":[witness],"ack":[],"down":[witness,("down","2","6",d+"/health")],
                   "old":[("done","1","9",d+"/observer")],"late":[("done","2","10",d+"/observer")],
                   "foreign":[("done","2","9",other+"/observer")]}[mode]
            known.append(("ack","2","3",d+"/receipt"))
            require(Counter(bucket[r["case"],d])==Counter(known),"witness ledger")
            expected.append(RULE[mode])
        require([r["neck"],r["face"]]==expected,"domain isolation")
        pair=pairs[r["case"]]
        want="done" if pair==("done","done") else ("incomplete" if "down" in pair else "unverified")
        require(r["both"]==want,"both-domain claim")
        tally[want]+=1
    require(dict(tally)=={"done":1,"incomplete":11,"unverified":24},"tally")
    return sum(map(len,bucket.values()))


if __name__=="__main__":
    print("Verified BF024: 36 cases,", validate(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic events.")
