from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,unittest
from model import report

class Tests(unittest.TestCase):
    def test_cards(self):
        b=json.loads(Path(__file__).with_name('cases.json').read_text())
        r=[report(*c) for c in b.values()]
        self.assertEqual([(''.join(st for _,st in bars),m,ct,z) for bars,m,ct,z in r],[
            ('HHHH',4,(4,4,0,0),(1,1)),('HHHL',4,(4,3,1,0),(F(3,4),F(3,4))),
            ('HLDO??P.',F(11,2),(6,1,3,2),(F(1,6),F(1,2))),
            ('H.',1,(0,0,0,0),None)])
    def test_possible_worlds(self):
        for labels in product('HLD?',repeat=4):
            schedule=[(j,4*j,4*j+2) for j in range(4)]
            log=[]
            for i,k in enumerate(labels):
                if k=='H':log.append((i,'completion',4*i+2))
                elif k=='L':log.append((i,'completion',4*i+3))
                elif k=='D':log.append((i,'drop',4*i+1))
            idx=[i for i,k in enumerate(labels) if k=='?']
            choices=[]
            for states in product((0,1),repeat=len(idx)):
                hits=sum(k=='H' for k in labels)+sum(states)
                choices.append(F(hits,4))
            self.assertEqual(report(schedule,log,20)[3],(min(choices),max(choices)))
    def test_horizon_and_snapshot(self):
        p=[('a',2,5)]
        self.assertEqual(report(p,[('a','open',4)],4)[0],[('a','P')])
        self.assertEqual(report(p,[('a','open',4)],5)[0],[('a','?')])
        self.assertEqual(report(p,[('a','open',5)],5)[0],[('a','O')])
        self.assertEqual(report(p,[('a','completion',5)],5)[0],[('a','H')])
    def test_wrong_evidence(self):
        p=[('a',2,5)]
        with self.assertRaises(ValueError):report(p,[('a','completion',1)],5)
        with self.assertRaises(ValueError):report(p,[('a','completion',6)],5)
        with self.assertRaises(ValueError):report(p,[('b','completion',4)],5)
