"""Independent hand-written lattice patterns; no generator import."""
import csv,sys
from collections import Counter
from pathlib import Path

P={
 "box": ["......."]*7,
 "coupled":["XX...XX","X.....X",".......",".......",".......","X.....X","XX...XX"],
 "hole":["XX...XX","X.....X","..XXX..","..XXX..","..XXX..","X.....X","XX...XX"],
 "missing":["???????"]*7,
 "old":["???????"]*7,
}
S={".":"feasible","X":"forbidden","?":"unknown"}

def require(ok,label):
    if not ok: raise ValueError(label)

def check(d):
    def rd(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    exp={(mode,str(x),str(y)):k for mode,rows in P.items()
         for y,row in zip(range(3,-4,-1),rows) for x,k in zip(range(-3,4),row)}
    rows=rd("grid")
    require(len(rows)==245 and {(r["mode"],r["x"],r["y"]) for r in rows}==set(exp),"roster")
    forb=set()
    for r in rows:
        key=r["mode"],r["x"],r["y"]
        mode,x,y=key
        require(r["effects"]=="0","action boundary")
        want=S[exp[key]]
        require(r["state"]==want,"grid state")
        why={"box":"box-only","old":"old-version","missing":"missing-coupling"}.get(mode)
        if why is None:
            why="all-paper-gates" if want=="feasible" else (
                  "internal-hole" if mode=="hole" and exp["coupled",x,y]=="." else "shared-budget")
        require(r["reason"]==why,"reason")
        if want=="forbidden": forb.add((*key,why))
    f=rd("forbidden")
    require(len(f)==33 and len(forb)==33 and
            {tuple(r[k] for k in ("mode","x","y","reason")) for r in f}==forb,"forbidden index")
    map_want=[s for mode,rs in P.items() for s in (mode,*(f"{y:+}: {r}" for y,r in zip(range(3,-4,-1),rs)))]
    require((d/"map.txt").read_text().splitlines()==map_want,"text map")
    counts=Counter((r["mode"],r["state"]) for r in rows)
    require([counts["coupled","feasible"],counts["hole","feasible"]]==[37,28],"coverage")
    return len(rows)

if __name__=="__main__":
    print("Verified",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic grid points and 33 forbidden entries.")
