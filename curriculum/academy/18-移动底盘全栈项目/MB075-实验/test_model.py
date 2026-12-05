from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import unittest

from model import decide,register

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def area(speed, rate, delay, fixed):
    # Sum exact trapezoids in the speed-time picture, not squared speed.
    result=F(fixed)
    while delay:
        step=min(delay,F(1,4))
        result+=step*speed
        delay-=step
    while speed:
        step=min(speed/rate,F(1,4))
        next_speed=speed-step*rate
        result+=step*(speed+next_speed)/2
        speed=next_speed
    return result


class Paper(unittest.TestCase):
    def test_expected(self):
        idx=register(DATA["registry"])
        out={name:decide(idx,DATA["grades"],task,obs,d)
             for name,task,obs,d in DATA["cards"]}
        self.assertEqual([(x,out[x][2]) for x in ("empty","loaded","boundary")],
                         [("empty","2"),("loaded","1"),("boundary","2")])
        self.assertEqual([out[x][0] for x in ("unknown","stale","no row","version","no witness")],
                         ["unknown","stale","unregistered","unregistered","witness missing"])
        self.assertTrue(all(out[x][2:]==(None,None) for x in
                            ("unknown","stale","no row","version","no witness")))
        self.assertEqual(out["zero only"][2:],("0","1"))
        self.assertEqual(out["no grade"][0],"no grade")
        with self.assertRaises(ValueError):
            register(DATA["registry"]+DATA["registry"][:1])

    def test_independent_area(self):
        checked=0
        key=("V","C","P","L")
        grades=[F(i,2) for i in range(7)]
        for delay,rate,o,m in product((F(0),F(1,4),F(1,2)),(F(1,2),F(1),F(2)),
                                      (F(0),F(1,2),F(1)),(F(0),F(1,4),F(1,2))):
            index=register([dict(key=key,T=delay,A=rate,O=o,M=m,requires=["present"])])
            costs={v:area(v,rate,delay,o+m) for v in grades}
            for d in (F(i,4) for i in range(25)):
                admissible=[v for v,cost in costs.items() if cost<=d]
                r=decide(index,grades,("V","C","P","E"),("E","L",["present"]),d)
                if not admissible:
                    self.assertEqual(r,("no grade",key,None,None))
                else:
                    v=max(admissible)
                    self.assertEqual(r,("positive" if v else "zero only",key,str(v),str(costs[v])))
                checked+=1
        self.assertEqual(checked,2025)

    def test_translation(self):
        index=register(DATA["registry"])
        self.assertEqual(index,register(reversed(DATA["registry"])))
        row=dict(DATA["registry"][1],O="3/2")
        shifted=register([row])
        key=("R","chassis","berth","E")
        obs=("E","overhang",["reference","load-id"])
        a=decide(index,DATA["grades"],key,obs,3)
        b=decide(shifted,DATA["grades"],key,obs,4)
        self.assertEqual(a[:3],b[:3])
        self.assertEqual(F(b[3])-F(a[3]),1)
