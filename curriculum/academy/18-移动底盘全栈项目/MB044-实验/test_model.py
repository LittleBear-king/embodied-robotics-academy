from fractions import Fraction as F
from math import floor
from itertools import product
from pathlib import Path
import json,unittest
from model import replay,transition,interval

class Tests(unittest.TestCase):
    def test_sticking_and_history(self):
        self.assertEqual(transition(0,F(3,2),2,1),(0,'stuck'))
        self.assertEqual(transition(F(1,2),F(3,2),2,1),(1,'moving'))
        self.assertEqual(transition(0,2,2,1),(0,'stuck'))
        self.assertEqual(transition(F(1,2),0,2,1),(0,'stopped'))
    def test_launch_oracle(self):
        for r,C,S in product((F(1,4),F(1,2),F(3,4),F(1)),(F(1,2),F(1)),(2,3,4)):
            for method,offset in [('pi',0),('moving_ff',C),('start_guard',S+F(1,4))]:
                b=r/2
                n=max(0,floor((S-offset-b)/b)+1)
                rows=list(replay(r,n+2,method,C=C,S=S))
                first=next(row for row in rows if row[5]=='launch')
                self.assertEqual(first[0],n)
                self.assertEqual(first[4],offset+b*(n+1)-C)
                mirror=list(replay(-r,n+2,method,C=C,S=S))
                self.assertEqual(mirror[n][4],-first[4])
    def test_fixed(self):
        x=json.loads(Path(__file__).with_name('cases.json').read_text())
        self.assertEqual(interval(x['cards'],'A',1),('bracket',(2,F(9,4))))
        self.assertEqual(interval(x['cards'],'A',-1),('unresolved',None))
        self.assertEqual(interval(x['cards'],'B',1),('unresolved',None))
        for method,n,y in [('pi',8,F(5,4)),('moving_ff',4,F(5,4)),('start_guard',0,F(3,2))]:
            a=next(row for row in replay(x['reference'],x['N'],method) if row[5]=='launch')
            self.assertEqual((a[0],a[4]),(n,y))
    def test_conflict_and_reject(self):
        self.assertEqual(interval([('g',1,'rest',2,True,True),('g',1,'rest',2,False,True)],'g',1),('conflict',None))
        with self.assertRaises(ValueError):transition(0,1,1,1)
