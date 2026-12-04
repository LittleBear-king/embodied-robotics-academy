from dataclasses import dataclass, replace
from itertools import product
from fractions import Fraction as F
import sys
import unittest

REV = "actuation-paper-v1"
CANDIDATES = tuple(product((0,1),(1,3),(1,2)))

@dataclass(frozen=True)
class Frame:
    tick: int
    target: int
    z_obs: int | None
    a_obs: F | int | None
    revision: str = REV
    axis: str = "paper-A"
    units: tuple = ("ms-grid","mrad","rad/s^2")
    source: str = "independent-paper"
    epoch: int = 2

def clip(x,n):
    return min(n,max(-n,x))

def replay(targets, model):
    delay, step, inertia = model
    adopted = 0
    for i, target in enumerate(targets):
        delayed = targets[i-delay] if i>=delay else 0
        adopted += clip(delayed-adopted,step)
        raw = 2*adopted
        torque = clip(raw,4)
        accel = F(torque-1,inertia)
        yield (target, delayed, adopted, raw, torque, accel)

FIT = (Frame(0,0,None,-1), Frame(1,2,None,None),
       Frame(2,3,2,3), Frame(3,4,3,3), Frame(4,5,4,3))
VALID = (Frame(0,0,0,-1), Frame(1,4,0,-1), Frame(2,4,3,3),
         Frame(3,-4,4,3), Frame(4,-4,1,1), Frame(5,-4,-2,-5),
         Frame(6,-4,-4,-5))

def qualify(rows):
    return bool(rows) and all(
        type(r.tick) is int and r.tick==i and type(r.target) is int
        and (r.z_obs is None or type(r.z_obs) is int)
        and (r.a_obs is None or type(r.a_obs) in (int,F))
        and r.revision==REV and r.axis=="paper-A"
        and r.units==("ms-grid","mrad","rad/s^2")
        and r.source=="independent-paper" and type(r.epoch) is int and r.epoch==2
        for i,r in enumerate(rows))

def mismatch(rows, model):
    result=[]
    for i,(r,p) in enumerate(zip(rows,replay(tuple(r.target for r in rows),model))):
        if r.z_obs is not None and p[2]!=r.z_obs:
            result.append((i,"adopted",r.z_obs,p[2]))
        if r.a_obs is not None and p[5]!=r.a_obs:
            result.append((i,"accel",r.a_obs,p[5]))
    return tuple(result)

def fit(rows):
    if not qualify(rows):
        return "INVALID",()
    matching=tuple(m for m in CANDIDATES if not mismatch(rows,m))
    return ("NO_MATCH" if not matching else "UNIQUE_IN_SET" if len(matching)==1
            else "AMBIGUOUS"), matching

def validate(rows, models):
    if not qualify(rows):
        return "INVALID",()
    if not models:
        return "NO_CANDIDATE",()
    if not any(r.z_obs is not None or r.a_obs is not None for r in rows):
        return "UNKNOWN",()
    failures=tuple((m,mismatch(rows,m)) for m in models)
    passing=tuple(m for m,bad in failures if not bad)
    return ("NO_MATCH" if not passing else "UNIQUE_IN_SET" if len(passing)==1
            else "AMBIGUOUS"), passing

class Checks(unittest.TestCase):
    def test_fit(self):
        self.assertEqual(fit(FIT),("AMBIGUOUS",((0,1,1),(1,3,1))))
        self.assertEqual(fit((replace(FIT[0],a_obs=None),)+FIT[1:]),
                         fit(FIT))
        self.assertEqual(fit(tuple(replace(r,a_obs=None) for r in FIT))[1],
                         ((0,1,1),(0,1,2),(1,3,1),(1,3,2)))

    def test_frozen_validation(self):
        models=fit(FIT)[1]
        self.assertEqual(validate(VALID,models),("UNIQUE_IN_SET",((1,3,1),)))
        self.assertEqual(mismatch(VALID,models[0])[:2],
                         ((1,"adopted",0,1),(1,"accel",-1,1)))
        self.assertFalse(mismatch(VALID,models[1]))

    def test_partial(self):
        end=tuple(replace(r,z_obs=None,a_obs=None) for r in VALID[:-1])+VALID[-1:]
        self.assertEqual(validate(end,fit(FIT)[1]),("UNIQUE_IN_SET",((1,3,1),)))
        a_only=tuple(replace(r,z_obs=None,a_obs=None) for r in VALID[:-2]) + (
              replace(VALID[-2],z_obs=None,a_obs=None),replace(VALID[-1],z_obs=None))
        self.assertEqual(validate(a_only,fit(FIT)[1])[0],"AMBIGUOUS")
        self.assertEqual(validate(tuple(replace(r,z_obs=None,a_obs=None) for r in VALID),
                                  fit(FIT)[1])[0],"UNKNOWN")

    def test_source(self):
        for changes in (dict(source="echo"),dict(tick=2),dict(epoch=1),
                        dict(revision="old"),dict(axis="other"),dict(units=("s","rad","rad/s^2")),
                        dict(a_obs=True)):
            self.assertEqual(fit((replace(FIT[0],**changes),)+FIT[1:])[0],"INVALID")

    def test_falsifier_and_paths(self):
        self.assertEqual(validate(VALID[:-1]+(replace(VALID[-1],a_obs=-4),),fit(FIT)[1])[0],
                         "NO_MATCH")
        expected=(0,0,3,4,1,-2,-4)
        self.assertEqual(tuple(r[2] for r in replay(tuple(r.target for r in VALID),(1,3,1))),expected)
        self.assertEqual(tuple(r[4] for r in replay(tuple(r.target for r in VALID),(1,3,1))),
                         (0,0,4,4,2,-4,-4))

    def test_grid(self):
        count=0
        for targets in product(range(-2,3),repeat=4):
            for d,s,j in CANDIDATES:
                old=0
                queue=[0]*d+list(targets)
                for i,row in enumerate(replay(targets,(d,s,j))):
                    goal=queue[i]
                    old=min(range(old-s,old+s+1),key=lambda x:abs(x-goal))
                    torque=sorted((-4,2*old,4))[1]
                    self.assertEqual(row,(targets[i],goal,old,2*old,torque,F(torque-1,j)))
                count+=1
        self.assertEqual(count,5000)

def report():
    tag, models=fit(FIT)
    print("actuation-paper-v1 axis=paper-A epoch=2; physical=UNVERIFIED")
    print("estimation",tag,models)
    print("validation",validate(VALID,models))
    for m in models:
        witness=mismatch(VALID,m)
        print("candidate",m,"failure-count",len(witness),"first",witness[:1])
    print("pipeline,target,delayed,adopted,raw-effort,adopted-effort,accel")
    for i,row in enumerate(replay(tuple(r.target for r in VALID),(1,3,1))):
        print(i,*row)
    print("coverage=5000 synthetic traces; contact/support not inferred")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
