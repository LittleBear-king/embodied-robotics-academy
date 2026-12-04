"""Independent example geometry and manual branch-cell expectations."""
import json
from fractions import Fraction as F
from pathlib import Path
import sys

def state(s,**kw):
    return dict(state=s,**kw)

def b(x,y,risk):
    return dict(elbow=[str(x),str(y)],possible_interference=risk)

OK="PAPER_CLEAR_WITNESS"
RISK="POSSIBLE_INTERFERENCE"
E={
 "inside_hole":state("RADIAL_UNREACHABLE",r2="1"),
 "outside":state("RADIAL_UNREACHABLE",r2="81"),
 "axis_incompatible":state("ORIENTATION_RESTRICTED",branch_count=2),
 "only_up":state(OK,branches=[b(4,-3,False)]),
 "upper_box_only":state(RISK,branches=[b(4,3,True)]),
 "other_branch_clear":state(OK,branches=[b(4,3,True),b(4,-3,False)]),
 "both_suspects":state(RISK,branches=[b(4,3,True),b(4,-3,True)]),
 "touch_is_suspect":state(RISK,branches=[b(4,3,True)]),
 "no_obstacle_map":state("OBSTACLE_EVIDENCE_UNKNOWN"),
 "invalid_rectangle":state("OBSTACLE_CONTRACT_REJECT"),
 "wrong_frame":state("CONTEXT_REJECT"),
 "inside_ideal_irrational":state("EXACT_BRANCH_UNSUPPORTED",r2="9"),
 "outer_single_branch":state(OK,branches=[b(5,0,False)]),
}

def verify(p):
    r=json.loads(p.read_text(encoding="utf-8"))
    if r!={"contract":"ARM008-paper-v1","hardware":"NOT_RUN","path":"NOT_CHECKED","cases":E}:
        raise ValueError("manual state table")
    if any(x*x+y*y!=25 or (4-x)**2+y*y!=9 for x,y in [(4,3),(4,-3)]):
        raise ValueError("link length identity")
    ex,ey=map(F,r["cases"]["upper_box_only"]["branches"][0]["elbow"])
    rect_x_max,rect_y_min=F(1),F(2)
    if not (0<rect_x_max<ex and ey*rect_x_max/ex<rect_y_min):
        raise ValueError("reference false positive")
    print("ARM008 PASS: 13 paper cards; distinct reach/orientation/conservative overlap; path NOT_CHECKED")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
