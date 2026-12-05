from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import position,report,load


def arc_oracle(points,times,query):
    if query<0 or query>times[-1]:
        return None
    pairs=list(zip(points,points[1:]))
    lengths=[sum(abs(x-y) for x,y in zip(a,b)) for a,b in pairs]
    integrated=F(0)
    for length,lo,hi in zip(lengths,times,times[1:]):
        duration=hi-lo
        covered=max(0,min(duration,query-lo))
        integrated+=F(length,duration)*covered
    for length, (a,b) in zip(lengths,pairs):
        if not length:
            continue
        if integrated<=length:
            return tuple(F(x)+integrated*F((y>x)-(x>y)) for x,y in zip(a,b))
        integrated-=length
    return tuple(points[-1])


class Audit(TestCase):
    def test_frozen(self):
        c=load()
        a=report(c['points'],c['uniform'])
        b=report(c['points'],c['redistributed'])
        self.assertEqual((a['position_at_3'],b['position_at_3']),((3,0),(4,F(1,2))))
        self.assertEqual((a['duration'],b['duration'],a['length'],b['length']),(6,6,6,6))
        self.assertEqual((a['segment_velocity'],b['segment_velocity']),([(1,0),(0,1)],[(2,0),(0,F(1,2))]))
        self.assertEqual(position(c['dwell_points'],c['dwell'],4),(4,0))
        self.assertEqual(report(c['dwell_points'],c['dwell'])['segment_velocity'][1],(0,0))

    def test_independent_arc_integral(self):
        c=load()
        for a,b,wait in product((1,2,4),(1,3,5),(0,1,2)):
            p=c['points'] if not wait else c['dwell_points']
            t=[0,a,a+b] if not wait else [0,a,a+wait,a+wait+b]
            for i in range(-1,2*t[-1]+2):
                query=F(i,2)
                self.assertEqual(position(p,t,query),arc_oracle(p,t,query))
                self.assertEqual(position(p,[2*x for x in t],2*query),position(p,t,query))

    def test_scope_and_edges(self):
        c=load()
        p=c['points']
        for ts in ([1,4,6],[0,4,4],[0,5,3],[0,4]):
            with self.assertRaises(ValueError):
                position(p,ts,2)
        with self.assertRaises(ValueError):
            position([(0,0),(1,1)],[0,1],0)
        self.assertEqual(position(p,[0,4,6],6),(4,2))
        self.assertIsNone(position(p,[0,4,6],F(13,2)))
        self.assertIsNone(position(p,[0,4,6],F(-1,2)))
