"""Paper-only name ledger; endpoint strings are invented, not interfaces."""
import argparse
import csv
from dataclasses import dataclass, replace
from pathlib import Path

ABI = {"left-corner": "axis-L", "right-corner":"axis-R", "neck-bend":"axis-N"}

@dataclass(frozen=True)
class Row:
    name: str
    axis: str
    domain: str
    endpoint: str
    sign: int | None
    revision: str

L=Row("left-corner","axis-L","face-paper","ink-7",1,"draft-2")
R=Row("right-corner","axis-R","face-paper","ink-8",-1,"draft-2")
N=Row("neck-bend","axis-N","neck-paper","ink-7",1,"draft-2")
CASES={
 "base":(L,R,N), "order":(N,R,L),
 "same-name":(L,replace(R,name=L.name),N),
 "duplicate-endpoint":(L,replace(R,endpoint=L.endpoint),N),
 "missing-sign":(L,replace(R,sign=None),N),
 "zero-sign":(L,replace(R,sign=0),N),
 "axis-mismatch":(replace(L,axis=N.axis),R,N),
 "stale-revision":(L,R,replace(N,revision="draft-1")),
 "missing-row":(L,N),
 "exact-duplicate":(L,R,N,N),
 "unknown-name":(L,replace(R,name="near-corner"),N),
 "bad-domain":(L,R,replace(N,domain="other-paper")),
 "swapped-domain":(L,R,replace(N,domain="face-paper",endpoint="ink-9")),
}

def compile_rows(rows):
    if any(r.revision!="draft-2" for r in rows):
        return "revision",{}
    if len({r.name for r in rows})!=len(rows):
        return "name-collision",{}
    if set(ABI)!={r.name for r in rows}:
        return "name-roster",{}
    if any(ABI[r.name]!=r.axis for r in rows):
        return "axis-identity",{}
    if any(r.domain not in ("face-paper","neck-paper") for r in rows):
        return "domain",{}
    if any(r.domain != ("neck-paper" if r.axis == "axis-N" else "face-paper") for r in rows):
        return "domain-identity",{}
    if len({(r.domain,r.endpoint) for r in rows})!=len(rows):
        return "endpoint-collision",{}
    if any(type(r.sign) is not int or r.sign not in (-1,1) for r in rows):
        return "direction",{}
    return "accepted",{r.name:r for r in rows}

def compile_all():
    for case, rows in CASES.items():
        status, table = compile_rows(rows)
        mappings = ";".join(":".join((name,r.axis,r.domain,r.endpoint,str(r.sign)))
                            for name,r in sorted(table.items()))
        yield (case,status,len(table),mappings,0)

def export(d):
    d.mkdir(exist_ok=False)
    for name,h,r in (
        ("source",("case","name","axis","domain","endpoint","sign","revision"),
         ((case,x.name,x.axis,x.domain,x.endpoint,x.sign,x.revision) for case, rows in CASES.items() for x in rows)),
        ("result",("case","gate","adopted","paper_map","effects"),compile_all()),
    ):
        with (d/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n"); w.writerow(h); w.writerows(r)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir:
        export(a.new_dir)
    print("BF033: thirteen synthetic naming tables; no hardware or output endpoints.")
