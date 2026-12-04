"""Pure paper friction/coast model; rational event and sampled endpoint arithmetic."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def coast(mass,drag,v0,dt=1,horizon=8):
    mass,drag,v,dt=map(F,(mass,drag,v0,dt))
    if mass<=0 or drag<=0 or dt<=0 or type(horizon) is not int or not 0<=horizon<=64:
        raise ValueError("outside paper model")
    x=F(0); endpoint=F(0); sign=1 if v>=0 else -1
    v=abs(v)
    a=drag/mass
    stop=F(0) if not v else None
    speed=[sign*v]
    for k in range(horizon):
        active=min(dt,v/a)
        nxt=v-a*active
        x+=sign*(v+nxt)*active/2
        endpoint+=sign*nxt*dt
        if v and not nxt:
            stop=k*dt+active
        v=nxt
        speed.append(sign*v)
    return {"event_position":x,"right_endpoint_position":endpoint,
            "stop_time":stop,"speed":speed}


def kinetic(mass,v):
    return F(mass)*F(v)**2/2


class Tests(unittest.TestCase):
    def test_mass_change(self):
        a,b=coast(1,1,3),coast(2,1,3)
        self.assertEqual((a["event_position"],b["event_position"]),(F(9,2),9))
        self.assertEqual((a["stop_time"],b["stop_time"]),(3,6))
        self.assertEqual((a["right_endpoint_position"],b["right_endpoint_position"]),(3,F(15,2)))

    def test_simultaneous_scale(self):
        a,b=coast(1,1,3),coast(2,2,3)
        self.assertEqual(a,b)
        self.assertEqual((kinetic(1,3),kinetic(2,3)),(F(9,2),9))

    def test_partial_stop(self):
        a=coast(1,1,F(5,2))
        self.assertEqual((a["event_position"],a["right_endpoint_position"],a["stop_time"]),
                         (F(25,8),2,F(5,2)))
        self.assertIsNone(coast(2,1,3,horizon=2)["stop_time"])
        self.assertEqual(coast(1,1,0,horizon=0)["stop_time"],0)

    def test_equal_momentum(self):
        self.assertEqual(coast(2,1,F(3,2))["event_position"],F(9,4))

    def test_invalid(self):
        for args in ((0,1,3), (1,-1,3), (1,1,3,0), (1,1,3,1,65), (1,1,3,1,1.0)):
            with self.assertRaises(ValueError):
                coast(*args)

    def test_closed_form_oracle(self):
        for m,f,v,dt,h in product((1,2,3),(1,2),(-3,-1,0,1,3),(F(1,2),F(1),F(2)),range(6)):
            q=coast(m,f,v,dt,h)
            a=F(f,m)
            active=min(h*dt,abs(v)/a)
            sign=-1 if v<0 else 1
            self.assertEqual(q["event_position"],sign*(abs(v)*active-a*active**2/2))
            self.assertEqual(q["speed"][-1],sign*max(F(0),abs(v)-a*h*dt))
            self.assertEqual(q["stop_time"],F(abs(v))/a if abs(v)/a<=h*dt else None)
            self.assertEqual(f*abs(q["event_position"]),kinetic(m,v)-kinetic(m,q["speed"][-1]))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-coast-v1","units":["kg","N","m/s","s","m"],
            "light":coast(1,1,3),"heavy":coast(2,1,3),"scaled":coast(2,2,3),
            "same_momentum":coast(2,1,F(3,2))},default=str,sort_keys=True))
    else:
        unittest.main()
