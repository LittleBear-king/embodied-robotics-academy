import json
import sys
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path

def need(ok,why):
    if not ok:
        raise SystemExit(why)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_demo.py REPORT")
    d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(d)=={"version","rows","counts"} and d["version"]=="Z091.paper.1","root")
    need(len(d["rows"])==160,"length")
    all_gates=Counter()
    counts=Counter()
    anchors={}
    for i,(c,ae,be,fe,w) in enumerate(product(
        ((0,1),(-1,1),(-1,0),(-2,-1)),(False,True),(False,True),(False,True),
        map(F,["0","3/7","1/2","3/5","1"]))):
        r=d["rows"][i]
        need(set(r)=={"input","cards","front","best"},f"row {i} fields")
        need(all(type(z) is bool for z in r["input"][1:4]),f"row {i} input types")
        need(r["input"]==[list(c),ae,be,fe,str(w)],f"row {i} identity")
        ranges=[[(1,2),(0,1)],[(0,1),(1,1)],[(0,1),c],[(0,1),(-2,-1)],
                [(1,2),(1,2)],[(0,1),(0,0)]]
        era=(ae,be,True,True,False,fe)
        # Store twice the soft losses; scalar cost is score/(2*q).
        soft=[(2,8),(8,2),(4,5),(0,0),(0,0),(10,10)]
        expected=[]; admitted={}
        p,q=w.numerator,w.denominator
        for name,ids,rs,(x,y) in zip("ABCDEF",era,ranges,soft):
            grids=[set(range(lo,hi+1)) for lo,hi in rs]
            verdict="wrong_era" if not ids else "pass" if all(min(g)>=0 for g in grids) else (
                     "fail" if not all(any(v>=0 for v in g) for g in grids) else "unknown")
            all_gates[(name,verdict)]+=1
            score=p*x+(q-p)*y
            if verdict=="pass":
                admitted[name]=(x,y,score)
            expected.append([name,ids,[list(z) for z in rs],[str(F(x,2)),str(F(y,2))],
                             verdict,str(F(score,2*q)) if verdict=="pass" else None])
        need(r["cards"]==expected and all(type(z[1]) is bool for z in r["cards"]),f"row {i} card")
        front=[]
        best_y=None
        for x in sorted({z[0] for z in admitted.values()}):
            curr=min(z[1] for z in admitted.values() if z[0]==x)
            if best_y is None or curr<best_y:
                front.extend(k for k,z in admitted.items() if (x,curr)==z[:2])
                best_y=curr
        front.sort()
        best=[] if not front else [k for k in front if admitted[k][2]==min(admitted[j][2] for j in front)]
        need((r["front"],r["best"])==(front,best),f"row {i} ranking")
        counts["".join(best) or "empty"]+=1
        if ae and be and fe:
            anchors[(c,str(w))]="".join(best)
    need(dict(counts)==d["counts"],"counts recomputation")
    need(counts["empty"]==15 and counts["F"]==15 and counts["AB"]==6,"hand counts")
    need(all_gates[("C","pass")]==40 and all_gates[("C","unknown")]==80 and all_gates[("C","fail")]==40,
         "C hand gates")
    need([anchors[((0,1),str(w))] for w in ["0","3/7","1/2","3/5","1"]]==["B","BC","C","AC","A"],
         "full set hand witnesses")
    print("Z091: 160 cases, independent level sweep and integer score; C/empty/tie anchors verified")

if __name__=="__main__":
    main()
