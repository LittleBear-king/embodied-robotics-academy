"""Independently enumerated fixed endpoint and observation answers."""
import csv,sys
from collections import Counter
from pathlib import Path

RAW={
 "normal":"1:2:c 2:3:c 3:3:c 4:3:c", "clip-high":"1:3:c 2:5:c 3:5:c 4:5:c",
 "clip-low":"1:-2:c 2:-3:c 3:-4:c 4:-4:c", "edge":"1:4:c 2:5:c 3:5:c 4:5:c",
 "not-reached":"1:3:c 2:4:c 3:3:c 4:4:c", "gap":"1:3:c 2:5:c 4:5:c",
 "echo":"1:3:c 2:5:e 3:5:e 4:5:e", "old":"1:3:c 2:5:o 3:5:o 4:5:o",
 "later":"1:3:c 2:4:c 3:4:c 4:5:c 5:5:c",
 "relapse":"1:5:c 2:5:c 3:4:c 4:4:c", "conflict":"1:4:c 2:4:c 3:5:c 4:5:c 4:4:c",
}
KEY={
 "normal":"3 3 0 no 3 3 0 0 arrived",
 "clip-high":"8 5 -3 yes 3 5 0 -3 arrived",
 "clip-low":"-7 -4 3 yes 4 -4 0 3 arrived",
 "edge":"5 5 0 no 3 5 0 0 arrived",
 "not-reached":"8 5 -3 yes _ 4 -1 -4 not-settled",
 "gap":"8 5 -3 yes _ 5 0 -3 unknown",
 "echo":"8 5 -3 yes _ _ _ _ unknown",
 "old":"8 5 -3 yes _ _ _ _ unknown",
 "later":"8 5 -3 yes _ 5 0 -3 not-settled",
 "relapse":"8 5 -3 yes 2 4 -1 -4 not-settled",
 "conflict":"8 5 -3 yes _ _ _ _ unknown",
}

def require(ok,label):
    if not ok:raise ValueError(label)

def check(d):
    def read(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    labels={"c":"current","e":"echo","o":"old"}
    reference=[(name,t,v,labels[s]) for name,values in RAW.items()
        for t,v,s in (entry.split(":") for entry in values.split())]
    require(Counter(tuple(r[k] for k in ("case","tick","value","source")) for r in read("observations"))
            ==Counter(reference),"observations")
    s=read("summary")
    require(len(s)==11 and {r["case"] for r in s}==set(KEY),"plan identity")
    for r in s:
        require(r["effects"]=="0","action boundary")
        actual=" ".join(r[k] or "_" for k in ("requested","effective","clip_delta","clipped",
            "first_pair_end","tail","effective_error","requested_error","state"))
        require(actual==KEY[r["case"]],"settling evidence")
    return len(reference)

if __name__=="__main__":
    print("Verified 11 BF037 cases and",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic observations.")
