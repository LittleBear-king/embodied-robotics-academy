"""Independent fixed vectors and result ledger; no model import."""
import csv
import sys
from pathlib import Path

EXPECTED = {
 "normal":("10 90 28 30 32 agreed","positive 1 -2 2 0"),
 "mirrored":("90 10 72 70 68 agreed","positive -1 -2 2 0"),
 "reverse-mount":("10 90 32 30 28 agreed","negative 1 2 -2 0"),
 "reverse-mirror":("90 10 68 70 72 agreed","negative -1 2 -2 0"),
 "no-reference":("_ _ 72 70 68 missing","unqualified-reference _ _ _ 0"),
 "wrong-reference":("90 10 72 70 68 mismatch","unqualified-reference _ _ _ 0"),
 "occluded":("10 90 _ 30 32 agreed","missing-observation 1 _ _ 0"),
 "no-center":("10 90 28 _ 32 agreed","missing-observation 1 _ _ 0"),
 "deadband":("10 90 30 30 31 agreed","unresolved-zero 1 0 1 0"),
 "same-side":("10 90 31 30 32 agreed","same-side 1 1 2 0"),
 "edge":("10 90 29 30 31 agreed","positive 1 -1 1 0"),
 "degenerate":("50 50 28 30 32 agreed","degenerate-reference _ _ _ 0"),
}

def require(ok,label):
    if not ok:
        raise ValueError(label)

def check(out):
    def read(name,keys):
        with (out/(name+".csv")).open(newline="") as f:
            rows=list(csv.DictReader(f))
        require(len(rows)==12 and {r["case"] for r in rows}==set(EXPECTED),"roster")
        return {r["case"]:" ".join(r[k] or "_" for k in keys) for r in rows}
    x=read("markers",("left","right","negative","zero","positive","scope"))
    y=read("signs",("status","view_sign","negative_delta","positive_delta","effects"))
    require(all(yy.split()[-1]=="0" for yy in y.values()),"action boundary")
    require(x=={k:v[0] for k,v in EXPECTED.items()},"marker geometry")
    require(y=={k:v[1] for k,v in EXPECTED.items()},"motion direction")
    return len(x)

if __name__=="__main__":
    print("Independently verified",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic cases.")
