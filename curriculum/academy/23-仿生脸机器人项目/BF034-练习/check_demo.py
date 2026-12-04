"""Independently written card oracle with a finite membership cross-check."""
import csv,sys
from pathlib import Path

CARDS={
 "offset": ("current","-8 9 -4 7 -6 5","closed -4 5 skin controller -4;-2;0;2;4"),
 "touch": ("current","-3 2 2 4 0 3","closed 2 2 skin structure 2"),
 "empty": ("current","-3 0 1 4 0 3","empty 1 0 skin structure _"),
 "unknown": ("current","-8 9 _ _ -6 5","unknown _ _ _ _ _"),
 "stale": ("old-skin","-8 9 -4 7 -6 5","unqualified _ _ _ _ _"),
 "wrong-axis": ("other-axis","-8 9 -4 7 -6 5","unqualified _ _ _ _ _"),
 "bad-bound": ("current","-8 9 7 -4 -6 5","invalid-bound _ _ _ _ _"),
 "tie": ("current","-4 5 -4 7 -6 5","closed -4 5 structure+skin structure+controller -4;-2;0;2;4"),
 "negative-only": ("current","-9 -2 -8 -1 -6 3","closed -6 -2 controller structure -6;-4;-2"),
 "lattice-empty": ("current","1 1 1 4 0 5","no-grid 1 1 structure+skin structure _"),
 "zero-only": ("current","-1 0 0 1 0 4","closed 0 0 skin+controller structure 0"),
}
KINDS=("structure","skin","controller")

def require(ok,label):
    if not ok:
        raise ValueError(label)

def check(d):
    def rd(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    raw=rd("bounds")
    require(len(raw)==33 and {(r["case"],r["source"]) for r in raw}
            == {(case,kind) for case in CARDS for kind in KINDS},"source roster")
    rr={(r["case"],r["source"]):r for r in raw}
    out=rd("intersection")
    require(len(out)==11 and {r["case"] for r in out}==set(CARDS),"case roster")
    for row in out:
        require(row["effects"]=="0","action boundary")
        name=row["case"]
        scope,raw_values,want=CARDS[name]
        selected=[rr[name,k] for k in KINDS]
        require(all(r["scope"]==scope for r in selected),"scope")
        nums=[r[k] or "_" for r in selected for k in ("low","high")]
        require(" ".join(nums)==raw_values,"raw limits")
        result=" ".join(row[k] or "_" for k in ("state","low","high","low_sources","high_sources","grid"))
        require(result==want,"intersection")
        if scope=="current" and "_" not in nums:
            x=list(map(int,nums))
            if all(x[i]<=x[i+1] for i in (0,2,4)):
                grid=";".join(str(z) for z in range(-20,21,2)
                             if all(x[i]<=z<=x[i+1] for i in (0,2,4)))
                require(grid==row["grid"],"independent occupancy")
    return len(raw)

if __name__=="__main__":
    print("Verified 11 BF034 cards,",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic bound witnesses.")
