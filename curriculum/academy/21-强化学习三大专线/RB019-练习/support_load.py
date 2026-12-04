from dataclasses import dataclass, replace
from itertools import product
import sys
import unittest

NAMES = ("A","B","C","D")
POINTS = ((0,0),(4,0),(0,4),(4,4))

@dataclass(frozen=True)
class Cell:
    name: str
    geometry: str = "POSSIBLE"
    observed: int | None = None
    version: str = "support-paper-v1"
    tick: int = 8
    frame: str = "paper-plane"
    units: tuple = ("mm","mN")
    role: str = "independent-paper"

def fixture(values=(None,)*4, modes=("POSSIBLE",)*4):
    return tuple(Cell(n,m,v) for n,m,v in zip(NAMES,modes,values))

def feasible(modes, caps=(8,)*4, weight=8, right=4, top=4):
    # right/top are force resultants, not positions.
    result=[]
    for d in range(weight+1):
        vals=(weight-right-top+d,right-d,top-d,d)
        if all(0<=v<=cap and (v==0 or m=="POSSIBLE")
               for m,v,cap in zip(modes,vals,caps)):
            result.append(vals)
    return tuple(result)

def audit(rows, caps=(8,)*4):
    if (len(rows)!=4 or tuple(x.name for x in rows)!=NAMES
            or len(caps)!=4 or any(type(x) is not int or x<0 for x in caps)
            or any(x.version!="support-paper-v1" or type(x.tick) is not int
                   or x.tick!=8 or x.frame!="paper-plane" or x.units!=("mm","mN")
                   or x.role!="independent-paper" or x.geometry not in ("POSSIBLE","ABSENT")
                   or (x.observed is not None and
                       (type(x.observed) is not int or x.observed<0)) for x in rows)):
        return "INVALID",frozenset(),(),0,()
    modes=tuple(x.geometry for x in rows)
    eligible=frozenset(x.name for x in rows if x.geometry=="POSSIBLE")
    vals=tuple(x.observed for x in rows)
    observed=tuple(x.name for x in rows if x.observed is not None and x.observed>0)
    if any(x.geometry=="ABSENT" and x.observed not in (None,0) for x in rows):
        return "TOPOLOGY_CONFLICT",eligible,observed,0,()
    possibilities=feasible(modes,caps)
    compatible=tuple(p for p in possibilities if all(x is None or x==v for x,v in zip(vals,p)))
    if not possibilities:
        tag="NO_GRID_WITNESS"
    elif not compatible:
        tag="OBSERVATION_CONFLICT"
    elif any(v is None for v in vals):
        tag="PARTIAL"
    else:
        tag="OBSERVED_GRID_BALANCE"
    return tag,eligible,observed,len(possibilities),compatible

class Checks(unittest.TestCase):
    def test_rectangle(self):
        poss=feasible(("POSSIBLE",)*4)
        self.assertEqual(poss,((0,4,4,0),(1,3,3,1),(2,2,2,2),(3,1,1,3),(4,0,0,4)))
        self.assertEqual(audit(fixture())[0],"PARTIAL")
        self.assertEqual(audit(fixture((0,4,4,0)))[2],("B","C"))

    def test_same_total_wrong_moment(self):
        self.assertEqual(audit(fixture((4,4,0,0)))[0],"OBSERVATION_CONFLICT")
        self.assertEqual(audit(fixture((4,0,0,4)))[0],"OBSERVED_GRID_BALANCE")

    def test_missing_and_zero(self):
        self.assertEqual(audit(fixture((None,)*4))[3:],(5,feasible(("POSSIBLE",)*4)))
        self.assertEqual(audit(fixture((0,None,None,None)))[4],((0,4,4,0),))
        self.assertEqual(audit(fixture((0,None,None,None)))[0],"PARTIAL")
        self.assertEqual(audit(fixture((0,0,0,0)))[0],"OBSERVATION_CONFLICT")

    def test_geometry_and_capacity(self):
        self.assertEqual(audit(fixture(),(1,)*4)[0],"NO_GRID_WITNESS")
        self.assertEqual(audit(fixture(modes=("POSSIBLE","POSSIBLE","ABSENT","ABSENT")))[0],
                         "NO_GRID_WITNESS")
        self.assertEqual(audit(fixture((0,4,4,0),("POSSIBLE","ABSENT","POSSIBLE","POSSIBLE")))[0],
                         "TOPOLOGY_CONFLICT")

    def test_identity(self):
        rows=fixture((2,2,2,2))
        for kw in (dict(role="echo"),dict(frame="wrong"),dict(tick=9),dict(version="old"),
                   dict(units=("m","mN")),dict(observed=True),dict(name="B")):
            self.assertEqual(audit((replace(rows[0],**kw),)+rows[1:])[0],"INVALID")

    def test_grid(self):
        count=0
        modes=("POSSIBLE",)*4
        for w in range(1,6):
            by_moment={}
            for p in product(range(w+1),repeat=4):
                if sum(p)!=w:
                    continue
                mx=sum(x*f for (x,y),f in zip(POINTS,p))
                my=sum(y*f for (x,y),f in zip(POINTS,p))
                by_moment.setdefault((mx,my),set()).add(p)
            for r,t in product(range(w+1),repeat=2):
                self.assertEqual(set(feasible(modes,(w,)*4,w,r,t)),by_moment[(4*r,4*t)])
                count+=1
        self.assertEqual(count,90)

def report():
    print("support-paper-v1 plane=paper-plane mm mN tick=8 physical=UNVERIFIED")
    for label, rows, caps in (
        ("no-observation",fixture(),(8,)*4),
        ("even",fixture((2,2,2,2)),(8,)*4),
        ("diagonal",fixture((4,0,0,4)),(8,)*4),
        ("same-total-wrong-moment",fixture((4,4,0,0)),(8,)*4),
        ("zero-only",fixture((0,None,None,None)),(8,)*4),
        ("inside-with-too-little-capacity",fixture(),(1,)*4),
        ("absent-but-positive",fixture((0,4,4,0),("POSSIBLE","ABSENT","POSSIBLE","POSSIBLE")),(8,)*4),
    ):
        tag, geo, obs, count, sets=audit(rows,caps)
        print(label,tag,tuple(sorted(geo)),obs,count,sets)
    print("grid=90 moment targets; weight=8, center=(2,2), moment-pair=(16,16)")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
