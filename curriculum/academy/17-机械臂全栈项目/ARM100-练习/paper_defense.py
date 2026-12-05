"""Closed paper review. No robot, interface, measurements, or actual enable."""
from dataclasses import dataclass
from fractions import Fraction as Q

@dataclass(frozen=True)
class Context:
    fixture: str
    revision: str
    frame: str
    units: str
    epoch: str

@dataclass(frozen=True)
class Witness:
    context: Context
    top: tuple
    provenance: str = "paper-synthetic"

EXPECTED = Context("classroom-tray","r1","paper-base","paper-mm","session-a")
MARGIN = Q(1,2)
PATH = (3,3)

def interval(pair):
    lo,hi=pair
    if any(type(x) not in (int,Q) for x in (lo,hi)) or not 0<=lo<=hi:
        raise ValueError("invalid paper height")
    return lo,hi

def classify(path,top,margin):
    a,b=interval(path)
    c,d=interval(top)
    if type(margin) not in (int,Q) or margin<=0:
        raise ValueError("invalid paper margin")
    gap=a-d,b-c
    outcome="pass" if gap[0]>=margin else "fail" if gap[1]<margin else "unknown"
    return outcome,gap

def review(witness=None):
    ready=(witness is not None and witness.context==EXPECTED and witness.provenance=="paper-synthetic")
    if not ready:
        return ("unknown",None,"missing-or-unbound","unmeasured",False)
    try:
        outcome,gap=classify(PATH,witness.top,MARGIN)
    except (TypeError,ValueError):
        return ("unknown",None,"invalid-paper-bounds","unmeasured",False)
    # False is a permanent curriculum boundary, not a state machine output.
    return outcome,gap,"paper-only","unmeasured",False

def paper_transform(point,offset,quarter_turn):
    if quarter_turn not in (-1,1) or type(quarter_turn) is not int:
        raise ValueError("needs stated 90 degree orientation")
    if len(point)!=2 or len(offset)!=2 or any(type(x) not in (int,Q) for x in (*point,*offset)):
        raise ValueError("invalid paper planar vector")
    x,y=point
    u,v=offset
    return u-quarter_turn*y,v+quarter_turn*x

if __name__=="__main__":
    print("open",review())
    for text,band in (("clear",(1,2)),("boundary",(Q(9,4),Q(11,4))),("blocked",(3,4))):
        print(text,review(Witness(EXPECTED,band)))
    print("possible registration A/B",paper_transform((2,1),(10,20),1),
          paper_transform((2,1),(10,20),-1))
