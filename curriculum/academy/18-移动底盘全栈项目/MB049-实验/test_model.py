import json,unittest
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from model import replay

class Test(unittest.TestCase):
    def test_static_trace(self):
        b=json.loads(Path(__file__).with_name('cases.json').read_text())
        z=list(replay(b['main']))
        self.assertEqual([r[3] for r in z],[
             'new_epoch','authorized','accepted','not_new','tick','tick','blocked_command',
             'authorized','wrong_birth','accepted','fault','blocked_command','new_epoch',
             'wrong_epoch','authorized','accepted','old_reset','tick','tick','expired'])
        self.assertEqual([r[6] for r in z],'0 0 1 1 1 1 0 0 0 3 0 0 0 0 0 0 0 0 0 0'.split())
        self.assertEqual([r[0] for r in z if r[4]],[6,19])
        self.assertTrue(all(r[6]=='0' and r[2]=='blocked' for r in replay(b['boot'])))
    def test_intersection_oracle(self):
        for birth,arrival,ttl,u in product(range(8),range(2,7),range(6),(-1,0,1)):
            rows=[[0,'reset','a'],[1,'permit','a'],[arrival,'cmd','a',0,birth,u]]
            rows += [[k,'tick'] for k in range(arrival+1,14)]
            actual=list(replay(rows,ttl))
            # Window of action is intersection of arrival-to-observer and birth TTL.
            viable=set(range(arrival,14))&set(range(birth,birth+ttl+1)) if 1<birth<=arrival else set()
            for row in actual:
                t,era,st,why,exc,water,speed=row
                self.assertEqual(st=='active',t in viable)
                self.assertEqual(F(speed),u if t in viable else 0)
    def test_watermark_rearm(self):
        rows=[[0,'reset','a'],[1,'permit','a'],[2,'cmd','a',8,2,3],[3,'fault'],
              [4,'permit','a'],[5,'cmd','a',8,5,1],[6,'cmd','a',9,6,2]]
        z=list(replay(rows,4))
        self.assertEqual(z[5][2:4],('waiting','not_new'))
        self.assertEqual((z[5][5],z[5][6],z[6][6]),(8,'0','2'))
    def test_timing_reject(self):
        with self.assertRaises(ValueError):list(replay([[1,'tick'],[1,'tick']]))
        with self.assertRaises(ValueError):list(replay([[0,'cmd','A',1,-1,0]]))
