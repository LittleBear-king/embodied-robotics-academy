import json
import sys
from fractions import Fraction as Q
from pathlib import Path

def require(ok, why):
    if not ok:
        raise SystemExit(why)

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: check_demo.py REPORT")
    doc = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    require(set(doc) == {"version", "rows", "anchors", "counts"}, "root fields")
    require(doc["version"] == "Z086.paper.1", "version")
    require(len(doc["rows"]) == 600, "row count")
    require(doc["counts"] == dict(not_fresh=400, wrong_era=100, bad_span=50,
                                   bad_check=20,out_of_range=12,recover=18), "hand counts")
    require(doc["anchors"] == dict(three_pair=["3","11/4"], zero_span="bad_span",
                                   one_reference=["3","13/4"], interval=["17/6","19/6"]), "hand anchors")
    n = zeros = 0
    rowkeys = {"era","x","delta","flag","same","flip","raw","low","high",
               "mid","status","estimate"}
    for era, l, h in (("base", Q(0), Q(4)), ("offset", Q(1,2), Q(7,2))):
        for x in [-1,0,2,4,5]:
            # Convex affine coordinates inside cover; outside are algebraic only.
            latent = ((4-x)*l+x*h)/4
            for d in map(Q, ["-1/4","-1/8","0","1/8","1/4"]):
                for flag in ("fresh","missing","stale"):
                    for same in (False,True):
                        for flip in (False,True):
                            row = doc["rows"][n]
                            lo,hi = (h,l) if flip else (l,h)
                            raw = {"fresh":str(latent),"missing":None,"stale":"3"}[flag]
                            mid = (l+h)/2+d
                            require(set(row)==rowkeys, f"row {n} keys")
                            require(type(row["x"]) is int and type(row["same"]) is bool
                                    and type(row["flip"]) is bool, f"row {n} types")
                            prefix = (era,x,str(d),flag,same,flip,raw,str(lo),str(hi),str(mid))
                            keys = "era x delta flag same flip raw low high mid".split()
                            require(tuple(row[k] for k in keys)==prefix, f"row {n} fields")
                            conditions = [flag != "fresh", not same, hi<=lo,
                                          abs(2*mid-lo-hi)>Q(1,4), x not in (0,2,4)]
                            labels = ["not_fresh","wrong_era","bad_span","bad_check","out_of_range"]
                            status = next((a for a,b in zip(labels,conditions) if b),"recover")
                            result = None if status!="recover" else str(4*(latent-lo)/(hi-lo))
                            require((status,result)==(row["status"],row["estimate"]), f"row {n} decision")
                            zeros += result=="0"
                            n+=1
    require(zeros == 6, "valid zeros")
    print(f"Z086: {n} independently verified rows; valid zero={zeros}; hand anchors match")

if __name__ == "__main__":
    main()
