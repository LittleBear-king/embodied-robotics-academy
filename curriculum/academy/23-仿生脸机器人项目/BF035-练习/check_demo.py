"""Independently hand-enumerated measurements, not importing the synthetic generator."""
import csv,sys
from fractions import Fraction as Q
from pathlib import Path

GOALS="-3 -1 0 1 3 5".split()
RULE={
 "shared":("-5 -1 1 3 7 _","-4 -2 -1 0 2 _","PPPPPO"),
 "offset-only":("-7 -3 -1 1 5 9","-3 -1 0 1 3 _","PPPPPO"),
 "slope-only":("-2 0 1 2 4 6","-4 -2 -1 0 2 _","PPPPPO"),
 "separate":("-3 -1 0 1 3 5","-3 -1 0 1 3 _","PPPPPO"),
 "missing-side":("-3 -1 0 1 3 5","_ _ _ _ _ _","MMMMMO"),
 "wrong-version":("_ _ _ _ _ _","_ _ _ _ _ _","VVVVVV"),
}
NAMES=dict(P="paired",O="outside-toy-range",M="missing-side",V="wrong-version")

def require(ok,label):
    if not ok:
        raise ValueError(label)

def check(d):
    def read(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    require([tuple(r[k] for k in ("side","input","response")) for r in read("anchors")] ==
            [("L","-1","-1"),("L","1","3"),("R","-1","-2"),("R","1","0")],"anchors")
    truth={}
    for k,(left,right,state) in RULE.items():
        for q,l,r,t in zip(GOALS,left.split(),right.split(),state):
            dif=(str(Q(l)-Q(r)),str((Q(l)+Q(r))/2-Q(q))) if t=="P" else ("","")
            truth[k,q]=("" if l=="_" else l,"" if r=="_" else r,*dif,NAMES[t])
    rows=read("pairs")
    require(len(rows)==36 and {(r["policy"],r["target"]) for r in rows}==set(truth),"roster")
    for r in rows:
        require(r["effects"]=="0","action boundary")
        require(tuple(r[k] for k in ("left","right","symmetry","common_error","state"))==
                truth[r["policy"],r["target"]],"pair evidence")
    return len(rows)

if __name__=="__main__":
    print("Verified four fictional anchors and",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),"pairs.")
