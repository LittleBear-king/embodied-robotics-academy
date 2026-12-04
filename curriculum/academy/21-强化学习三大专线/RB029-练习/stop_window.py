from dataclasses import dataclass, replace
from itertools import product
import sys
import unittest

PLAN=tuple(range(2,9))
@dataclass(frozen=True)
class Row:
    tick:int
    received:int
    speed:int | None
    epoch:int=2
    scope:str="paper-axis"
    revision:str="stop-paper-v1"
    units:tuple=("ms","mrad/ms")
    source:str="independent-paper"

def report_for(rows, now):
    if (type(now) is not int or now<0
        or any(type(r.tick) is not int or r.tick not in PLAN
               or type(r.received) is not int or r.received<r.tick
               or type(r.epoch) is not int or r.epoch!=2
               or r.scope!="paper-axis" or r.revision!="stop-paper-v1"
               or r.units!=("ms","mrad/ms") or r.source!="independent-paper"
               or r.speed is not None and type(r.speed) is not int for r in rows)
        or len(set(r.tick for r in rows))!=len(rows)):
        return "INVALID","",(),None,None,None
    d={r.tick:r for r in rows if r.received<=now}
    marks="".join("F" if t>now else "U" if t not in d or d[t].speed is None
                  else "G" if abs(d[t].speed)<=1 else "B" for t in PLAN)
    ranges=tuple((i+2, "BLOCKED" if "B" in w else "CONFIRMED" if w=="GGG"
                  else "FUTURE" if "F" in w else "OPEN")
                 for i in range(5) for w in (marks[i:i+3],))
    entry=next((i for i,k in ranges if k=="CONFIRMED"),None)
    if entry is not None:
        seen=max(d[t].received for t in range(entry,entry+3))
        first=("EARLIEST_CONFIRMED" if any(k=="OPEN" for i,k in ranges if i<entry)
               else "FIRST_IN_PLAN")
        return "SAMPLED_STOP",marks,ranges,entry-1,seen-1,first
    status=("PENDING" if any(k=="FUTURE" for _,k in ranges) else
            "UNRESOLVED" if any(k=="OPEN" for _,k in ranges) else "NO_SAMPLED_STOP")
    return status,marks,ranges,None,None,None

def fixture(values):
    return tuple(Row(t,t,v) for t,v in zip(PLAN,values))

TRANSIENT=fixture((4,0,4,0,4,0,4))
HOLD=fixture((4,0,1,-1,0,0,0))
GAP=fixture((4,0,None,-1,0,0,0))

class Checks(unittest.TestCase):
    def test_instant_vs_hold(self):
        self.assertEqual(report_for(TRANSIENT,8)[0],"NO_SAMPLED_STOP")
        self.assertEqual(report_for(HOLD,8)[3:],(2,4,"FIRST_IN_PLAN"))

    def test_window_and_arrival(self):
        rows=HOLD[:3]+(replace(HOLD[3],received=9),)+HOLD[4:]
        self.assertEqual(report_for(rows,5)[0],"PENDING")
        self.assertEqual(report_for(rows,6)[0],"PENDING")
        self.assertEqual(report_for(rows,9)[3:],(2,8,"FIRST_IN_PLAN"))
        self.assertEqual(report_for(rows,8)[3:],(5,7,"EARLIEST_CONFIRMED"))

    def test_past_gap(self):
        self.assertEqual(report_for(GAP,8)[3:],(4,6,"EARLIEST_CONFIRMED"))
        lost=fixture((4,0,None,0,4,0,4))
        self.assertEqual(report_for(lost,8)[0],"UNRESOLVED")
        self.assertEqual(report_for((),8)[0],"UNRESOLVED")

    def test_units_and_identity(self):
        for kw in (dict(scope="other"),dict(epoch=1),dict(revision="old"),
                   dict(units=("s","rad/s")),dict(source="echo"),dict(speed=True),
                   dict(received=1),dict(tick=9)):
            self.assertEqual(report_for((replace(HOLD[0],**kw),)+HOLD[1:],8)[0],"INVALID")
        self.assertEqual(report_for(HOLD+HOLD[:1],8)[0],"INVALID")
        self.assertEqual(report_for(HOLD[::-1],8),report_for(HOLD,8))

    def test_different_first_available(self):
        rows=HOLD[:1]+(replace(HOLD[1],received=10),)+HOLD[2:]
        self.assertEqual(report_for(rows,8)[3:],(3,5,"EARLIEST_CONFIRMED"))
        self.assertEqual(report_for(rows,10)[3:],(2,9,"FIRST_IN_PLAN"))

    def test_grid(self):
        for marks in product("GBU",repeat=7):
            rows=fixture(tuple({"G":1,"B":2,"U":None}[k] for k in marks))
            s="".join(marks)
            status,_,_,entry,confirmation,_=report_for(rows,8)
            first=s.find("GGG")
            if first>=0:
                self.assertEqual((status,entry,confirmation),("SAMPLED_STOP",first+1,first+3))
            else:
                self.assertEqual(status,"UNRESOLVED" if "GGG" in s.replace("U","G")
                                 else "NO_SAMPLED_STOP")

def report():
    print("stop-paper-v1; request=1ms; plan=2..8ms; mrad/ms; physical=UNVERIFIED")
    delayed=HOLD[:3]+(replace(HOLD[3],received=9),)+HOLD[4:]
    for name,rows,now in (
        ("transient-zero",TRANSIENT,8),("dwell",HOLD,8),
        ("gap",GAP,8),("short-horizon",HOLD,4),
        ("delayed-before",delayed,8),("delayed-after",delayed,9),
    ):
        print(name,now,*report_for(rows,now))
    print("grid=2187; entry/availability delays relative to request; not continuous rest")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
