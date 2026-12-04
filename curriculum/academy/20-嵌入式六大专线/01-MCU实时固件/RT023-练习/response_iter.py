"""Synthetic one-job critical instant trace. No hardware, clock, service, or file I/O."""
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Task:
    name: str
    cost: int
    period: int


HIGH=(Task("A",1,4),Task("B",2,5))
GOOD=Task("C",3,12)
MISS=Task("C",3,9)


def check(target, high):
    tasks=(*high,target)
    if len({t.name for t in tasks})!=len(tasks) or any(
        type(t.name) is not str or not t.name or
        any(type(x) is not int or x<=0 for x in (t.cost,t.period)) for t in tasks):
        raise ValueError("bad paper task")


def demand(target, high, window):
    return target.cost+sum(((window+t.period-1)//t.period)*t.cost for t in high)


def solve(target, high):
    check(target,high)
    w=target.cost
    history=[w]
    while w<=target.period:
        nxt=demand(target,high,w)
        if nxt==w:
            return {"verdict":"MEETS_MODEL_DEADLINE","history":history,"response":w,
                    "crossing_lower_bound":None}
        history.append(nxt)
        w=nxt
    return {"verdict":"MISSES_MODEL_DEADLINE","history":history,"response":None,
            "crossing_lower_bound":w}


def simulate(target, high, horizon):
    # One target job at zero; each HP source has exact periodic releases at zero phase.
    check(target,high)
    if type(horizon) is not int or horizon<0:
        raise ValueError("bad horizon")
    backlog=[0]*len(high)
    todo=target.cost
    slots=[]
    for t in range(horizon):
        for j,h in enumerate(high):
            if t%h.period==0:
                backlog[j]+=h.cost
        idx=next((i for i,n in enumerate(backlog) if n>0),None)
        if idx is not None:
            backlog[idx]-=1
            slots.append(high[idx].name)
        else:
            todo-=1
            slots.append(target.name)
            if todo==0:
                return {"finish":t+1,"slots":slots}
    return {"finish":None,"slots":slots}


def case(target, high):
    return {"deadline":target.period,"utilization":str(sum(Q(z.cost,z.period) for z in (*high,target))),
            "iteration":solve(target,high),"trace":simulate(target,high,32)}


def report():
    return {"converges":case(GOOD,HIGH),"misses":case(MISS,HIGH),
            "right_boundary_release":case(Task("Z",3,4),(Task("A",1,4),)),
            "no_interference":case(Task("Z",2,2),())}


class Tests(unittest.TestCase):
    def test_fixed(self):
        r=report()
        self.assertEqual(r["converges"]["iteration"]["history"],[3,6,9,10])
        self.assertEqual(r["converges"]["trace"]["finish"],10)
        self.assertEqual(r["misses"]["iteration"]["history"],[3,6,9,10])
        self.assertEqual(r["misses"]["iteration"]["verdict"],"MISSES_MODEL_DEADLINE")
        self.assertEqual(r["misses"]["trace"]["finish"],10)
        self.assertEqual(r["misses"]["utilization"],"59/60")
        self.assertEqual(r["right_boundary_release"]["trace"]["finish"],4)
        self.assertEqual(r["right_boundary_release"]["iteration"]["response"],4)

    def test_grid_vs_explicit_periodic_releases(self):
        hp=tuple(product(range(1,4),range(2,6)))
        for a,b,c,t in product(hp,hp,range(1,4),range(2,9)):
            high=(Task("a",*a),Task("b",*b))
            target=Task("c",c,t)
            exact=simulate(target,high,t)["finish"]
            r=solve(target,high)
            self.assertEqual(r["response"],exact)
            w=r["history"][-1]
            for x in r["history"]:
                by_listing=c+sum(z.cost*len(range(0,x,z.period)) for z in high)
                self.assertEqual(demand(target,high,x),by_listing)
            if exact is None:
                self.assertGreater(w,t)
            else:
                self.assertEqual(demand(target,high,w),w)

    def test_invalid_and_initial_overrun(self):
        for t, h in ((Task("x",0,4),()),(Task("x",True,4),()),(Task("x",1,4),(Task("x",1,2),))):
            with self.assertRaises(ValueError):
                solve(t,h)
        self.assertEqual(solve(Task("x",4,3),())["history"],[4])
        self.assertEqual(solve(Task("x",4,3),())["verdict"],"MISSES_MODEL_DEADLINE")


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
