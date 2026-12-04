from fractions import Fraction as F
from collections import Counter
import unittest


def hours(n, unit):
    return F(n) * {"s":F(1,3600),"min":F(1,60),"h":1}[unit]


def ledger(window, segments, tasks, *, unit):
    start,end=map(F,window)
    if end<=start:
        raise ValueError("invalid window")
    cursor=start
    totals=dict(off=F(0),idle=F(0),run=F(0),unknown=F(0))
    supported=[]
    for a,b,state in segments:
        a,b=F(a),F(b)
        if a!=cursor or not a<b<=end or state not in totals:
            raise ValueError("invalid coverage")
        totals[state]+=hours(b-a,unit)
        if state=="run":
            supported.append((a,b))
        cursor=b
    if cursor!=end:
        raise ValueError("incomplete partition")
    counts=Counter()
    seen=set()
    for key,a,b,load,outcome in tasks:
        a,b=F(a),F(b)
        if (not key or key in seen or not start<=a<b<=end or not load
            or outcome not in ("complete","abort","censored")):
            raise ValueError("invalid cycle evidence")
        seen.add(key)
        if outcome=="complete":
            coverage=sum(max(F(0),min(b,y)-max(a,x)) for x,y in supported)
            if coverage!=b-a:
                raise ValueError("unsupported completed cycle")
        counts[(load,outcome)]+=1
    u=totals["unknown"]
    return ((totals["idle"]+totals["run"],totals["idle"]+totals["run"]+u),
            (totals["run"],totals["run"]+u),dict(counts))


def conversion(cycles, period, *, unit, domain, fixed):
    if type(cycles) is not int or cycles<0 or domain not in ("calendar","powered","effective"):
        raise ValueError("invalid conversion definition")
    if not fixed or period is None:
        return None
    t=hours(period,unit)
    if t<=0:
        raise ValueError("nonpositive cycle period")
    return domain, t*cycles


SEG=[(0,15,"idle"),(15,35,"run"),(35,40,"unknown"),(40,60,"off")]
TASK=[("l1",15,20,"light","complete"),("l2",20,25,"light","complete"),
      ("h1",25,33,"heavy","complete"),("h2",33,35,"heavy","abort"),
      ("h3",34,40,"heavy","censored")]


class Tests(unittest.TestCase):
    def test_exposures(self):
        p,r,c=ledger((0,60),SEG,TASK,unit="min")
        self.assertEqual((p,r),((F(7,12),F(2,3)),(F(1,3),F(5,12))))
        self.assertEqual(c,{("light","complete"):2,("heavy","complete"):1,
                            ("heavy","abort"):1,("heavy","censored"):1})
        self.assertEqual(ledger((0,3600),[(a*60,b*60,s) for a,b,s in SEG],
                         [(k,a*60,b*60,l,o) for k,a,b,l,o in TASK],unit="s"),(p,r,c))

    def test_conversion(self):
        self.assertEqual(conversion(120,30,unit="s",domain="effective",fixed=True),
                         ("effective",1))
        self.assertEqual(conversion(120,45,unit="s",domain="powered",fixed=True),
                         ("powered",F(3,2)))
        self.assertIsNone(conversion(120,None,unit="s",domain="calendar",fixed=False))

    def test_bad_evidence(self):
        for pieces,tasks in ((SEG[:-1],TASK),(SEG,[*TASK,TASK[0]]),
                              (SEG,[("x",33,38,"heavy","complete")]),
                              (SEG,[("x",59,61,"heavy","censored")])):
            with self.assertRaises(ValueError):
                ledger((0,60),pieces,tasks,unit="min")
        with self.assertRaises(ValueError):
            conversion(1,0,unit="h",domain="effective",fixed=True)


if __name__=="__main__":
    unittest.main(verbosity=2)
