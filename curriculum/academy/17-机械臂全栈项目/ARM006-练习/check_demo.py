"""Independent generated-free table and nearest/farthest rectangle points."""
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import sys

FRAME="ARM006-paper-v1"
NORMAL={"A":["57/16","53/8"],"B":["33/8","65/8"],"C":["-4","-31/8"]}
NOMINAL={"A":["5","5"],"B":["6","6"],"C":["-4","-4"]}
WIDER={"A":["17/16","85/8"],"B":["9/8","105/8"],"C":["-4","-23/8"]}

def expect(bounds,covered=("A","B"),out=("C",),uncertain=(),dominance=(),not_orderable=(("A","B"),)):
    return dict(state="PAPER_SCREEN",bounds=bounds,covered=list(covered),excluded=list(out),
                coverage_unknown=list(uncertain),strict_dominance=[list(x) for x in dominance],
                not_orderable=[list(x) for x in not_orderable])

def verify(p):
    r=json.loads(p.read_text(encoding="utf-8"))
    if r["contract"]!=FRAME or r["hardware"]!="NOT_RUN":
        raise ValueError("scope")
    es={
      "usual_box":expect(NORMAL),
      "nominal":expect(NOMINAL,dominance=(("B","A"),),not_orderable=()),
      "larger_box":expect(WIDER),
      "straddles_inner":expect({"A":["-15/16","125/8"],"B":["-15/16","153/8"],"C":["-4","-7/8"]},
                               covered=(),uncertain=("A","B"),not_orderable=()),
      "wrong_frame":dict(state="FRAME_REJECT"),
      "missing_point":dict(state="INVENTORY_REJECT"),
      "duplicate_point":dict(state="INVENTORY_REJECT"),
      "bad_uncertainty":dict(state="UNCERTAINTY_REJECT"),
    }
    if r["cases"]!=es:
        raise ValueError("independent candidate table")
    points={"P":(3,0),"Q":(5,0),"R":(5,3),"S":(2,4)}
    bases={"A":(0,0),"B":(0,1),"C":(3,0)}
    for k,(bx,by) in bases.items():
        for name,(px,py) in points.items():
            corner=[]
            for x,y in product((F(-1,4),F(1,4)),repeat=2):
                corner.append((px-bx+x)**2+(py-by+y)**2)
            near=[min((abs(x) for x in (d-F(1,4),d+F(1,4))),default=0)
                  if abs(d)>F(1,4) else 0 for d in (px-bx,py-by)]
            bottom=sum(x*x for x in near)
            top=max(corner)
            if [bottom,top]!=list(map(F,r["detailed"][k][name][:2])):
                raise ValueError("rectangle")
    if r["detailed"]["A"]["R"][3]!="30":
        raise ValueError("maximum is inside squared distance interval")
    print("ARM006 PASS: 8 paper cards; 12 boxes / 48 corners; no device or path")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
