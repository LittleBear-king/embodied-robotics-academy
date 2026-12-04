from dataclasses import dataclass, replace
from itertools import product
import unittest
import sys

@dataclass(frozen=True)
class Frame:
    active: tuple = ((0,0),(6,0),(6,4),(0,4))
    center: tuple | None = (3,2)
    error: tuple | None = (1,1)
    reserve: int = 1
    tick: int = 8
    version: str = "center-paper-v1"
    unit: str = "mm"
    axis: str = "virtual-ground"
    epoch: int = 2
    source: str = "independent-paper"

def cross(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])

def hull(points):
    pts=sorted(set(points))
    if len(pts)<2:
        return tuple(pts)
    def half(seq):
        out=[]
        for p in seq:
            while len(out)>=2 and cross(out[-2],out[-1],p)<=0:
                out.pop()
            out.append(p)
        return out
    return tuple(half(pts)[:-1]+half(reversed(pts))[:-1])

def membership(poly,p):
    if not poly:
        return "OUTSIDE"
    if len(poly)==1:
        return "BOUNDARY" if p==poly[0] else "OUTSIDE"
    if len(poly)==2:
        a,b=poly
        return ("BOUNDARY" if not cross(a,b,p) and
                all(min(x,y)<=z<=max(x,y) for x,y,z in zip(a,b,p))
                else "OUTSIDE")
    tests=tuple(cross(a,b,p) for a,b in zip(poly,poly[1:]+poly[:1]))
    return ("OUTSIDE" if min(tests)<0 else "BOUNDARY" if 0 in tests else "INTERIOR")

def point(p):
    return type(p) is tuple and len(p)==2 and all(type(t) is int for t in p)

def evaluate(x):
    if (x.version!="center-paper-v1" or x.unit!="mm" or x.axis!="virtual-ground"
            or type(x.epoch) is not int or x.epoch!=2 or x.source!="independent-paper"
            or type(x.tick) is not int or x.tick!=8 or type(x.reserve) is not int
            or x.reserve<0 or type(x.active) is not tuple
            or not all(point(p) for p in x.active)
            or x.center is not None and not point(x.center)
            or x.error is not None and (not point(x.error) or min(x.error)<0)):
        return "INVALID",None,None,None
    poly=hull(x.active)
    if not poly:
        return "NO_SUPPORT",poly,None,None
    if x.center is None:
        return "CENTER_UNKNOWN",poly,None,None
    tag=membership(poly,x.center)
    if x.error is None:
        return tag,poly,"UNCERTAINTY_UNKNOWN",None
    ex,ey=x.error
    cx,cy=x.center
    r=x.reserve
    corners=tuple((cx+sx*(ex+r),cy+sy*(ey+r)) for sx,sy in product((-1,1),repeat=2))
    witness=next((p for p in corners if membership(poly,p)=="OUTSIDE"),None)
    return tag,poly,"NOT_GUARANTEED" if witness is not None else "INCLUDED",witness

class Checks(unittest.TestCase):
    def test_nominal_and_robust(self):
        self.assertEqual(evaluate(Frame())[0::2],("INTERIOR","INCLUDED"))
        x=evaluate(Frame(center=(1,2)))
        self.assertEqual((x[0],x[2],x[3]),("INTERIOR","NOT_GUARANTEED",(-1,0)))
        self.assertEqual(evaluate(Frame(center=(0,2)))[0],"BOUNDARY")
        self.assertEqual(evaluate(Frame(center=(-1,2)))[0],"OUTSIDE")

    def test_diagonal_and_triangle(self):
        d=Frame(active=((0,0),(3,2),(6,4)),error=(0,0),reserve=0)
        self.assertEqual(evaluate(d),("BOUNDARY",((0,0),(6,4)),"INCLUDED",None))
        self.assertEqual(evaluate(replace(d,reserve=1))[2],"NOT_GUARANTEED")
        self.assertEqual(evaluate(replace(d,center=(3,3)))[0],"OUTSIDE")
        t=Frame(active=((0,0),(6,0),(0,4)),center=(4,3))
        self.assertEqual(evaluate(t)[0],"OUTSIDE")

    def test_missing_and_single(self):
        self.assertEqual(evaluate(Frame(center=None))[0],"CENTER_UNKNOWN")
        self.assertEqual(evaluate(Frame(error=None))[2],"UNCERTAINTY_UNKNOWN")
        self.assertEqual(evaluate(Frame(active=())),("NO_SUPPORT",(),None,None))
        self.assertEqual(evaluate(Frame(active=((3,2),),error=(0,0),reserve=0))[0::2],
                         ("BOUNDARY","INCLUDED"))

    def test_contract(self):
        for kw in (dict(epoch=1),dict(version="old"),dict(unit="m"),dict(source="echo"),
                   dict(axis="wrong"),dict(tick=9),dict(error=(-1,1)),dict(reserve=True)):
            self.assertEqual(evaluate(replace(Frame(),**kw))[0],"INVALID")

    def test_reorder_translate(self):
        f=Frame(center=(1,2))
        self.assertEqual(evaluate(replace(f,active=f.active[::-1]+((0,0),))),evaluate(f))
        shifted=replace(f,active=tuple((x+7,y-2) for x,y in f.active),center=(8,0))
        a,b=evaluate(f),evaluate(shifted)
        self.assertEqual(a[0::2],b[0::2])
        self.assertEqual(b[3],(a[3][0]+7,a[3][1]-2))

    def test_rect_grid(self):
        count=0
        for x,y,ex,ey,r in product(range(-2,9),range(-2,7),range(3),range(3),range(3)):
            pred=evaluate(Frame(center=(x,y),error=(ex,ey),reserve=r))
            self.assertEqual(pred[0], "OUTSIDE" if not (0<=x<=6 and 0<=y<=4)
                             else "INTERIOR" if 0<x<6 and 0<y<4 else "BOUNDARY")
            self.assertEqual(pred[2],"INCLUDED" if min(x,6-x)>=ex+r
                             and min(y,4-y)>=ey+r else "NOT_GUARANTEED")
            count+=1
        self.assertEqual(count,2673)

def report():
    print("center-paper-v1 millimeters virtual-ground epoch=2 tick=8 physical=UNVERIFIED")
    for name, f in (
        ("covered",Frame()), ("inside-but-no-reserve",Frame(center=(1,2))),
        ("exact-edge",Frame(center=(0,2),error=(0,0),reserve=0)),
        ("same-center-diagonal",Frame(active=((0,0),(6,4)))),
        ("bbox-only-wrong",Frame(active=((0,0),(6,0),(0,4)),center=(4,3))),
        ("center-missing",Frame(center=None)),("error-missing",Frame(error=None)),
        ("unsupported",Frame(active=())),
    ):
        print(name,evaluate(f))
    print("grid=2673; uncertainty/reserve=axis-aligned boxes; not dynamic stability")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
