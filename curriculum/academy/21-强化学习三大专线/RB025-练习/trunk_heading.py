from dataclasses import dataclass, replace
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Frame:
    goal: int = 179
    measured: int | None = -179
    goal_frame: str = "world"
    measured_frame: str = "world"
    world_from_route: int | None = None
    transform_tick: int | None = None
    tick: int = 8
    unit: str = "deg"
    epoch: int = 2
    version: str = "yaw-paper-v1"
    source: str = "independent-paper"

def canonical(a):
    return (a+180)%360-180

def evaluate(f):
    if (f.version!="yaw-paper-v1" or f.tick!=8 or type(f.tick) is not int
            or f.unit!="deg" or f.source!="independent-paper"
            or type(f.epoch) is not int or f.epoch!=2
            or f.goal_frame not in ("world","route")
            or f.measured_frame not in ("world","route")
            or type(f.goal) is not int
            or any(v is not None and type(v) is not int
                   for v in (f.measured,f.world_from_route,f.transform_tick))):
        return "INVALID",None,None,None,None
    uses_mapping="route" in (f.goal_frame,f.measured_frame)
    if uses_mapping and (f.world_from_route is None or f.transform_tick!=f.tick):
        return "FRAME_UNKNOWN",None,None,None,None
    shift=f.world_from_route if uses_mapping else 0
    target=canonical(f.goal+(shift if f.goal_frame=="route" else 0))
    if f.measured is None:
        return "OBSERVATION_UNKNOWN",target,None,None,None
    measured=canonical(f.measured+(shift if f.measured_frame=="route" else 0))
    err=canonical(target-measured)
    if err==-180:
        return "HALF_TURN_DIRECTION_UNKNOWN",target,measured,180,None
    return ("WITHIN" if abs(err)<=3 else "OUTSIDE",target,measured,abs(err),err)

class Checks(unittest.TestCase):
    def test_wrap(self):
        self.assertEqual(evaluate(Frame()),("WITHIN",179,-179,2,-2))
        self.assertEqual(evaluate(Frame(goal=-179,measured=179)),("WITHIN",-179,179,2,2))
        self.assertEqual(evaluate(Frame(goal=360,measured=0)),("WITHIN",0,0,0,0))

    def test_frames(self):
        f=Frame(goal=0,measured=32,goal_frame="route",world_from_route=30,transform_tick=8)
        self.assertEqual(evaluate(f),("WITHIN",30,32,2,-2))
        self.assertEqual(evaluate(replace(f,goal_frame="world"))[0],"OUTSIDE")
        self.assertEqual(evaluate(replace(f,transform_tick=7))[0],"FRAME_UNKNOWN")
        self.assertEqual(evaluate(replace(f,measured=None)),("OBSERVATION_UNKNOWN",30,None,None,None))

    def test_near_tie(self):
        for a in (-180,180,540):
            self.assertEqual(evaluate(Frame(goal=a,measured=0)),
                             ("HALF_TURN_DIRECTION_UNKNOWN",-180,0,180,None))
        self.assertEqual(evaluate(Frame(goal=179,measured=0))[-1],179)
        self.assertEqual(evaluate(Frame(goal=181,measured=0))[-1],-179)

    def test_boundaries(self):
        for a,s in ((3,"WITHIN"),(-3,"WITHIN"),(4,"OUTSIDE"),(-4,"OUTSIDE")):
            self.assertEqual(evaluate(Frame(goal=a,measured=0))[0],s)

    def test_identity(self):
        for change in (dict(measured_frame="body"),dict(unit="rad"),dict(epoch=1),
                       dict(tick=9),dict(version="old"),dict(source="echo"),dict(goal=True)):
            self.assertEqual(evaluate(replace(Frame(),**change))[0],"INVALID")

    def test_grid(self):
        count=0
        for a,b in product(range(-360,361,17),repeat=2):
            ref=a-b
            choices=tuple(ref+360*k for k in range(-3,4))
            best=min(map(abs,choices))
            got=evaluate(Frame(goal=a,measured=b))
            self.assertEqual(got[3],best)
            self.assertEqual(got[4],None if best==180 else next(x for x in choices if abs(x)==best))
            self.assertEqual(evaluate(Frame(goal=a+360,measured=b-360)),got)
            count+=1
        self.assertEqual(count,1849)

def report():
    print("yaw-paper-v1 deg; +CCW viewed from +z; world; physical=UNVERIFIED")
    for label,f in (
        ("wrap",Frame()),
        ("reverse",Frame(goal=-179,measured=179)),
        ("route-equivalent",Frame(goal=0,measured=32,goal_frame="route",
                                   world_from_route=30,transform_tick=8)),
        ("wrong-comparison",Frame(goal=0,measured=32)),
        ("stale-frame",Frame(goal=0,measured=32,goal_frame="route",
                              world_from_route=30,transform_tick=7)),
        ("half-turn",Frame(goal=180,measured=0)),
        ("missing",Frame(measured=None)),
    ):
        print(label,evaluate(f))
    print("grid=1849; closed tolerance=3 deg; signed error desired minus observed")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
