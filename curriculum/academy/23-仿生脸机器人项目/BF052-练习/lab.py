"""Synthetic geometry and blank paired-review forms only."""
from pathlib import Path
import itertools,json,sys

# Rows use paired y-rise, lateral outward motion, and vertical cheek marks.
FACTORS={
    "K7":([2,2],[0,0],[0,0]), "N4":([2,2],[2,2],[0,0]),
    "P2":([2,2],[0,0],[1,1]), "R8":([2,2],[2,2],[1,1]),
    "T5":([4,4],[0,0],[0,0]),
}
PAIRS=[("K7","N4"),("K7","P2"),("N4","R8"),("P2","R8"),("T5","R8")]

def build():
    base={"left":[-4,0],"right":[4,0],"cheek_left":[-3,3],"cheek_right":[3,3]}
    shapes={}
    evidence={}
    for code,(u,x,c) in FACTORS.items():
        pts={"left":[-4-x[0],u[0]],"right":[4+x[1],u[1]],
             "cheek_left":[-3,3+c[0]],"cheek_right":[3,3+c[1]]}
        shapes[code]=pts
        lengths=[a*a+b*b for a,b in zip(u,x)]
        evidence[code]=dict(up=u,out=x,cheek=c,corner_distance_squared=lengths)
    form={}
    for sheet,flip in [("form-A",False),("form-B",True)]:
        seq=list(reversed(PAIRS)) if flip else PAIRS
        ordered=[(b,a) for a,b in seq] if flip else seq
        form[sheet]=[
          dict(items=list(ab), amplitude=None,naturalness=None,notes=None)
          for ab in ordered
        ]
    return {
        "geometry.json":dict(source="synthetic-coordinate-deck",reference=base,items=shapes),
        "blank_review.json":dict(valid=["first","second","equal","unjudgeable"],
                                 recorded_reviews=0,forms=form),
        "key_internal.json":dict(evidence=evidence,pairs=[list(x) for x in PAIRS]),
    }

def main():
    output=build()
    def dump(x): return json.dumps(x,sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1:
        print(dump(output),end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir()
        for filename,value in output.items():
            (p/filename).write_text(dump(value),encoding="utf8")
    else:
        raise SystemExit("usage: lab.py [--new-dir NEW_DIR]")
if __name__=="__main__": main()
