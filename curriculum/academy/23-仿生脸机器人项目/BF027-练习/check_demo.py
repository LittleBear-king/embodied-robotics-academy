"""Independent fixed card oracle and endpoint sanity checks."""
import csv
import sys
from pathlib import Path

EXPECT={
 "frame-sparse": ("frame","4:6","0:1","1:2","0:1","release-paper-lower","containment+independent-stop"),
 "frame-contained": ("frame","4:6","0:1","1:2","0:1","release-paper-lower",""),
 "neck-contained": ("neck","1:2","0:1","1:2","8:9","hold-paper-lower",""),
 "neck-missing-load": ("neck","1:2","0:1","1:2","","unknown","profiles"),
 "skin-conflict": ("skin","7:9","0:1","1:2","5:6","tradeoff",""),
 "skin-old-witness": ("skin","7:9","0:1","1:2","5:6","unknown","applicability"),
 "skin-overlap": ("skin","2:5","1:3","3:6","1:3","overlap-not-ordered",""),
 "tie": ("frame","2:3","1:2","2:3","1:2","same-bounds",""),
 "skin-needs-independent-stop": ("skin","7:9","0:1","1:2","5:6","tradeoff","independent-stop"),
 "neck-needs-observer": ("neck","1:2","0:1","1:2","8:9","hold-paper-lower","independent-observation"),
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def check(path):
    with (path/"cards.csv").open(newline="") as f:
        rows=list(csv.DictReader(f))
    require(len(rows)==10 and {r["card"] for r in rows}==set(EXPECT),"roster")
    for r in rows:
        require(r["effects"]=="0","action boundary")
        want=EXPECT[r["card"]]
        require(tuple(r[k] for k in ("object","hold-local","hold-displacement","release-local","release-displacement"))==want[:5],"profiles")
        require(r["comparison"]==want[5],"comparison")
        require(r["missing"]==want[6] and r["paper_status"]==("blocked-review" if want[6] else "review-only"),"review gate")
        bits=tuple("0" if name in want[6].split("+") else "1" for name in
                   ("applicability","containment","independent-stop","independent-observation"))
        require(tuple(r[k] for k in ("current","contained","independent_stop","independent_observation"))==bits,"witness flags")
    return len(rows)

if __name__=="__main__":
    print("Verified BF027",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),"fictional cards; zero effects.")
