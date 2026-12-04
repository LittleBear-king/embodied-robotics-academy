"""Independent fixed-table oracle, no model import."""
import csv, sys
from collections import Counter
from pathlib import Path

LEFT="left-corner axis-L face-paper ink-7 1 draft-2"
RIGHT="right-corner axis-R face-paper ink-8 -1 draft-2"
NECK="neck-bend axis-N neck-paper ink-7 1 draft-2"
BASE=[LEFT,RIGHT,NECK]
KEY={
 "base":("accepted",BASE), "order":("accepted",BASE),
 "same-name":("name-collision",[LEFT,RIGHT.replace("right-corner","left-corner"),NECK]),
 "duplicate-endpoint":("endpoint-collision",[LEFT,RIGHT.replace("ink-8","ink-7"),NECK]),
 "missing-sign":("direction",[LEFT,RIGHT.replace(" -1 "," _ "),NECK]),
 "zero-sign":("direction",[LEFT,RIGHT.replace(" -1 "," 0 "),NECK]),
 "axis-mismatch":("axis-identity",[LEFT.replace("axis-L","axis-N"),RIGHT,NECK]),
 "stale-revision":("revision",[LEFT,RIGHT,NECK.replace("draft-2","draft-1")]),
 "missing-row":("name-roster",[LEFT,NECK]),
 "exact-duplicate":("name-collision",[*BASE,NECK]),
 "unknown-name":("name-roster",[LEFT,RIGHT.replace("right-corner","near-corner"),NECK]),
 "bad-domain":("domain",[LEFT,RIGHT,NECK.replace("neck-paper","other-paper")]),
 "swapped-domain":("domain-identity",[LEFT,RIGHT,NECK.replace("neck-paper ink-7","face-paper ink-9")]),
}
IN_ORDER="left-corner:axis-L:face-paper:ink-7:1;neck-bend:axis-N:neck-paper:ink-7:1;right-corner:axis-R:face-paper:ink-8:-1"

def require(ok,label):
    if not ok:
        raise ValueError(label)

def check(d):
    def read(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    rows=read("source")
    obs=Counter((r["case"]," ".join(r[k] or "_" for k in ("name","axis","domain","endpoint","sign","revision"))) for r in rows)
    require(obs==Counter((case,row) for case,(_,lst) in KEY.items() for row in lst),"source witness")
    results=read("result")
    require(len(results)==13 and {r["case"] for r in results}==set(KEY),"case roster")
    for r in results:
        require(r["effects"]=="0","action boundary")
        gate=KEY[r["case"]][0]
        require(r["gate"]==gate,"gate")
        want=("3",IN_ORDER) if gate=="accepted" else ("0","")
        require((r["adopted"],r["paper_map"])==want,"atomic mapping")
    return len(rows)

if __name__=="__main__":
    print("Verified 13 BF033 cases with",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "paper rows; no actions.")
