from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import unittest

from model import evaluate

CARDS=json.loads(Path(__file__).with_name("cases.json").read_text())


def oracle(prefix, enter, leave, tolerance, dwell):
    tag=prefix[-1][0]
    group=[]
    for card in reversed(prefix):
        if card[0]!=tag:
            break
        group.append(card)
    phase="point"
    for _,r,_,want,have in group:
        if None in (r,want,have):
            continue
        if r<=enter or r>leave:
            phase="heading" if r<=enter else "point"
            break
    if None in (group[0][1],group[0][3],group[0][4]):
        return phase,0,None
    run=0
    for _,r,_,want,have in group:
        if None in (r,want,have) or r>enter:
            break
        arc=min(abs(want-have+k) for k in range(-4,5))
        if arc>tolerance:
            break
        run+=1
    return phase,run,run>=dwell


class Paper(unittest.TestCase):
    def test_hand_sequences(self):
        results=[evaluate(CARDS["band"],leave=F(k))[:7] for k in (2,3)]
        changes=[sum(a[0]!=b[0] for a,b in zip(s,s[1:])) for s in results]
        self.assertEqual(changes,[5,1])
        self.assertEqual([[i+1 for i,a in enumerate(rows) if a[-1]] for rows in results],[[7],[7]])
        self.assertEqual([row[0] for row in evaluate(CARDS["band"])[7:]],["heading","point","heading"])
        self.assertEqual([row[2] for row in evaluate(CARDS["side"])],[1,-1,1])
        self.assertEqual([row[1] for row in evaluate(CARDS["side"])],["0"]*3)

    def test_edges_and_representation(self):
        rows=evaluate(CARDS["edges"])
        self.assertEqual(rows,[("heading","-1/180",1,1,False),("heading","0",None,2,True),
                               ("heading",None,None,0,None),("heading","0",0,0,False),
                               ("point","0",0,0,False),("heading","-1/2",None,0,False)])
        changed=[[tag, None if x is None else F(x)*3, F(y)*3,F(a)+2,F(b)-3]
                 for tag,x,y,a,b in CARDS["edges"]]
        self.assertEqual(evaluate(changed,enter=6,leave=9),rows)
        with self.assertRaises(ValueError):
            evaluate([],enter=-1)

    def test_suffix_oracle(self):
        checked=0
        symbols=((0,F(0)),(2,F(1,20)),(F(5,2),F(0)),(3,F(0)),(4,F(0)),
                 (1,F(179,360)),(None,F(0)))
        for seq in product(symbols,repeat=3):
            for targets in (("A","A","A"),("A","A","B"),("A","B","B")):
                cards=[(t,r,0,a,0) for t,(r,a) in zip(targets,seq)]
                for exit_radius in (2,3):
                    for window in (1,2,3):
                        for k,row in enumerate(evaluate(cards,leave=exit_radius,dwell=window),1):
                            self.assertEqual((row[0],row[3],row[4]),
                                             oracle(cards[:k],2,exit_radius,F(1,20),window))
                            checked+=1
        self.assertEqual(checked,18522)
