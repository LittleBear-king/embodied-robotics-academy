"""Pure paper replay. No policy, simulator, external data or output interface."""
from dataclasses import dataclass,replace
import sys
import unittest

REV="paper-rb010-v1"
ASSIGNED=(("shell","body",500),("battery","body",200),("shoe","foot",100))

@dataclass(frozen=True)
class Meta:
    version: str=REV
    unit: str="mm"
    frame: str="paper_base"
    task: str="duck_progress"
    mass: tuple=ASSIGNED

@dataclass(frozen=True)
class Row:
    tick: int
    x: int
    y: int
    raw_left: int
    raw_right: int
    joint: tuple
    proxy: int | None
    seen_contact: bool | None
    stop: bool=False

DUCK=(Row(0,0,2,0,0,(0,0),2,False),
      Row(1,2,2,1,-1,(1,1),0,True),
      Row(2,4,2,0,0,(0,0),2,False))
QUAD=tuple(replace(r,x=0) for r in DUCK)

def grade(meta,rows):
    if meta.version!=REV:
        return ("INVALID_ID",None)
    if (meta.unit,meta.frame)!=("mm","paper_base"):
        return ("COORD",None)
    if meta.task not in ("duck_progress","quad_hold"):
        return ("TASK_DEF",None)
    if meta.mass!=ASSIGNED:
        return ("MASS_OWNER",None)
    for i,r in enumerate(rows):
        if type(r.tick) is not int or r.tick!=i:
            return ("ORDER",i)
        if (any(type(v) is not int for v in (r.x,r.y,r.raw_left,r.raw_right))
                or type(r.joint) is not tuple or len(r.joint)!=2
                or any(type(v) is not int for v in r.joint)
                or (r.proxy is not None and type(r.proxy) is not int)
                or (r.seen_contact is not None and type(r.seen_contact) is not bool)
                or type(r.stop) is not bool):
            return ("SHAPE",i)
        if r.stop:
            return ("STOP",i)
        if r.joint!=(r.raw_left,-r.raw_right):
            return ("JOINT_SIGN",i)
        if any(abs(q)>2 for q in r.joint):
            return ("JOINT_LIMIT",i)
        if r.proxy is None or r.seen_contact is None:
            return ("CONTACT_UNKNOWN",i)
        if r.seen_contact!=(r.proxy<=0):
            return ("CONTACT_MISMATCH",i)
        if abs(r.x)+abs(r.y)>6:
            return ("COUPLED_RANGE",i)
        if meta.task=="quad_hold" and r.x!=0:
            return ("HOLD_FAILED",i)
    if len(rows)!=3:
        return ("COVERAGE",None)
    if meta.task=="duck_progress" and rows[-1].x!=4:
        return ("PROGRESS_FAILED",2)
    return ("SAMPLED_PASS",None)

def mutate(rows,i,**change):
    return rows[:i]+(replace(rows[i],**change),)+rows[i+1:]

BASE=Meta()
STACK={
    "duck":(BASE,DUCK),
    "quad":(replace(BASE,task="quad_hold"),QUAD),
    "seat_swapped":(replace(BASE,mass=(ASSIGNED[0],("battery","foot",200),ASSIGNED[2])),DUCK),
    "old_version":(replace(BASE,version="other"),DUCK),
    "unit_mismatch":(replace(BASE,unit="m"),DUCK),
    "wrong_task":(replace(BASE,task="walk"),DUCK),
    "mirror_wrong":(BASE,mutate(DUCK,1,joint=(1,-1))),
    "limit":(BASE,mutate(DUCK,1,raw_left=3,joint=(3,1))),
    "contact":(BASE,mutate(DUCK,1,seen_contact=False)),
    "missing_contact":(BASE,mutate(DUCK,1,proxy=None)),
    "range":(BASE,mutate(DUCK,1,x=3,y=4)),
    "stop_and_goal":(BASE,mutate(DUCK,2,stop=True)),
    "short":(BASE,DUCK[:2]),
    "quad_drift":(replace(BASE,task="quad_hold"),mutate(QUAD,1,x=1)),
    "goal_missed":(BASE,mutate(DUCK,2,x=3)),
}
EXPECT=(("SAMPLED_PASS",None),("SAMPLED_PASS",None),("MASS_OWNER",None),
        ("INVALID_ID",None),("COORD",None),("TASK_DEF",None),("JOINT_SIGN",1),
        ("JOINT_LIMIT",1),("CONTACT_MISMATCH",1),("CONTACT_UNKNOWN",1),
        ("COUPLED_RANGE",1),("STOP",2),("COVERAGE",None),("HOLD_FAILED",1),
        ("PROGRESS_FAILED",2))

class Cases(unittest.TestCase):
    def test_full_stack(self):
        self.assertEqual(tuple(grade(*p) for p in STACK.values()),EXPECT)

    def test_same_total_not_same_owner(self):
        bad=STACK["seat_swapped"][0]
        self.assertEqual(sum(r[2] for r in bad.mass),sum(r[2] for r in BASE.mass))
        self.assertEqual(grade(bad,DUCK)[0],"MASS_OWNER")

    def test_losses_hidden_at_end(self):
        for k in ("range","contact","quad_drift"):
            meta, rows=STACK[k]
            self.assertEqual(rows[-1],(QUAD if k=="quad_drift" else DUCK)[-1])
            self.assertEqual(grade(meta,rows)[1],1)

    def test_first_stop_and_proven_zero(self):
        rows=mutate(DUCK,1,stop=True,proxy=None,seen_contact=None)
        self.assertEqual(grade(BASE,rows),("STOP",1))
        self.assertEqual(DUCK[1].proxy,0)
        self.assertEqual(grade(BASE,DUCK)[0],"SAMPLED_PASS")

    def test_strict_limits(self):
        self.assertEqual(grade(BASE,mutate(DUCK,1,raw_left=2,joint=(2,1)))[0],"SAMPLED_PASS")
        self.assertEqual(grade(BASE,mutate(DUCK,1,x=4,y=2))[0],"SAMPLED_PASS")
        self.assertEqual(grade(BASE,mutate(DUCK,1,x=4,y=3))[0],"COUPLED_RANGE")

    def test_order_and_contracts(self):
        self.assertEqual(grade(BASE,(DUCK[1],DUCK[0],DUCK[2])),("ORDER",0))
        self.assertEqual(grade(replace(BASE,frame="other"),DUCK),("COORD",None))
        self.assertEqual(grade(BASE,()),("COVERAGE",None))
        self.assertEqual(grade(BASE,mutate(DUCK,1,proxy=False)),("SHAPE",1))
        self.assertEqual(grade(BASE,mutate(DUCK,1,tick=True)),("ORDER",1))

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(REV,"position mm; mass g; joint counters abstract; no real simulator")
        for tag,(meta,rows) in STACK.items():
            print(tag,*grade(meta,rows))
        print("NO_POLICY; SAMPLED_ONLY; NO_HARDWARE_CLAIM")
    else:
        unittest.main()
