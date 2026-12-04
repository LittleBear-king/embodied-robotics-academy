"""Manual reactions and independent equilibrium about the other support."""
from itertools import product
from fractions import Fraction as F
import json
from pathlib import Path
import sys

def pair(a,b,state="PAPER_REACTIONS"):
    return dict(state=state,A=[str(a)]*3,B=[str(b)]*3,
                peak_abs=[str(abs(a)),str(abs(b))])

E={
 "inside":pair(6,6),"end_overhang":pair(-6,18),
 "wide_keep_overhang":pair(-3,15),"wide_keep_force_coordinate":pair(3,9),
 "left_extreme":pair(21,-9),"pure_couple":pair(2,-2),
 "combined_range":dict(state="PAPER_REACTIONS",A=["-23/2","-6","-3/2"],
                       B=["23/2","18","51/2"],peak_abs=["23/2","51/2"]),
 "up_only_model":pair(-6,18,"CONTACT_UNPROVEN"),
 "zero_span":dict(state="DEGENERATE_SPAN"),"unknown_arm":dict(state="MISSING_LOAD_EVIDENCE"),
 "wrong_frame":dict(state="CONTEXT_REJECT"),"invalid_range":dict(state="LOAD_INPUT_REJECT"),
}
FIX={
 "inside":(4,12,2,0),"end_overhang":(4,12,6,0),"wide_keep_overhang":(8,12,10,0),
 "wide_keep_force_coordinate":(8,12,6,0),"left_extreme":(4,12,-3,0),"pure_couple":(4,0,0,8),
}

def verify(path):
    r=json.loads(path.read_text(encoding="utf-8"))
    if r!=dict(contract="ARM013-paper-v1",hardware="NOT_RUN",cases=E):
        raise ValueError("manual result table")
    for name,(span,f,x,c) in FIX.items():
        st=r["cases"][name]
        a,b=F(st["A"][1]),F(st["B"][1])
        if -span*a-f*(x-span)+c!=0 or a+b!=f:
            raise ValueError("independent B-origin equilibrium")
    combos=[]
    for f,x,c in product((10,14),(5,7),(-4,4)):
        a=F(f*(4-x)+c,4)
        combos.append((a,f-a))
    ra,rb=zip(*combos)
    if [min(ra),max(ra),min(rb),max(rb)]!=[F(-23,2),F(-3,2),F(23,2),F(51,2)]:
        raise ValueError("interval range")
    print("ARM013 PASS: 12 paper cards; 6 B-origin balances; 8 extrema; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
