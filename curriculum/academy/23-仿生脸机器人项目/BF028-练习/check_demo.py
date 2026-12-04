"""Separately enumerated synthetic expected vectors, no generator imports."""
import csv
import sys
from fractions import Fraction as Q
from pathlib import Path

BASE = {
 "aligned": ([0,0,6,6,0,0,0,0,0,0,0,0],[24,24,18,18,24,24,24,24,24,24,24,24],[24,24,12,12,24,24,24,24,24,24,24,24]),
 "staggered": ([0,0,2,2,0,2,2,0,2,2,0,0],[24,24,22,22,24,22,22,24,22,22,24,24],[24,24,20,20,24,20,20,24,20,20,24,24])
}
DERIVED={
 "aligned": {"local-point-3":([24,12,24,24],12),"local-point-3-shift":([24,24,24,24],24),
             "local-mean-3":([20,20,24,24],20)},
 "staggered":{"local-point-3":([24,20,20,20],20),"local-point-3-shift":([24,24,24,24],24),
              "local-mean-3":([Q(68,3),Q(64,3),Q(64,3),Q(68,3)],Q(64,3))},
}

def require(ok, label):
    if not ok:
        raise ValueError(label)

def check(d):
    def rd(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    tr=rd("trace")
    require(len(tr)==24,"trace length")
    for who,(i,s,l) in BASE.items():
        rows=[r for r in tr if r["scenario"]==who]
        require([tuple(map(int,(r["tick"],r["current_marks"],r["source_marks"],r["local_marks"]))) for r in rows]
                == list(zip(range(12),i,s,l)),"trace anchor")
        require(sum(int(r["current_marks"]) for r in rows)==12,"same current integral")
    v=rd("views")
    require(len(v)==14,"view length")
    for who,(_,s,l) in BASE.items():
        wanted=dict(DERIVED[who], **{"source-fast":(s,min(s)),"local-fast":(l,min(l)),
                                    "local-gap":([],None),"local-no-basis":(l,min(l))})
        rows=[r for r in v if r["scenario"]==who]
        require(len(rows)==7 and {r["view"] for r in rows}==set(wanted),"view identities")
        for r in rows:
            name=r["view"]
            seq,low=wanted[name]
            require(r["values"]==";".join(map(str,seq)),"view vector")
            req={"source-fast":"full-toy-source","local-fast":"full-toy-local",
                 "local-gap":"missing-window","local-no-basis":"missing-baseline"}.get(name,"observed-only")
            require(r["scope"]==req,"scope")
            trio=("","","") if low is None else (str(low), "" if name=="local-no-basis" else str(24-low), str(low-16))
            require(tuple(r[k] for k in ("min_seen","drop_seen","margin_seen"))==trio,"view metrics")

if __name__=="__main__":
    check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo"))
    print("Verified 24 synthetic cells, 14 views and exact fractions.")
