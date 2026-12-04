"""Independent hand cases, primitive slope integration and subtractive corners."""
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import sys

def s(x):return dict(state=x)
def done(x,beam,gap):
    return dict(state=x,beam_only=beam,gap=gap,model="8",capacity="NOT_CHECKED")

W="PAPER_COMPARABLE_WITHIN"
E={
 "fixture_A":done(W,["15/2","17/2"],["-1/2","1/2"]),
 "fixture_B_corrected":done(W,["7","9"],["-1","1"]),
 "fixture_B_without_monitor":s("REFERENCE_UNKNOWN"),
 "B_apparent_match_unproven":s("REFERENCE_UNKNOWN"),
 "orthogonal_monitor":s("REFERENCE_UNKNOWN"),
 "wrong_load_position":s("CONTEXT_REJECT"),
 "different_object":s("CONTEXT_REJECT"),
 "bad_reading_order":s("READING_CONTRACT_REJECT"),
 "fully_outside":done("PAPER_COMPARABLE_OUTSIDE",["10","11"],["2","3"]),
 "straddle":done("PAPER_BOUNDARY_UNCERTAIN",["17/2","19/2"],["1/2","3/2"]),
}

def verify(p):
    data=json.loads(p.read_text(encoding="utf-8"))
    if data!=dict(contract="ARM016-paper-v1",hardware="NOT_RUN",cases=E):
        raise ValueError("manual table")
    L=400
    ei=16000000
    # Integral of (L-x) * q(x) * load / EI, with q(x)=L-x.
    a,b,c=F(L*L*L),-F(L*L*L),F(L**3,3)
    if F(6,ei)*(a+b+c)!=8:
        raise ValueError("independent curvature weighted integral")
    a=[F(str(x)) for x in E["fixture_B_corrected"]["beam_only"]]
    corners=[x-y for x,y in product((F(21,2),F(23,2)),(F(5,2),F(7,2)))]
    if [min(corners),max(corners)]!=a:
        raise ValueError("independent corner check")
    print("ARM016 PASS: 10 paper cards; independent curvature integral and four subtraction corners; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
