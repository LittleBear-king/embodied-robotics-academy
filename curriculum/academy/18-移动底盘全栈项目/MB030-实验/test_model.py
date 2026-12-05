from fractions import Fraction as F
from pathlib import Path
import unittest
import json
from model import replay

class Tests(unittest.TestCase):
    def test_card(self):
        events=json.loads(Path(__file__).with_name('cases.json').read_text())
        expected=[
            ('new_epoch','awaiting',None,'0','0'),
            ('accepted','active',0,'4/5','-4'),
            ('not_new','active',0,'4/5','-4'),
            ('bad_age','active',0,'4/5','-4'),
            ('tick','active',0,'4/5','-4'),
            ('tick','expired',0,'0','0'),
            ('down','offline',None,'0','0'),
            ('new_epoch','awaiting',None,'0','0'),
            ('wrong_epoch','awaiting',None,'0','0'),
            ('accepted','active',0,'-4','-4'),
            ('accepted','active',1,'0','0'),
            ('bad_age','active',1,'0','0'),
            ('tick','active',1,'0','0'),
            ('tick','active',1,'0','0'),
            ('tick','expired',1,'0','0')]
        self.assertEqual([(r[1],r[2],r[4],*r[7]) for r in replay(events)],expected)

    def test_grid(self):
        for v in range(-6,7):
            for w in range(-6,7):
                for caps in ((4,4),(3,4),(4,2)):
                    ev=[[0,'link','a'],[1,'cmd','a',0,1,v,w]]
                    row=list(replay(ev,caps=caps))[-1]
                    x,y=map(F,row[6])
                    p,q=map(F,row[7])
                    self.assertEqual((p,-q),(x,y))
                    self.assertLessEqual(abs(x),caps[0])
                    self.assertLessEqual(abs(y),caps[1])
                    # Inverse body projection and saturated boundary characterize the solution.
                    vv,ww=(x+y)/2,(y-x)/2
                    self.assertEqual(vv*w,ww*v)
                    if abs(v-w)<=caps[0] and abs(v+w)<=caps[1]:
                        self.assertEqual((vv,ww),(v,w))
                    else:
                        self.assertTrue(abs(x)==caps[0] or abs(y)==caps[1])
                        self.assertGreater(vv*v+ww*w,0)
                        self.assertLess(vv*v+ww*w,v*v+w*w)

    def test_boundaries(self):
        for n in range(1,6):
            events=[[0,'link','b'],[1,'cmd','b',0,0,1,0]]+[[i,'tick'] for i in range(2,n+2)]
            self.assertEqual([r[2] for r in replay(events,timeout=n)],
                             ['awaiting']+['active']*n+['expired'])
        for events in (
            [[0,'link','a'],[1,'down'],[2,'link','a']],
            [[1,'tick'],[1,'tick']],
            [[1,'tick',1]],
            [[0,'cmd','x',True,0,0,0]],
        ):
            with self.assertRaises(ValueError):
                list(replay(events))

    def test_reconnect_before_expiry(self):
        events=[
            [0,'link','a'],[1,'cmd','a',68,1,2,1],[2,'down'],
            [3,'link','b'],[4,'cmd','a',69,4,4,0],
            [5,'cmd','b',0,5,1,-1],[6,'cmd','a',89,6,0,4],
            [7,'cmd','b',1,7,1,1],
        ]
        recap=[(r[1],r[2],r[4],*r[7]) for r in replay(events,timeout=8)]
        self.assertEqual(recap,[
            ('new_epoch','awaiting',None,'0','0'),
            ('accepted','active',68,'1','-3'),
            ('down','offline',None,'0','0'),
            ('new_epoch','awaiting',None,'0','0'),
            ('wrong_epoch','awaiting',None,'0','0'),
            ('accepted','active',0,'2','0'),
            ('wrong_epoch','active',0,'2','0'),
            ('accepted','active',1,'0','-2'),
        ])

    def test_overlapping_bounds_and_zero_window(self):
        events=[[0,'link','a'],[1,'cmd','a',0,1,2,1],[2,'tick']]
        for caps, expect in (((5,1),['1/3','-1']),((1,5),['2/3','-2'])):
            rows=list(replay(events,bound=2,timeout=0,caps=caps))
            self.assertEqual(rows[1][7],expect)
            self.assertEqual((rows[2][2],rows[2][7]),('expired',['0','0']))
