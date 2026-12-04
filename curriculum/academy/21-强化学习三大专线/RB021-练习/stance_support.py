from dataclasses import dataclass, replace
from itertools import product
import unittest
import sys

EXPECTED = tuple(range(7))

@dataclass(frozen=True)
class Row:
    tick: int
    height: int | None = 30
    tilt: int | None = 0
    left: int | None = 4
    right: int | None = 4
    version: str = "stance-paper-v1"
    epoch: int = 2
    axis: str = "virtual-plane-upright"
    units: tuple = ("ms-grid","mm","mrad","mN")
    pose_source: str = "paper-pose"
    support_source: str = "paper-support"

def gates(r):
    pose = (None if r.height is None or r.tilt is None
            else 28<=r.height<=32 and -2<=r.tilt<=2)
    support = (None if r.left is None or r.right is None
               else r.left>=2 and r.right>=2 and 7<=r.left+r.right<=9)
    return pose,support

def classify(rows):
    if (any(type(r.tick) is not int or r.tick not in EXPECTED
            or r.version!="stance-paper-v1" or type(r.epoch) is not int or r.epoch!=2
            or r.axis!="virtual-plane-upright" or r.units!=("ms-grid","mm","mrad","mN")
            or r.pose_source!="paper-pose" or r.support_source!="paper-support"
            or any(v is not None and type(v) is not int for v in (r.height,r.tilt,r.left,r.right))
            or any(v is not None and v<0 for v in (r.left,r.right)) for r in rows)
            or len({r.tick for r in rows}) != len(rows)):
        return "INVALID",(),(),None
    by_tick={r.tick:r for r in rows}
    tab=tuple(gates(by_tick[t]) if t in by_tick else (None,None) for t in EXPECTED)
    candidates=tuple(
        ("PASS" if all(v is True for v in w) else
         "BLOCKED" if any(v is False for v in w) else "OPEN")
        for i in range(5) for w in (
            tuple(x for pair in tab[i:i+3] for x in pair),))
    good=next((i for i,x in enumerate(candidates) if x=="PASS"),None)
    tag=("SAMPLED_DWELL" if good is not None else
         "UNRESOLVED" if "OPEN" in candidates else "NO_SAMPLED_DWELL")
    return tag,tab,candidates,good

BASE = tuple(Row(i) for i in EXPECTED)
ALT = tuple(replace(r, left=0,right=8) if r.tick in (1,3,5) else r for r in BASE)
MISS = tuple(replace(r,left=None,right=None) if r.tick in (1,3,5) else r for r in BASE)
TILT = tuple(replace(r,tilt=3) if r.tick in (1,3,5) else r for r in BASE)

class Checks(unittest.TestCase):
    def test_normal_and_boundary(self):
        self.assertEqual(classify(BASE),("SAMPLED_DWELL",((True,True),)*7,("PASS",)*5,0))
        self.assertEqual(gates(Row(0,28,-2,2,5)),(True,True))
        self.assertEqual(gates(Row(0,32,2,2,7)),(True,True))
        self.assertEqual(gates(Row(0,32,2,7,7)),(True,False))

    def test_same_pose_total(self):
        self.assertEqual(tuple((r.height,r.tilt,r.left+r.right) for r in BASE),
                         tuple((r.height,r.tilt,r.left+r.right) for r in ALT))
        self.assertEqual(classify(ALT)[0],"NO_SAMPLED_DWELL")
        self.assertEqual(classify(TILT)[1][1],(False,True))
        self.assertEqual(classify(TILT)[0],"NO_SAMPLED_DWELL")

    def test_gap(self):
        self.assertEqual(classify(MISS)[0],"UNRESOLVED")
        self.assertEqual(classify(BASE[::2])[0],"UNRESOLVED")
        self.assertEqual(classify(BASE[3:])[3],3)
        self.assertEqual(classify(())[0],"UNRESOLVED")

    def test_window(self):
        x=tuple(replace(r,left=0,right=8) if r.tick in (0,1,5) else r for r in BASE)
        self.assertEqual(classify(x)[2:],(("BLOCKED","BLOCKED","PASS","BLOCKED","BLOCKED"),2))
        self.assertEqual(classify(x[::-1]),classify(x))

    def test_identity(self):
        for kw in (dict(support_source="echo"),dict(pose_source="display"),
                   dict(epoch=1),dict(version="old"),dict(axis="other"),dict(tick=7),
                   dict(left=True),dict(left=-1),dict(units=("s","mm","mrad","mN"))):
            self.assertEqual(classify((replace(BASE[0],**kw),)+BASE[1:])[0],"INVALID")
        self.assertEqual(classify(BASE+BASE[:1])[0],"INVALID")

    def test_grid(self):
        for marks in product("GBU",repeat=7):
            rows=tuple(Row(i,left={"G":4,"B":0,"U":None}[m],right=4)
                       for i,m in enumerate(marks))
            s="".join(marks)
            expected=("SAMPLED_DWELL" if "GGG" in s else
                      "UNRESOLVED" if "GGG" in s.replace("U","G") else "NO_SAMPLED_DWELL")
            self.assertEqual(classify(rows)[0],expected)

def report():
    print("stance-paper-v1 axis=virtual-plane-upright; epoch=2; physical=UNVERIFIED")
    for name,rows in (("base",BASE),("same-pose-same-total",ALT),
                      ("same-load-bad-pose",TILT),("missing-support",MISS),
                      ("only-even-samples",BASE[::2]),("late-window",BASE[3:])):
        print(name,*classify(rows))
    print("grid=2187; dwell=three consecutive planned sampled slots; not continuous stability")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
