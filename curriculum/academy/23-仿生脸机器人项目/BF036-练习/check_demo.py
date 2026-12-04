"""Independent exact fixtures; does not import the generator."""
import csv,sys
from fractions import Fraction as Q
from pathlib import Path

EXPECTED={
 "coupled":("3;0 2;1;1;2 3 3 2;-1 0;0 paper-only", "2;-6 6;-4 3;-7 5;-3 4;-5"),
 "diagonal":("2;1 2;0;0;1 2 2 1;1 0;0 paper-only", "2;-5 6;-5 4;-6 4;-4 4;-5"),
 "near-parallel":("1;0 10;10;10;11 10 441/10 _ _ condition-blocked","-6;-15 14;5 -6;-16 14;6 4;-5"),
 "singular":("1;0 1;2;2;4 0 _ _ _ singular","3;-7 5;-3 2;-9 6;-1 4;-5"),
 "missing":("3;0 _ _ _ _ _ missing-evidence","2;-6 6;-4 _;_ _;_ 4;-5"),
 "old-reference":("3;0 _ _ _ _ _ unqualified","2;-6 6;-4 3;-7 5;-3 4;-5"),
 "outside":("9;0 2;1;1;2 3 3 6;-3 _ outside-local-model","2;-6 6;-4 3;-7 5;-3 4;-5"),
 "interaction":("3;0 2;1;1;2 3 3 2;-1 -2;0 failed-holdout","2;-6 6;-4 3;-7 5;-3 4;-5"),
 "condition-edge":("0;1 8;0;0;1 8 8 0;1 0;0 paper-only","-4;-5 12;-5 4;-6 4;-4 4;-5"),
}

def require(ok,label):
    if not ok:
        raise ValueError(label)

def check(d):
    def read(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    raw=read("anchors")
    seen=read("verdicts")
    require(len(raw)==45 and {(x["case"],x["u"],x["v"]) for x in raw}==
            {(c,u,v) for c in EXPECTED for u,v in (("-1","0"),("1","0"),("0","-1"),("0","1"),("0","0"))},"anchor roster")
    require(len(seen)==9 and {x["case"] for x in seen}==set(EXPECTED),"verdict roster")
    for x in seen:
        case=x["case"]
        require(x["effects"]=="0","action boundary")
        a,b=EXPECTED[case]
        require(" ".join(x[k] or "_" for k in ("target_delta","matrix","det","condition_inf","paper_solution","holdout_residual","state"))==a,"verdict")
        rr={(r["u"],r["v"]):r for r in raw if r["case"]==case}
        reordered=[rr[k] for k in (("-1","0"),("1","0"),("0","-1"),("0","1"),("0","0"))]
        require(" ".join(";".join(row[k] or "_" for k in ("observed_x","observed_y"))
                         for row in reordered)==b,"observation witness")
        require(all(r["scope"]=={"missing":"missing-second","old-reference":"old"}.get(case,"current")
                    for r in rr.values()),"scope")
        if x["paper_solution"]:
            u,v=map(Q,x["paper_solution"].split(";"))
            m,n,o,p=map(Q,x["matrix"].split(";"))
            require((m*u+n*v,o*u+p*v)==tuple(map(Q,x["target_delta"].split(";"))),"independent substitution")
    return len(raw)

if __name__=="__main__":
    print("Verified nine BF036 cards and",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic observation slots.")
