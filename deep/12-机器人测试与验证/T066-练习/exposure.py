"""Synthetic first events and exposure: elapsed operation, tasks, and boots."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import groupby
import unittest
import sys

@dataclass(frozen=True)
class Run:
    key: str
    intervals: tuple # observed, energized half-open [start, end)
    tasks: tuple # (id, start, exclusive end)
    event: int | None # first event, within an energized interval

def measure(run):
    if not run.intervals or any(a<0 or a>=b for a,b in run.intervals):
        raise ValueError("bad operation bounds")
    if any(b>=c for (_,b),(c,_) in zip(run.intervals,run.intervals[1:])):
        raise ValueError("operation intervals must be disjoint with a positive break")
    if run.event is not None and not any(a<=run.event<b for a,b in run.intervals):
        raise ValueError("event not attributable")
    keys=set()
    for key,a,b in run.tasks:
        if key in keys or a>=b or not any(c<=a<b<=d for c,d in run.intervals):
            raise ValueError("task identity or coverage invalid")
        keys.add(key)
    if any(b>c for (_,b),(c,_) in zip(sorted((a,b) for _,a,b in run.tasks),
                                          sorted((a,b) for _,a,b in run.tasks)[1:])):
        raise ValueError("single-task fixture forbids overlapping assignments")
    t=run.event
    time=sum((b-a if t is None else max(0,min(t,b)-a)) for a,b in run.intervals)
    boots=sum(t is None or a<=t for a,_ in run.intervals)
    attempted=sum(t is None or a<=t for _,a,_ in run.tasks)
    completed=sum(t is None or b<=t for _,_,b in run.tasks)
    failed=sum(t is not None and a<=t<b for _,a,b in run.tasks)
    return time,boots,attempted,completed,int(t is not None),failed

A=Run("A",((0,20),(30,65)),(("A1",2,10),("A2",32,40),("A3",45,55)),50)
B=Run("B",((0,40),),(("B1",4,13),("B2",22,32)),None)
C=Run("C",((0,70),),(("C1",5,15),("C2",25,40),("C3",45,55)),60)

def totals(runs):
    if not runs or len({r.key for r in runs})!=len(runs):
        raise ValueError("missing or duplicate episode")
    return tuple(map(sum,zip(*(measure(r) for r in runs))))

class Checks(unittest.TestCase):
    def test_independent_tick_count(self):
        for r in (A,B,C):
            ticks=sorted(t for a,b in r.intervals for t in range(a,b)
                         if r.event is None or t<r.event)
            groups=tuple(groupby(enumerate(ticks),key=lambda p:p[1]-p[0]))
            self.assertEqual(measure(r)[:2],(len(ticks),len(groups)))
    def test_known_timeline(self):
        self.assertEqual(measure(A),(40,2,3,2,1,1))
        self.assertEqual(measure(B),(40,1,2,2,0,0))
        self.assertEqual(measure(C),(60,1,3,3,1,0))
        self.assertEqual(totals((A,B,C)),(140,4,8,7,2,1))
    def test_boundary_new_boot_event_has_no_duration(self):
        r=Run("X",((0,20),(30,40)),(("X1",30,31),),30)
        self.assertEqual(measure(r),(20,2,1,0,1,1))
    def test_end_and_start_at_same_tick(self):
        r=Run("X",((0,10),),(("one",0,4),("two",4,9)),4)
        self.assertEqual(measure(r),(4,1,2,1,1,1))
    def test_invalid_history(self):
        for r in (Run("X",((0,20),(20,30)),(),None),
                  Run("X",((0,10),),(),10),
                  Run("X",((0,20),),(("one",1,11),("two",10,12)),None)):
            with self.assertRaises(ValueError): measure(r)
        with self.assertRaises(ValueError): totals((A,A))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for r in (A,B,C): print(r.key,measure(r))
        time,boots,attempted,completed,events,failed=totals((A,B,C))
        print("first events per energized time, failed tasks per attempted tasks:",
              Fraction(events,time),Fraction(failed,attempted))
        print("teaching fixture only; restart count is not independent sample size")
    else: sys.exit("use --test or no argument")
